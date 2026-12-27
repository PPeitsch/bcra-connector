"""
Unit tests for the Régimen de Transparencia client (``connector.transparencia``).
The payloads are rows of the live API.
"""

from datetime import date
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

from bcra_connector import (
    BCRAApiError,
    BCRAConnector,
    CajaAhorro,
    PaqueteProductos,
    PlazoFijo,
    PrestamoHipotecario,
    PrestamoPersonal,
    PrestamoPrendario,
    TarjetaCredito,
)
from bcra_connector._http import HttpClient

ENTIDAD: Dict[str, Any] = {
    "codigoEntidad": 11,
    "descripcionEntidad": "BANCO DE LA NACION ARGENTINA",
    "fechaInformacion": "2026-12-15",
}
PLAZO_FIJO: Dict[str, Any] = {
    **ENTIDAD,
    "denominacion": None,
    "montoMinimoInvertir": 5000,
    "plazoMinimoInvertirDias": 4,
    "canalConstitucion": "Ventanilla de sucursal",
    "tasaEfectivaAnualMinima": 16.11,
    "nombreCompleto": "PLAZO FIJO TRADICIONAL",
    "nombreCorto": "TRADICIONAL",
    "territorioValidez": "Todo el territorio nacional",
    "masInformacion": None,
}

METHODS = [
    ("savings_accounts", "CajasAhorros", CajaAhorro),
    ("packages", "PaquetesProductos", PaqueteProductos),
    ("time_deposits", "PlazosFijos", PlazoFijo),
    ("personal_loans", "Prestamos/Personales", PrestamoPersonal),
    ("mortgages", "Prestamos/Hipotecarios", PrestamoHipotecario),
    ("pledge_loans", "Prestamos/Prendarios", PrestamoPrendario),
    ("credit_cards", "TarjetasCredito", TarjetaCredito),
]


@pytest.mark.parametrize("method, path, model", METHODS)
@patch.object(HttpClient, "request")
def test_each_method_reads_its_endpoint(
    mock_request: MagicMock, method: str, path: str, model: type
) -> None:
    mock_request.return_value = {"status": 200, "results": [ENTIDAD]}

    page = getattr(BCRAConnector().transparencia, method)()

    mock_request.assert_called_once_with(f"transparencia/v1.0/{path}")
    assert len(page) == page.count == 1
    assert [type(row) for row in page] == [model]
    assert page[0].codigo_entidad == 11


@pytest.mark.parametrize("method, path, model", METHODS)
@patch.object(HttpClient, "request")
def test_each_method_filters_by_entity(
    mock_request: MagicMock, method: str, path: str, model: type
) -> None:
    mock_request.return_value = {"status": 200, "results": []}

    getattr(BCRAConnector().transparencia, method)(11)

    mock_request.assert_called_once_with(f"transparencia/v1.0/{path}?codigoEntidad=11")


@patch.object(HttpClient, "request")
def test_a_negative_entity_never_reaches_the_api(mock_request: MagicMock) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        BCRAConnector().transparencia.time_deposits(-1)
    mock_request.assert_not_called()


@patch.object(HttpClient, "request")
def test_a_row_without_entity_names_the_field(mock_request: MagicMock) -> None:
    mock_request.return_value = {"results": [{"descripcionEntidad": "X"}]}
    with pytest.raises(BCRAApiError, match="codigoEntidad"):
        BCRAConnector().transparencia.time_deposits()


def test_fields_are_typed_and_nulls_kept() -> None:
    row = PlazoFijo.from_dict(PLAZO_FIJO)
    assert row.fecha_informacion == date(2026, 12, 15)
    assert row.monto_minimo_invertir == 5000.0
    assert isinstance(row.monto_minimo_invertir, float)
    assert row.plazo_minimo_invertir_dias == 4
    assert row.tasa_efectiva_anual_minima == 16.11
    assert row.denominacion is None


def test_to_dict_is_the_wire_format() -> None:
    assert PlazoFijo.from_dict(PLAZO_FIJO).to_dict() == PLAZO_FIJO


def test_first_instalment_is_read_as_the_api_sends_it() -> None:
    """The OpenAPI spec calls it cuotaInicialCada10k; the API sends cuotaInicial."""
    row = PrestamoPersonal.from_dict({**ENTIDAD, "cuotaInicial": 812.5})
    assert row.cuota_inicial == 812.5


def test_the_long_names_map_to_the_api_keys() -> None:
    row = TarjetaCredito.from_dict(
        {
            **ENTIDAD,
            "comisionMaximaAdministracionMantenimiento": 37500.0,
            "tasaEfectivaAnualMaximaAdelantoEfectivo": 105.81,
        }
    )
    assert row.comision_maxima_administracion_mantenimiento == 37500.0
    assert row.tasa_efectiva_anual_maxima_adelanto_efectivo == 105.81


@patch.object(HttpClient, "request")
def test_to_dataframe(mock_request: MagicMock) -> None:
    pytest.importorskip("pandas")
    mock_request.return_value = {"results": [PLAZO_FIJO, PLAZO_FIJO]}
    frame = BCRAConnector().transparencia.time_deposits().to_dataframe()
    assert len(frame) == 2
    assert str(frame["fechaInformacion"].dtype) == "datetime64[ns]"
    assert frame["tasaEfectivaAnualMinima"].iloc[0] == 16.11

"""
Unit tests for the Sector Externo client (``connector.sector_externo``).
The payloads are cut from the live API, September 2026.
"""

import copy
import logging
from datetime import date
from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

import pytest

from bcra_connector import BCRAApiError, BCRAConnector, BCRAServerError
from bcra_connector._http import HttpClient
from bcra_connector.sector_externo import as_periodo

BALANCE: Dict[str, Any] = {
    "periodo": "202609",
    "rubros": [
        {
            "codigo": 1014,
            "descripción": "Bienes",
            "monto": 3317.3628,
            "hijos": [
                {
                    "codigo": 1015,
                    "descripción": "Cobros por exportaciones de bienes",
                    "monto": 9534.169,
                    "hijos": [],
                },
                {
                    "codigo": 1016,
                    "descripción": "Pagos por importaciones de bienes",
                    "monto": 6216.8062,
                    "hijos": [],
                },
            ],
        }
    ],
}


def _sector(sector: int, monto: float) -> Dict[str, Any]:
    return {
        "sector": sector,
        "codigo": 1000,
        "descripción": "Cuenta Corriente",
        "monto": monto,
        "hijos": [],
    }


#: What the transport hands over for the bare list /sectores answers with.
SECTORES: Dict[str, List[Any]] = {
    "results": [
        {"periodo": "202609", "Sectores": [_sector(0, 30.0), _sector(10, 10.0)]}
    ]
}


@pytest.mark.parametrize(
    "value", ["202609", "2026-09", " 202609 ", 202609, date(2026, 9, 17)]
)
def test_a_month_can_be_written_in_several_ways(value: Any) -> None:
    assert as_periodo(value) == "202609"


@pytest.mark.parametrize("value", ["2026", "202613", "202600", "2026-09-17", "", 26])
def test_what_is_not_a_month_is_rejected(value: Any) -> None:
    with pytest.raises(ValueError, match="YYYYMM"):
        as_periodo(value)


@pytest.mark.parametrize(
    "method, path", [("market", "mercado"), ("balance", "balance")]
)
@patch.object(HttpClient, "request")
def test_trees(mock_request: MagicMock, method: str, path: str) -> None:
    mock_request.return_value = BALANCE

    result = getattr(BCRAConnector().sector_externo, method)("2026-09", 1014)

    mock_request.assert_called_once_with(
        f"indicadorescambiarios/v1/{path}?periodo=202609&codigoConcepto=1014"
    )
    assert result.periodo == "202609"
    assert result.has_data
    assert [c.codigo for c in result.walk()] == [1014, 1015, 1016]
    assert result.find(1016).monto == 6216.8062
    assert result.find(9999) is None


@patch.object(HttpClient, "request")
def test_an_unpublished_month_has_no_data(
    mock_request: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    """The API answers 200 with the whole tree, every amount in zero."""
    zeros = copy.deepcopy(BALANCE)
    zeros["rubros"][0]["monto"] = 0.0
    for hijo in zeros["rubros"][0]["hijos"]:
        hijo["monto"] = 0.0
    mock_request.return_value = zeros

    with caplog.at_level(logging.WARNING):
        result = BCRAConnector().sector_externo.balance("202612")

    assert len(list(result.walk())) == 3
    assert not result.has_data
    assert "202612" in caplog.text


@patch.object(HttpClient, "request")
def test_sectors(mock_request: MagicMock) -> None:
    mock_request.return_value = SECTORES

    result = BCRAConnector().sector_externo.sectors(202609, codigo_sector=10)

    mock_request.assert_called_once_with(
        "indicadorescambiarios/v1/sectores?periodo=202609&codigoSector=10"
    )
    assert [c.sector for c in result.conceptos] == [0, 10]
    found = result.find(1000, sector=10)
    assert found is not None and found.monto == 10.0


@patch.object(HttpClient, "request")
def test_sectors_of_an_unpublished_month(mock_request: MagicMock) -> None:
    mock_request.return_value = {"results": []}
    result = BCRAConnector().sector_externo.sectors("202612")
    assert result.conceptos == []
    assert not result.has_data


@patch.object(HttpClient, "request")
def test_sector_list(mock_request: MagicMock) -> None:
    mock_request.return_value = {"results": [{"codigo": 10, "descripcion": "Energía"}]}
    page = BCRAConnector().sector_externo.sector_list()
    mock_request.assert_called_once_with("indicadorescambiarios/v1/sectores/maestro")
    assert page[0].to_dict() == {"codigo": 10, "descripcion": "Energía"}


@patch.object(HttpClient, "request")
def test_concepts(mock_request: MagicMock) -> None:
    mock_request.return_value = {
        "conceptos": [
            {"tipo": "Balance Cambiario", "items": [{"id": 1014, "descripcion": "B"}]},
            {"tipo": "Mercado de Cambios", "items": [{"id": 5000, "descripcion": "R"}]},
        ]
    }
    page = BCRAConnector().sector_externo.concepts()
    assert [(c.tipo, c.id) for c in page] == [
        ("Balance Cambiario", 1014),
        ("Mercado de Cambios", 5000),
    ]
    assert page.count == 2
    assert page[0].to_dict() == {
        "tipo": "Balance Cambiario",
        "id": 1014,
        "descripcion": "B",
    }


@patch.object(HttpClient, "request")
def test_a_malformed_tree_names_the_field(mock_request: MagicMock) -> None:
    mock_request.return_value = {"periodo": "202609", "rubros": [{"codigo": 1}]}
    with pytest.raises(BCRAApiError, match="descripción"):
        BCRAConnector().sector_externo.market("202609")


@patch.object(HttpClient, "request")
def test_an_api_error_reaches_the_caller_as_it_was(mock_request: MagicMock) -> None:
    error = BCRAServerError("HTTP 503", 503)
    mock_request.side_effect = error
    with pytest.raises(BCRAServerError) as caught:
        BCRAConnector().sector_externo.market("202609")
    assert caught.value is error


@patch.object(HttpClient, "request")
def test_an_unexpected_error_says_what_was_being_read(mock_request: MagicMock) -> None:
    mock_request.side_effect = RuntimeError("boom")
    with pytest.raises(BCRAApiError, match="Error fetching mercado: boom"):
        BCRAConnector().sector_externo.market("202609")


@patch.object(HttpClient, "request")
def test_to_dict_keeps_the_tree(mock_request: MagicMock) -> None:
    mock_request.return_value = BALANCE
    result = BCRAConnector().sector_externo.balance("202609")
    assert result.to_dict() == {"periodo": "202609", "conceptos": BALANCE["rubros"]}


@patch.object(HttpClient, "request")
def test_to_dataframe_flattens_the_tree(mock_request: MagicMock) -> None:
    pytest.importorskip("pandas")
    mock_request.return_value = BALANCE
    frame = BCRAConnector().sector_externo.balance("202609").to_dataframe()
    assert "sector" not in frame.columns
    assert frame["codigo"].tolist() == [1014, 1015, 1016]
    assert frame["nivel"].tolist() == [1, 2, 2]
    assert frame["codigoPadre"].tolist()[1:] == [1014, 1014]


@patch.object(HttpClient, "request")
def test_to_dataframe_has_the_sector_when_there_is_one(mock_request: MagicMock) -> None:
    pytest.importorskip("pandas")
    mock_request.return_value = SECTORES
    frame = BCRAConnector().sector_externo.sectors("202609").to_dataframe()
    assert frame["sector"].tolist() == [0, 10]


@pytest.mark.parametrize(
    "body, expected",
    [([{"codigo": 1}], {"results": [{"codigo": 1}]}), ([], {"results": []})],
)
def test_the_transport_takes_a_bare_list(body: Any, expected: Any) -> None:
    """``dict()`` of a list of two-key objects doesn't fail: it returns their keys."""
    connector = BCRAConnector()
    response = MagicMock()
    response.json.return_value = body
    with patch.object(connector.session, "get", return_value=response):
        assert connector._http.request("x") == expected

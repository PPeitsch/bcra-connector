"""
Test suite for BCRAConnector class covering all methods and functionality.
"""

from datetime import date, datetime
from typing import Any, Callable, Dict, List
from unittest.mock import ANY, Mock, patch

import pytest
from requests.exceptions import ConnectionError, HTTPError, Timeout

from bcra_connector import BCRAApiError, BCRAConnector
from bcra_connector.cheques import Cheque, Entidad
from bcra_connector.models import Page
from bcra_connector.principales_variables import (
    DatosVariable,
    DetalleMonetaria,
    PrincipalesVariables,
)
from bcra_connector.rate_limiter import RateLimitConfig
from bcra_connector.timeout_config import TimeoutConfig


class TestBCRAConnector:
    """Test cases for BCRAConnector class."""

    @pytest.fixture
    def connector(self) -> BCRAConnector:
        """Create a BCRAConnector instance for testing."""
        return BCRAConnector(
            verify_ssl=False, rate_limit=RateLimitConfig(calls=100, period=1.0)
        )

    @pytest.fixture
    def mock_api_response(self) -> Callable[[Dict[str, Any], int], Mock]:
        """Create a mock API response."""

        def _create_response(data: Dict[str, Any], status_code: int = 200) -> Mock:
            response = Mock()
            response.headers = {}
            response.json.return_value = data
            response.status_code = status_code
            if status_code >= 400:
                response.raise_for_status.side_effect = HTTPError(response=response)
            else:
                response.raise_for_status.return_value = None
            return response

        return _create_response

    def test_init_default_values(self) -> None:
        """Test BCRAConnector initialization with default values."""
        connector_instance: BCRAConnector = BCRAConnector()
        assert connector_instance.verify_ssl is True
        assert connector_instance.session.headers["Accept-Language"] == "es-AR"
        assert isinstance(connector_instance.rate_limiter.config, RateLimitConfig)
        assert isinstance(connector_instance.timeout, TimeoutConfig)

    def test_init_custom_values(self) -> None:
        """Test BCRAConnector initialization with custom values."""
        rate_limit: RateLimitConfig = RateLimitConfig(calls=5, period=1.0)
        timeout: TimeoutConfig = TimeoutConfig(connect=5.0, read=30.0)
        connector_instance: BCRAConnector = BCRAConnector(
            language="en-US",
            verify_ssl=False,
            debug=True,
            rate_limit=rate_limit,
            timeout=timeout,
        )
        assert connector_instance.verify_ssl is False
        assert connector_instance.session.headers["Accept-Language"] == "en-US"
        assert connector_instance.rate_limiter.config.calls == 5
        assert connector_instance.timeout.connect == 5.0
        assert connector_instance.timeout.read == 30.0

    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_monetarias_list_success_v3(
        self,
        mock_get: Mock,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
        connector: BCRAConnector,
    ) -> None:
        """Test successful retrieval of principal variables (v4.0 format)."""
        mock_data_v4: Dict[str, Any] = {
            "results": [
                {
                    "idVariable": 1,
                    "descripcion": "Test Variable v4",
                    "categoria": "Indicadores Monetarios",
                    "tipoSerie": "Diaria",
                    "periodicidad": "D",
                    "unidadExpresion": "Millones",
                    "moneda": "ARS",
                    "primerFechaInformada": "2020-01-01",
                    "ultFechaInformada": "2024-03-05",
                    "ultValorInformado": 100.0,
                }
            ]
        }
        mock_get.return_value = mock_api_response(mock_data_v4, 200)
        result: List[PrincipalesVariables] = connector.monetarias.list()

        mock_get.assert_called_once_with(
            f"{connector._http.config.base_url}/estadisticas/v4.0/Monetarias",
            params={"Limit": connector._http.config.max_page_size, "Offset": 0},
            verify=False,
            timeout=ANY,
        )
        assert len(result) == 1
        pv = result[0]
        assert isinstance(pv, PrincipalesVariables)
        assert pv.id_variable == 1
        assert pv.descripcion == "Test Variable v4"
        assert pv.categoria == "Indicadores Monetarios"
        assert pv.ult_valor_informado == 100.0

    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_monetarias_list_empty_response_v3(
        self,
        mock_get: Mock,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
        connector: BCRAConnector,
    ) -> None:
        """Test handling of empty response for principal variables (v4.0)."""
        mock_get.return_value = mock_api_response({"results": []}, 200)
        result = connector.monetarias.list()

        assert isinstance(result, Page)
        assert len(result) == 0

    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_monetarias_series_success_v3(
        self,
        mock_get: Mock,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
        connector: BCRAConnector,
    ) -> None:
        """Test successful retrieval of variable data (v4.0 format)."""
        mock_data_v4: Dict[str, Any] = {
            "status": 200,
            "metadata": {"resultset": {"count": 2, "offset": 0, "limit": 10}},
            "results": [
                {
                    "idVariable": 1,
                    "detalle": [
                        {"fecha": "2024-03-04", "valor": 95.0},
                        {"fecha": "2024-03-05", "valor": 100.0},
                    ],
                }
            ],
        }
        mock_get.return_value = mock_api_response(mock_data_v4, 200)

        start_date = datetime(2024, 3, 1)
        end_date = datetime(2024, 3, 5)

        response: Page[DatosVariable] = connector.monetarias.series(
            1, desde=start_date, hasta=end_date, limit=10, offset=0
        )

        expected_url = (
            f"{connector._http.config.base_url}/estadisticas/v4.0/Monetarias/1"
        )
        expected_params = {
            "Desde": "2024-03-01",
            "Hasta": "2024-03-05",
            "Limit": 10,
            "Offset": 0,
        }
        mock_get.assert_called_once_with(
            expected_url, params=expected_params, verify=False, timeout=ANY
        )

        assert isinstance(response, Page)
        assert response.count == 2
        assert response.offset == 0
        assert response.limit == 10
        assert len(response) == 1
        dv = response[0]
        assert isinstance(dv, DatosVariable)
        assert dv.id_variable == 1
        assert len(dv.detalle) == 2
        assert dv.detalle[1].fecha == date(2024, 3, 5)
        assert dv.detalle[1].valor == 100.0

    @pytest.mark.parametrize(
        "count,offset,points,expected",
        [
            (25, 0, 10, True),  # first page
            (25, 10, 10, True),  # a middle page
            (25, 20, 5, False),  # the last page
            (20, 10, 10, False),  # the last page, full
            (5, 0, 5, False),  # the whole range in one page
            (0, 30, 0, False),  # past the end: an empty group and count 0
        ],
    )
    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_monetarias_series_has_more_counts_points(
        self,
        mock_get: Mock,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
        connector: BCRAConnector,
        count: int,
        offset: int,
        points: int,
        expected: bool,
    ) -> None:
        """`count` and `offset` are data points; the page holds one group (#185)."""
        detalle = [{"fecha": "2024-03-04", "valor": 1.0}] * points
        mock_get.return_value = mock_api_response(
            {
                "status": 200,
                "metadata": {
                    "resultset": {"count": count, "offset": offset, "limit": 10}
                },
                "results": [{"idVariable": 1, "detalle": detalle}],
            },
            200,
        )

        page = connector.monetarias.series(1, limit=10, offset=offset)

        assert len(page) == 1
        assert page.has_more is expected
        assert page.received == points

    def test_monetarias_series_invalid_dates_v3(self, connector: BCRAConnector) -> None:
        """Test handling of invalid date ranges (v4.0)."""
        with pytest.raises(
            ValueError,
            match="'desde' date must be earlier than or equal to 'hasta' date",
        ):
            connector.monetarias.series(1, datetime(2024, 3, 5), datetime(2024, 3, 1))

    def test_monetarias_series_invalid_limit_offset_v3(
        self, connector: BCRAConnector
    ) -> None:
        """Test validation for limit and offset in monetarias.series (v4.0)."""
        valid_date = datetime(2024, 1, 1)
        with pytest.raises(ValueError, match="Limit must be between 10 and 3000"):
            connector.monetarias.series(1, desde=valid_date, limit=5)
        with pytest.raises(ValueError, match="Limit must be between 10 and 3000"):
            connector.monetarias.series(1, desde=valid_date, limit=3001)
        with pytest.raises(ValueError, match="Offset must be non-negative"):
            connector.monetarias.series(1, desde=valid_date, offset=-1)
        try:
            connector.monetarias.series(1, desde=valid_date, limit=10, offset=0)
        except ValueError:
            pytest.fail("Valid limit/offset raised ValueError unexpectedly.")

    @patch("bcra_connector.clients.monetarias.MonetariasClient.series")
    def test_monetarias_latest_success_v3(
        self, mock_series: Mock, connector: BCRAConnector
    ) -> None:
        """Test successful retrieval of latest value (using v4.0)."""
        mock_response_data = Page(
            count=3,
            offset=0,
            limit=10,
            results=[
                DatosVariable(
                    id_variable=1,
                    detalle=[
                        DetalleMonetaria(fecha=date(2024, 3, 3), valor=95.0),
                        DetalleMonetaria(fecha=date(2024, 3, 5), valor=100.0),
                        DetalleMonetaria(fecha=date(2024, 3, 4), valor=97.5),
                    ],
                )
            ],
        )
        mock_series.return_value = mock_response_data

        result = connector.monetarias.latest(1)

        mock_series.assert_any_call(1, limit=10)

        assert isinstance(result, DetalleMonetaria)
        assert result.fecha == date(2024, 3, 5)
        assert result.valor == 100.0

    @patch("bcra_connector.clients.monetarias.MonetariasClient.series")
    def test_monetarias_latest_no_data_v3(
        self, mock_series: Mock, connector: BCRAConnector
    ) -> None:
        """Test handling of no data for latest value (using v4.0)."""
        mock_empty_response: Page[DatosVariable] = Page(
            results=[], count=0, offset=0, limit=10
        )
        mock_series.side_effect = [mock_empty_response, mock_empty_response]

        with pytest.raises(BCRAApiError, match="No data available for variable 1"):
            connector.monetarias.latest(1)

        assert mock_series.call_count == 2
        mock_series.assert_any_call(1, limit=10)
        mock_series.assert_any_call(1, desde=ANY, hasta=ANY, limit=ANY)

    @patch("bcra_connector.clients.monetarias.MonetariasClient.series")
    def test_monetarias_latest_fallback_success(
        self, mock_series: Mock, connector: BCRAConnector
    ) -> None:
        """Test fallback scenario where first query is empty but 30-day query succeeds."""
        # First call with limit=10 returns empty results
        mock_empty_response: Page[DatosVariable] = Page(
            results=[], count=0, offset=0, limit=10
        )
        # Second call (30-day fallback) returns data
        mock_fallback_response = Page(
            count=2,
            offset=0,
            limit=30,
            results=[
                DatosVariable(
                    id_variable=1,
                    detalle=[
                        DetalleMonetaria(fecha=date(2024, 2, 1), valor=50.0),
                        DetalleMonetaria(fecha=date(2024, 2, 15), valor=75.0),
                    ],
                )
            ],
        )
        mock_series.side_effect = [
            mock_empty_response,
            mock_fallback_response,
        ]

        result = connector.monetarias.latest(1)

        # Verify both calls were made
        assert mock_series.call_count == 2
        mock_series.assert_any_call(1, limit=10)
        mock_series.assert_any_call(1, desde=ANY, hasta=ANY, limit=ANY)

        # Verify we got the latest from fallback data
        assert isinstance(result, DetalleMonetaria)
        assert result.fecha == date(2024, 2, 15)
        assert result.valor == 75.0

    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_cheques_entities_success(
        self,
        mock_get: Mock,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
        connector: BCRAConnector,
    ) -> None:
        """Test successful retrieval of financial entities."""
        mock_data: Dict[str, Any] = {
            "results": [
                {"codigoEntidad": 11, "denominacion": "BANCO DE LA NACION ARGENTINA"},
                {
                    "codigoEntidad": 14,
                    "denominacion": "BANCO DE LA PROVINCIA DE BUENOS AIRES",
                },
            ]
        }
        mock_get.return_value = mock_api_response(mock_data, 200)
        result: List[Entidad] = connector.cheques.entities()

        mock_get.assert_called_once_with(
            f"{connector._http.config.base_url}/cheques/v1.0/entidades",
            params=None,
            verify=False,
            timeout=ANY,
        )
        assert len(result) == 2
        assert all(isinstance(entity, Entidad) for entity in result)
        assert result[0].codigo_entidad == 11

    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_cheques_reported_success(
        self,
        mock_get: Mock,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
        connector: BCRAConnector,
    ) -> None:
        """Test successful retrieval of reported check information."""
        mock_data_dict: Dict[str, Any] = {
            "results": {
                "numeroCheque": 20377516,
                "denunciado": True,
                "fechaProcesamiento": "2024-03-05",
                "denominacionEntidad": "BANCO DE LA NACION ARGENTINA",
                "detalles": [
                    {
                        "sucursal": 524,
                        "numeroCuenta": 5240055962,
                        "causal": "Denuncia por robo",
                    }
                ],
            }
        }
        mock_get.return_value = mock_api_response(mock_data_dict, 200)
        result: Cheque = connector.cheques.reported(11, 20377516)

        mock_get.assert_called_once_with(
            f"{connector._http.config.base_url}/cheques/v1.0/denunciados/11/20377516",
            params=None,
            verify=False,
            timeout=ANY,
        )
        assert isinstance(result, Cheque)
        assert result.numero_cheque == 20377516

    def test_error_handling_timeout(self, connector: BCRAConnector) -> None:
        """Test timeout error handling."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            mock_get.side_effect = Timeout("Request timed out")
            with pytest.raises(BCRAApiError, match="Request timed out"):
                connector.monetarias.list()

    def test_error_handling_connection_error(self, connector: BCRAConnector) -> None:
        """Test connection error handling."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            mock_get.side_effect = ConnectionError("Connection failed")
            with pytest.raises(
                BCRAApiError, match="API request failed: Connection error"
            ):
                connector.monetarias.list()

    def test_error_handling_http_error_generic(
        self,
        connector: BCRAConnector,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
    ) -> None:
        """Test generic HTTP error handling (non-404)."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            mock_resp = mock_api_response({"errorMessages": ["Server Issue"]}, 500)
            mock_get.return_value = mock_resp

            with pytest.raises(BCRAApiError, match="HTTP 500"):
                connector.monetarias.list()

    def test_error_handling_http_404_error(
        self,
        connector: BCRAConnector,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
    ) -> None:
        """Test 404 HTTP error handling from _make_request."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            variable_id_for_test = 99999
            mocked_api_url_path = f"estadisticas/v4.0/Monetarias/{variable_id_for_test}"
            full_mocked_url = f"{connector._http.config.base_url}/{mocked_api_url_path}"
            api_error_content_message = "Recurso Especifico No Encontrado"

            mock_resp = mock_api_response(
                {"errorMessages": [api_error_content_message]}, 404
            )
            mock_resp.url = full_mocked_url

            mock_get.return_value = mock_resp

            expected_match_pattern = r"Resource not found \(404\)"

            with pytest.raises(BCRAApiError, match=expected_match_pattern) as exc_info:
                connector.monetarias.series(variable_id_for_test)

            assert full_mocked_url in str(exc_info.value)
            assert api_error_content_message in str(exc_info.value)
            assert "HTTP 404" in str(exc_info.value)

    def test_rate_limiting(self, connector: BCRAConnector) -> None:
        """Test rate limiting functionality."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            mock_get.return_value = Mock(
                json=lambda: {"results": []},
                status_code=200,
                raise_for_status=lambda: None,
            )

            for _ in range(connector.rate_limiter.config.burst):
                delay = connector.rate_limiter.acquire()
                assert delay == 0.0

            delay_needed = connector.rate_limiter.acquire()
            assert delay_needed > 0.0
            assert connector.rate_limiter.is_limited

    @pytest.mark.parametrize(
        "response_code,error_messages,expected_match",
        [
            (400, ["Bad Request"], "HTTP 400"),
            (404, ["Not Found"], "Resource not found"),
            (
                500,
                ["Internal Server Error"],
                "El servidor del BCRA rechazó la conexión (HTTP 500)",
            ),
            (
                503,
                ["Service Unavailable"],
                "El servidor del BCRA rechazó la conexión (HTTP 503)",
            ),
            (429, ["Too Many Requests"], "HTTP 429"),
        ],
    )
    def test_error_responses_v3(
        self,
        connector: BCRAConnector,
        response_code: int,
        error_messages: List[str],
        expected_match: str,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
    ) -> None:
        """Test handling of various error responses using a v4.0 endpoint."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            mock_response_obj: Mock = mock_api_response(
                {"errorMessages": error_messages},
                response_code,
            )
            if response_code >= 400:
                mock_response_obj.raise_for_status.side_effect = HTTPError(
                    response=mock_response_obj
                )

            mock_get.return_value = mock_response_obj

            with pytest.raises(BCRAApiError) as exc_info:
                connector.monetarias.list()

            assert expected_match in str(exc_info.value)
            if error_messages:
                assert all(msg in str(exc_info.value) for msg in error_messages)

    @patch("bcra_connector.bcra_connector.requests.Session.get")
    def test_error_handling_http_500_html_body(
        self,
        mock_get: Mock,
        connector: BCRAConnector,
    ) -> None:
        """Test that HTTP 500 with an HTML (non-JSON) body yields a clear BCRAApiError.

        This simulates the real scenario where the BCRA server is down and returns
        an HTML error page instead of JSON, which previously caused confusing internal
        parse errors ('DatosVariable object has no attribute ...' style).
        """
        mock_resp = Mock()
        mock_resp.status_code = 500
        mock_resp.url = (
            f"{connector._http.config.base_url}/estadisticas/v4.0/Monetarias"
        )
        mock_resp.reason = "Internal Server Error"
        # Simulate a server returning HTML instead of JSON
        mock_resp.json.side_effect = ValueError("No JSON object could be decoded")
        mock_resp.raise_for_status.side_effect = HTTPError(response=mock_resp)
        mock_get.return_value = mock_resp

        with pytest.raises(BCRAApiError) as exc_info:
            connector.monetarias.list()

        error_text = str(exc_info.value)
        assert "El servidor del BCRA rechazó la conexión (HTTP 500)" in error_text
        assert "caído o sobrecargado" in error_text
        # Must NOT surface an internal parse error
        assert "has no attribute" not in error_text
        assert "JSONDecodeError" not in error_text

    @pytest.mark.parametrize("transient_code", [429, 500, 502, 503, 504])
    def test_transient_http_errors_are_retried(
        self,
        connector: BCRAConnector,
        transient_code: int,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
    ) -> None:
        """Transient 429/5xx responses retry with backoff instead of failing."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            with patch("bcra_connector._http.time.sleep") as mock_sleep:
                error_response: Mock = mock_api_response(
                    {"errorMessages": ["Transient"]}, transient_code
                )
                error_response.raise_for_status.side_effect = HTTPError(
                    response=error_response
                )
                mock_get.side_effect = [
                    error_response,
                    mock_api_response({"results": []}, 200),
                ]

                result: List[PrincipalesVariables] = connector.monetarias.list()

                assert result == []
                assert mock_get.call_count == 2
                mock_sleep.assert_called_once_with(connector._http.config.retry_delay)

    def test_transient_http_error_raises_after_max_retries(
        self,
        connector: BCRAConnector,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
    ) -> None:
        """A 5xx that never recovers raises only after ``retries`` attempts."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            with patch("bcra_connector._http.time.sleep"):
                error_response: Mock = mock_api_response(
                    {"errorMessages": ["Service Unavailable"]}, 503
                )
                error_response.raise_for_status.side_effect = HTTPError(
                    response=error_response
                )
                mock_get.return_value = error_response

                with pytest.raises(BCRAApiError) as exc_info:
                    connector.monetarias.list()

                retries = connector._http.config.max_retries
                assert mock_get.call_count == retries
                assert f"tras {retries} intentos" in str(exc_info.value)

    def test_retry_mechanism(
        self,
        connector: BCRAConnector,
        mock_api_response: Callable[[Dict[str, Any], int], Mock],
    ) -> None:
        """Test retry mechanism for failed requests."""
        with patch("bcra_connector.bcra_connector.requests.Session.get") as mock_get:
            final_response = mock_api_response({"results": []}, 200)
            mock_get.side_effect = [
                ConnectionError("First attempt failed"),
                Timeout("Second attempt failed"),
                final_response,
            ]

            result: List[PrincipalesVariables] = connector.monetarias.list()
            assert result == []
            assert mock_get.call_count == 3

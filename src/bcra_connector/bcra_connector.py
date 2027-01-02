"""
BCRA API client implementation for accessing financial data from Argentina's Central Bank.
Provides interfaces for variables, checks, and currency exchange rate data endpoints.
Handles rate limiting, retries, and error cases.
"""

import logging
import os
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar, Union

import requests

from ._http import _redact  # noqa: F401  (re-exported: used by the tests)
from ._http import HttpClient, TransportConfig
from .clients import (
    CambiariasClient,
    ChequesClient,
    DeudoresClient,
    MonetariasClient,
    SectorExternoClient,
    TransparenciaClient,
)
from .exceptions import (  # noqa: F401  (re-exported for backwards compatibility)
    BCRAApiError,
    BCRANotFoundError,
    BCRARateLimitError,
    BCRAServerError,
)
from .rate_limiter import RateLimitConfig, RateLimiter
from .timeout_config import TimeoutConfig

T = TypeVar("T")


def _has_active_handler(logger: logging.Logger) -> bool:
    """Whether a record from ``logger`` would reach a handler other than NullHandler."""
    current: Optional[logging.Logger] = logger
    while current is not None:
        if any(not isinstance(h, logging.NullHandler) for h in current.handlers):
            return True
        if not current.propagate:
            return False
        current = current.parent
    return False


class BCRAConnector:
    """
    A connector for the BCRA (Banco Central de la República Argentina) APIs.

    This class provides methods to interact with various BCRA APIs, including
    Principales Variables (Monetarias v4.0), Cheques, Estadísticas Cambiarias,
    Central de Deudores, Régimen de Transparencia and Sector Externo.
    """

    # A conservative client-side guess, not a limit published by the BCRA (it
    # publishes none). The Central de Deudores has answered 429 at about 5 req/s.
    DEFAULT_RATE_LIMIT = RateLimitConfig(calls=2, period=1.0)
    DEFAULT_TIMEOUT = TimeoutConfig.default()

    def __init__(
        self,
        language: str = "es",
        verify_ssl: Union[bool, str, "os.PathLike[str]"] = True,
        debug: bool = False,
        rate_limit: Optional[RateLimitConfig] = None,
        timeout: Optional[Union[TimeoutConfig, float]] = None,
        session: Optional[requests.Session] = None,
        base_url: str = "https://api.bcra.gob.ar",
        retries: int = 3,
        retry_delay: float = 1,
        max_pages: int = 100,
        cache_ttl: float = 300.0,
        page_size: int = 3000,
        fx_page_size: int = 1000,
        max_retry_after: float = 30.0,
    ):
        """Initialize the BCRAConnector.

        :param language: The language asked of the API, "es" (the default) or "en".
                      A region is dropped ("es-AR" is sent as "es"), because
                      Monetarias v4.0 has answered 500 to it.
        :param verify_ssl: Whether to verify SSL certificates, defaults to True.
                           A path to a CA bundle (e.g. a corporate proxy's CA)
                           verifies against that bundle instead, as in requests.
        :param debug: Opt-in debug logging, defaults to False. Sets the
                      ``bcra_connector`` loggers to DEBUG and, if no handler is
                      configured, adds one writing to stderr. Without it the
                      library leaves logging configuration to the application.
        :param rate_limit: Client-side rate limiting, defaults to DEFAULT_RATE_LIMIT
                      (2 calls per second). The BCRA doesn't publish its limits:
                      the default is a conservative guess, not an official figure.
                      The limiter is per connector, so several processes or
                      workers don't coordinate: sharing a budget between them is
                      up to the application.
        :param timeout: Request timeout configuration, can be TimeoutConfig or float,
                      defaults to DEFAULT_TIMEOUT
        :param session: A ``requests.Session`` to use instead of a new one, for
                      custom adapters, proxies or tests. The caller keeps ownership:
                      ``close()`` leaves it open.
        :param base_url: Root of the BCRA API, defaults to
                      "https://api.bcra.gob.ar". Point it elsewhere for a mock
                      server or a proxy.
        :param retries: Attempts per request before giving up, defaults to 3.
        :param retry_delay: Base delay between retries in seconds, defaults to 1.
                      It backs off exponentially: delay * 2 ** attempt. A 429 or
                      503 with a ``Retry-After`` header waits what the server asks
                      instead, up to ``max_retry_after``.
        :param max_retry_after: Longest wait honoured from a ``Retry-After``
                      header, in seconds, defaults to 30. A longer value is cut
                      down to it, so a bad header can't hang the caller.
        :param max_pages: Safety cap on the pages the helpers that walk a whole
                      range will fetch, defaults to 100.
        :param cache_ttl: How long name lookups reuse the variables catalog and
                      the entities list, in seconds, defaults to 300. 0 disables
                      the cache. Public fetch methods are never cached.
        :param page_size: Page size asked of Monetarias v4.0, defaults to 3000,
                      the largest it accepts. Without an explicit limit the API
                      returns 1000.
        :param fx_page_size: Page size asked of Estadísticas Cambiarias v1.0,
                      defaults to 1000, the largest it accepts.
        """
        # A library must not configure logging: handlers and levels belong to the
        # application. ``debug=True`` is the only, explicit, exception.
        self.logger = logging.getLogger(__name__)
        if debug:
            self.logger.setLevel(logging.DEBUG)
            if not _has_active_handler(self.logger):
                handler = logging.StreamHandler()
                handler.setFormatter(
                    logging.Formatter(
                        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                    )
                )
                self.logger.addHandler(handler)

        if isinstance(timeout, (int, float)):
            resolved_timeout = TimeoutConfig.from_total(float(timeout))
        elif isinstance(timeout, TimeoutConfig):
            resolved_timeout = timeout
        else:
            resolved_timeout = self.DEFAULT_TIMEOUT

        self._http = HttpClient(
            logger=self.logger,
            config=TransportConfig(
                base_url=base_url,
                max_retries=retries,
                retry_delay=retry_delay,
                max_retry_after=max_retry_after,
                max_pages=max_pages,
                cache_ttl=cache_ttl,
                max_page_size=page_size,
                fx_max_page_size=fx_page_size,
            ),
            language=language,
            verify_ssl=verify_ssl,
            timeout=resolved_timeout,
            rate_limiter=RateLimiter(rate_limit or self.DEFAULT_RATE_LIMIT),
            session=session,
        )
        self.cheques = ChequesClient(self._http)
        self.monetarias = MonetariasClient(self._http)
        self.cambiarias = CambiariasClient(self._http)
        self.deudores = DeudoresClient(self._http)
        self.transparencia = TransparenciaClient(self._http)
        self.sector_externo = SectorExternoClient(self._http)

    # The transport owns these; the properties read through to it.
    @property
    def session(self) -> requests.Session:
        """The underlying ``requests`` session."""
        return self._http.session

    @session.setter
    def session(self, value: requests.Session) -> None:
        self._http.session = value

    @property
    def verify_ssl(self) -> Union[bool, str]:
        """Whether (or against which CA bundle) certificates are verified."""
        return self._http.verify_ssl

    @property
    def timeout(self) -> TimeoutConfig:
        """Connect/read timeouts used for every request."""
        return self._http.timeout

    @property
    def rate_limiter(self) -> RateLimiter:
        """The client-side rate limiter."""
        return self._http.rate_limiter

    def close(self) -> None:
        """Close the HTTP session and its pooled connections.

        A session passed in by the caller is left open: whoever created it closes it.
        """
        self._http.close()

    def __enter__(self) -> "BCRAConnector":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _make_request(
        self, endpoint: str, params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make a request to the BCRA API with retry logic and rate limiting."""
        return self._http.request(endpoint, params)

    def clear_cache(self) -> None:
        """Drop the cached catalogs so the next name lookup fetches them again."""
        self._http.clear_cache()

    def _cached(self, key: str, loader: Callable[[], T]) -> T:
        """Return ``loader()``, reusing its last result for ``cache_ttl`` seconds."""
        return self._http.cached(key, loader)

    def _collect_pages(
        self,
        fetch_page: Callable[[int, int], Tuple[List[T], Optional[int]]],
        page_size: int,
        what: str,
        start: int = 0,
    ) -> List[T]:
        """Fetch consecutive pages until the results are exhausted."""
        return self._http.collect_pages(fetch_page, page_size, what, start)

"""Estadísticas del Sector Externo – Evolución del mercado de cambios v1.0."""

from typing import Any, Dict, List, Optional

from ..models import Page, optional, require
from ..sector_externo import (
    ConceptoCambiario,
    ConceptoInfo,
    EvolucionCambiaria,
    PeriodLike,
    Sector,
    as_periodo,
)
from .base import DomainClient

_BASE = "indicadorescambiarios/v1"


def _conceptos(data: Dict[str, Any], key: str) -> List[ConceptoCambiario]:
    return [
        ConceptoCambiario.from_dict(c) for c in optional(data, key, list, default=[])
    ]


class SectorExternoClient(DomainClient):
    """The foreign exchange market, by month (``connector.sector_externo``).

    There is data since January 2003. A month is published on the date set in the
    BCRA's calendar, and until then the API answers with zeros or with nothing: check
    :attr:`~bcra_connector.EvolucionCambiaria.has_data`.
    """

    def _query(
        self,
        path: str,
        periodo: str,
        codigo_concepto: Optional[int],
        codigo_sector: Optional[int] = None,
    ) -> str:
        endpoint = f"{_BASE}/{path}?periodo={periodo}"
        if codigo_sector is not None:
            endpoint += f"&codigoSector={codigo_sector}"
        if codigo_concepto is not None:
            endpoint += f"&codigoConcepto={codigo_concepto}"
        return endpoint

    def _checked(self, evolucion: EvolucionCambiaria, what: str) -> EvolucionCambiaria:
        if not evolucion.has_data:
            self.logger.warning(
                f"No amounts in {what} for {evolucion.periodo}: the month may not be "
                f"published yet"
            )
        return evolucion

    def _tree(
        self, path: str, periodo: PeriodLike, codigo_concepto: Optional[int]
    ) -> EvolucionCambiaria:
        month = as_periodo(periodo)
        self.logger.info(f"Fetching {path} for {month}")
        conceptos = self._payload(
            self._query(path, month, codigo_concepto),
            lambda data: _conceptos(data, "rubros"),
            path,
        )
        return self._checked(EvolucionCambiaria(month, conceptos), path)

    def market(
        self, periodo: PeriodLike, codigo_concepto: Optional[int] = None
    ) -> EvolucionCambiaria:
        """
        Fetch the foreign exchange market (Mercado de Cambios) of a month.

        Amounts are in millions of dollars, the outflows negative.

        :param periodo: The month: a ``date``, ``"YYYYMM"``, ``"YYYY-MM"`` or ``YYYYMM``.
        :param codigo_concepto: Only this concept and the ones below it.
        :return: An EvolucionCambiaria with the tree of concepts.
        :raises ValueError: If the period is not a month.
        :raises BCRAApiError: If the API request fails.
        """
        return self._tree("mercado", periodo, codigo_concepto)

    def balance(
        self, periodo: PeriodLike, codigo_concepto: Optional[int] = None
    ) -> EvolucionCambiaria:
        """
        Fetch the exchange balance (Balance Cambiario) of a month.

        Amounts are in millions of dollars. Unlike in :meth:`market`, the outflows are
        positive, and a concept split into inflows and outflows is their difference.

        :param periodo: The month: a ``date``, ``"YYYYMM"``, ``"YYYY-MM"`` or ``YYYYMM``.
        :param codigo_concepto: Only this concept and the ones below it.
        :return: An EvolucionCambiaria with the tree of concepts.
        :raises ValueError: If the period is not a month.
        :raises BCRAApiError: If the API request fails.
        """
        return self._tree("balance", periodo, codigo_concepto)

    def sectors(
        self,
        periodo: PeriodLike,
        codigo_sector: Optional[int] = None,
        codigo_concepto: Optional[int] = None,
    ) -> EvolucionCambiaria:
        """
        Fetch the market of a month, broken down by sector.

        Amounts are in **dollars**, not in millions, the outflows negative. Sector 0 is
        the total of the others: leave it out before adding up sectors.

        :param periodo: The month: a ``date``, ``"YYYYMM"``, ``"YYYY-MM"`` or ``YYYYMM``.
        :param codigo_sector: Only this sector. See :meth:`sector_list`.
        :param codigo_concepto: Only this concept and the ones below it.
        :return: An EvolucionCambiaria with a tree of concepts per sector.
        :raises ValueError: If the period is not a month.
        :raises BCRAApiError: If the API request fails.
        """
        month = as_periodo(periodo)
        self.logger.info(f"Fetching sectors for {month}")
        rows = self._list(
            self._query("sectores", month, codigo_concepto, codigo_sector),
            lambda row: _conceptos(row, "Sectores"),
            "sectores",
        )
        conceptos = [concepto for row in rows for concepto in row]
        return self._checked(EvolucionCambiaria(month, conceptos), "sectores")

    def sector_list(self) -> Page[Sector]:
        """
        Fetch the catalog of sectors.

        :return: A Page of Sector objects.
        :raises BCRAApiError: If the API request fails.
        """
        self.logger.info("Fetching the catalog of sectors")
        return self._list(f"{_BASE}/sectores/maestro", Sector.from_dict, "maestro")

    def concepts(self) -> Page[ConceptoInfo]:
        """
        Fetch the catalog of concepts of the three trees.

        :return: A Page of ConceptoInfo objects.
        :raises BCRAApiError: If the API request fails.
        """

        def parse(data: Dict[str, Any]) -> List[ConceptoInfo]:
            return [
                ConceptoInfo(
                    tipo=require(grupo, "tipo", str),
                    id=require(item, "id", int),
                    descripcion=require(item, "descripcion", str),
                )
                for grupo in require(data, "conceptos", list)
                for item in optional(grupo, "items", list, default=[])
            ]

        self.logger.info("Fetching the catalog of concepts")
        rows = self._payload(f"{_BASE}/concepto", parse, "concepto")
        return Page(rows, count=len(rows))

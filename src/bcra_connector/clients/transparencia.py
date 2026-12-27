"""Régimen de Transparencia v1.0."""

from typing import Any, Callable, Dict, Optional, TypeVar

from ..models import Page
from ..transparencia import (
    CajaAhorro,
    PaqueteProductos,
    PlazoFijo,
    PrestamoHipotecario,
    PrestamoPersonal,
    PrestamoPrendario,
    TarjetaCredito,
)
from .base import DomainClient

T = TypeVar("T")


class TransparenciaClient(DomainClient):
    """What each entity offers, and at what price (``connector.transparencia``).

    Every method takes an optional ``codigo_entidad`` (the codes are those of
    ``connector.cheques.entities()``) and, without it, returns all the entities. An
    entity that doesn't report the product raises
    :class:`~bcra_connector.BCRANotFoundError`.

    The entities load the data themselves and some rows are years old: check
    ``fecha_informacion`` before comparing.
    """

    def _products(
        self,
        path: str,
        parser: Callable[[Dict[str, Any]], T],
        what: str,
        codigo_entidad: Optional[int],
    ) -> Page[T]:
        endpoint = f"transparencia/v1.0/{path}"
        if codigo_entidad is not None:
            if codigo_entidad < 0:
                raise ValueError("Entity code must be non-negative")
            endpoint += f"?codigoEntidad={codigo_entidad}"
        self.logger.info(f"Fetching {what}")
        page = self._list(endpoint, parser, what)
        self.logger.info(f"Successfully fetched {len(page)} {what}")
        return page

    def savings_accounts(
        self, codigo_entidad: Optional[int] = None
    ) -> Page[CajaAhorro]:
        """
        Fetch the savings accounts.

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of CajaAhorro objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "CajasAhorros", CajaAhorro.from_dict, "savings accounts", codigo_entidad
        )

    def packages(self, codigo_entidad: Optional[int] = None) -> Page[PaqueteProductos]:
        """
        Fetch the packages of products.

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of PaqueteProductos objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "PaquetesProductos", PaqueteProductos.from_dict, "packages", codigo_entidad
        )

    def time_deposits(self, codigo_entidad: Optional[int] = None) -> Page[PlazoFijo]:
        """
        Fetch the time deposits (plazos fijos).

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of PlazoFijo objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "PlazosFijos", PlazoFijo.from_dict, "time deposits", codigo_entidad
        )

    def personal_loans(
        self, codigo_entidad: Optional[int] = None
    ) -> Page[PrestamoPersonal]:
        """
        Fetch the personal loans.

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of PrestamoPersonal objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "Prestamos/Personales",
            PrestamoPersonal.from_dict,
            "personal loans",
            codigo_entidad,
        )

    def mortgages(
        self, codigo_entidad: Optional[int] = None
    ) -> Page[PrestamoHipotecario]:
        """
        Fetch the mortgages (préstamos hipotecarios).

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of PrestamoHipotecario objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "Prestamos/Hipotecarios",
            PrestamoHipotecario.from_dict,
            "mortgages",
            codigo_entidad,
        )

    def pledge_loans(
        self, codigo_entidad: Optional[int] = None
    ) -> Page[PrestamoPrendario]:
        """
        Fetch the loans secured by a pledge (préstamos prendarios), such as car loans.

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of PrestamoPrendario objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "Prestamos/Prendarios",
            PrestamoPrendario.from_dict,
            "pledge loans",
            codigo_entidad,
        )

    def credit_cards(
        self, codigo_entidad: Optional[int] = None
    ) -> Page[TarjetaCredito]:
        """
        Fetch the credit cards.

        :param codigo_entidad: Only this entity's. Defaults to all of them.
        :return: A Page of TarjetaCredito objects.
        :raises ValueError: If the entity code is negative.
        :raises BCRANotFoundError: If the entity reports none.
        :raises BCRAApiError: If the API request fails.
        """
        return self._products(
            "TarjetasCredito", TarjetaCredito.from_dict, "credit cards", codigo_entidad
        )

"""
Data models for the BCRA Estadísticas del Sector Externo API.
Defines classes for the monthly trees of concepts of the foreign exchange market.
"""

import re
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Optional, Union

from ..models import optional, require, to_dataframe

if TYPE_CHECKING:
    import pandas as pd

#: What a month is accepted as: a ``date`` (its day is ignored), ``"202609"``,
#: ``"2026-09"`` or ``202609``.
PeriodLike = Union[date, str, int]

_PERIODO = re.compile(r"^(\d{4})-?(0[1-9]|1[0-2])$")


def as_periodo(value: PeriodLike) -> str:
    """Normalize a month to the ``YYYYMM`` the API takes.

    :param value: A ``date``, ``"YYYYMM"``, ``"YYYY-MM"`` or the number ``YYYYMM``.
    :raises ValueError: If it is not a month.
    """
    if isinstance(value, date):
        return f"{value.year:04d}{value.month:02d}"
    match = _PERIODO.match(str(value).strip())
    if match is None:
        raise ValueError(f"'periodo' must be a month (YYYYMM), got {value!r}")
    return "".join(match.groups())


@dataclass
class ConceptoCambiario:
    """
    One concept of a tree, with the ones it breaks down into.

    :param codigo: The concept's code
    :param descripcion: The concept's name
    :param monto: The amount. The one of a parent already takes its children into
        account, so adding up a whole tree counts them more than once
    :param hijos: The concepts it breaks down into
    :param sector: The sector's code, only in ``sectors()``. 0 is the total
    """

    codigo: int
    descripcion: str
    monto: float
    hijos: List["ConceptoCambiario"] = field(default_factory=list)
    sector: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConceptoCambiario":
        """Create a ConceptoCambiario instance from a dictionary."""
        return cls(
            codigo=require(data, "codigo", int),
            descripcion=require(data, "descripción", str),
            monto=require(data, "monto", float),
            hijos=[cls.from_dict(h) for h in optional(data, "hijos", list, default=[])],
            sector=optional(data, "sector", int),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert the instance to a dictionary."""
        result: Dict[str, Any] = {} if self.sector is None else {"sector": self.sector}
        result.update(
            {
                "codigo": self.codigo,
                "descripción": self.descripcion,
                "monto": self.monto,
                "hijos": [h.to_dict() for h in self.hijos],
            }
        )
        return result

    def walk(self) -> Iterator["ConceptoCambiario"]:
        """This concept and every one below it, parents first."""
        yield self
        for hijo in self.hijos:
            yield from hijo.walk()


@dataclass
class EvolucionCambiaria:
    """
    The concepts of one month.

    :param periodo: The month, as ``YYYYMM``
    :param conceptos: The concepts at the top of the tree
    """

    periodo: str
    conceptos: List[ConceptoCambiario]

    @property
    def has_data(self) -> bool:
        """Whether any concept has an amount.

        For a month that isn't published yet the API doesn't fail: it returns either
        nothing or the whole tree with zeros. Both are ``False`` here.
        """
        return any(c.monto != 0 for c in self.walk())

    def walk(self) -> Iterator[ConceptoCambiario]:
        """Every concept of the month, parents first."""
        for concepto in self.conceptos:
            yield from concepto.walk()

    def find(
        self, codigo: int, sector: Optional[int] = None
    ) -> Optional[ConceptoCambiario]:
        """The concept with that code, or ``None``.

        :param codigo: The concept's code.
        :param sector: Only within this sector. Without it, the first match.
        """
        for concepto in self.walk():
            if concepto.codigo == codigo and sector in (None, concepto.sector):
                return concepto
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert the instance to a dictionary."""
        return {
            "periodo": self.periodo,
            "conceptos": [c.to_dict() for c in self.conceptos],
        }

    def to_dataframe(self) -> "pd.DataFrame":
        """
        Convert the tree to a pandas DataFrame, one row per concept.

        ``nivel`` is the depth, 1 at the top, and ``codigoPadre`` the concept above.
        There is a ``sector`` column only when the concepts have one. The amount of a
        parent already takes its children into account: filter before adding up.

        Requires pandas: ``pip install bcra-connector[pandas]``

        :raises ImportError: If pandas is not installed.
        """
        rows: List[Dict[str, Any]] = []

        def add(concepto: ConceptoCambiario, padre: Optional[int], nivel: int) -> None:
            row: Dict[str, Any] = {"periodo": self.periodo}
            if concepto.sector is not None:
                row["sector"] = concepto.sector
            row.update(
                {
                    "codigo": concepto.codigo,
                    "codigoPadre": padre,
                    "nivel": nivel,
                    "descripcion": concepto.descripcion,
                    "monto": concepto.monto,
                }
            )
            rows.append(row)
            for hijo in concepto.hijos:
                add(hijo, concepto.codigo, nivel + 1)

        for concepto in self.conceptos:
            add(concepto, None, 1)
        return to_dataframe(rows)


@dataclass
class Sector:
    """
    A sector of the economy.

    :param codigo: The sector's code
    :param descripcion: The sector's name
    """

    codigo: int
    descripcion: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Sector":
        """Create a Sector instance from a dictionary."""
        return cls(
            codigo=require(data, "codigo", int),
            descripcion=require(data, "descripcion", str),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert the instance to a dictionary."""
        return {"codigo": self.codigo, "descripcion": self.descripcion}


@dataclass
class ConceptoInfo:
    """
    An entry of the catalog of concepts.

    :param tipo: The tree it belongs to, e.g. ``"Balance Cambiario"``
    :param id: The concept's code
    :param descripcion: The concept's name
    """

    tipo: str
    id: int
    descripcion: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert the instance to a dictionary."""
        return {"tipo": self.tipo, "id": self.id, "descripcion": self.descripcion}

"""
Data models for the BCRA Régimen de Transparencia API.
Defines one class per product whose conditions the entities have to report.

The API sends the fields flat and may report any of them as null, except the
entity, so everything else is optional here. Rates and ratios are percentages.
"""

from dataclasses import dataclass, field, fields
from datetime import date
from typing import Any, Dict, Optional, Type, TypeVar

from ..models import optional, require

P = TypeVar("P", bound="ProductoInformado")


def _campo(kind: type) -> Any:
    """A field the entity may leave unreported, read from the API as ``kind``."""
    return field(default=None, metadata={"kind": kind})


def _clave(name: str) -> str:
    """The API key of an attribute: ``codigo_entidad`` is ``codigoEntidad``."""
    head, *tail = name.split("_")
    return head + "".join(word.capitalize() for word in tail)


@dataclass
class ProductoInformado:
    """
    What every product of the regime reports.

    :param codigo_entidad: The entity's code
    :param descripcion_entidad: The entity's name
    :param fecha_informacion: When the entity last updated the data. Each one reports
        on its own schedule and some rows are years old: check it before comparing
    """

    codigo_entidad: int
    descripcion_entidad: str
    fecha_informacion: Optional[date] = _campo(date)

    @classmethod
    def from_dict(cls: Type[P], data: Dict[str, Any]) -> P:
        """Create an instance from a dictionary."""
        values: Dict[str, Any] = {
            "codigo_entidad": require(data, "codigoEntidad", int),
            "descripcion_entidad": require(data, "descripcionEntidad", str),
        }
        for f in fields(cls):
            if "kind" in f.metadata:
                values[f.name] = optional(data, _clave(f.name), f.metadata["kind"])
        return cls(**values)

    def to_dict(self) -> Dict[str, Any]:
        """Convert the instance to a dictionary."""
        result: Dict[str, Any] = {}
        for f in fields(self):
            value = getattr(self, f.name)
            result[_clave(f.name)] = (
                value.isoformat() if isinstance(value, date) else value
            )
        return result


@dataclass
class CajaAhorro(ProductoInformado):
    """
    A savings account.

    :param proceso_simplificado_debida_diligencia: Whether it can be opened with the
        simplified due diligence process: ``"SI"`` or ``"NO"``
    """

    proceso_simplificado_debida_diligencia: Optional[str] = _campo(str)


@dataclass
class _Oferta(ProductoInformado):
    """
    A product with a name and a territory.

    :param nombre_completo: The product's name
    :param nombre_corto: The product's short name
    :param territorio_validez: Where the offer is valid
    :param mas_informacion: Free text added by the entity
    """

    nombre_completo: Optional[str] = _campo(str)
    nombre_corto: Optional[str] = _campo(str)
    territorio_validez: Optional[str] = _campo(str)
    mas_informacion: Optional[str] = _campo(str)


@dataclass
class PaqueteProductos(_Oferta):
    """
    A package of products.

    :param comision_maxima_mantenimiento: Highest maintenance fee
    :param ingreso_minimo_mensual: Lowest monthly income required
    :param antiguedad_laboral_minima_meses: Months of employment required
    :param edad_maxima_solicitada: Highest age accepted
    :param beneficiarios: Who it is offered to
    :param segmento: The segment, e.g. ``"Básico"``
    :param productos_integrantes: The products it includes, separated by commas
    """

    comision_maxima_mantenimiento: Optional[float] = _campo(float)
    ingreso_minimo_mensual: Optional[float] = _campo(float)
    antiguedad_laboral_minima_meses: Optional[int] = _campo(int)
    edad_maxima_solicitada: Optional[int] = _campo(int)
    beneficiarios: Optional[str] = _campo(str)
    segmento: Optional[str] = _campo(str)
    productos_integrantes: Optional[str] = _campo(str)


@dataclass
class PlazoFijo(_Oferta):
    """
    A time deposit.

    :param denominacion: The currency or unit
    :param monto_minimo_invertir: Lowest amount
    :param plazo_minimo_invertir_dias: Shortest term, in days
    :param canal_constitucion: Where it is made, e.g. ``"Home banking"``
    :param tasa_efectiva_anual_minima: Lowest effective annual rate, as a percentage
    """

    denominacion: Optional[str] = _campo(str)
    monto_minimo_invertir: Optional[float] = _campo(float)
    plazo_minimo_invertir_dias: Optional[int] = _campo(int)
    canal_constitucion: Optional[str] = _campo(str)
    tasa_efectiva_anual_minima: Optional[float] = _campo(float)


@dataclass
class _Prestamo(_Oferta):
    """
    What the three kinds of loan have in common.

    :param denominacion: The currency or unit: pesos, dollars or UVA
    :param monto_maximo_otorgable: Highest amount
    :param plazo_maximo_otorgable: Longest term, in months
    :param ingreso_minimo_mensual: Lowest monthly income required
    :param antiguedad_laboral_minima_meses: Months of employment required
    :param edad_maxima_solicitada: Highest age accepted
    :param relacion_cuota_ingreso: Highest instalment, as a percentage of the income
    :param beneficiario: Who it is offered to
    :param cargo_maximo_cancelacion_anticipada: Highest early repayment charge
    :param tasa_efectiva_anual_maxima: Highest effective annual rate, as a percentage
    :param tipo_tasa: ``"Fija"``, ``"Variable"`` or ``"Mixta"``
    :param costo_financiero_efectivo_total_maximo: Highest total financial cost
        (CFTEA), as a percentage
    :param cuota_inicial: First instalment at the longest term, per 10,000 borrowed
        (per 100,000 in a mortgage)
    """

    denominacion: Optional[str] = _campo(str)
    monto_maximo_otorgable: Optional[float] = _campo(float)
    plazo_maximo_otorgable: Optional[int] = _campo(int)
    ingreso_minimo_mensual: Optional[float] = _campo(float)
    antiguedad_laboral_minima_meses: Optional[int] = _campo(int)
    edad_maxima_solicitada: Optional[int] = _campo(int)
    relacion_cuota_ingreso: Optional[float] = _campo(float)
    beneficiario: Optional[str] = _campo(str)
    cargo_maximo_cancelacion_anticipada: Optional[float] = _campo(float)
    tasa_efectiva_anual_maxima: Optional[float] = _campo(float)
    tipo_tasa: Optional[str] = _campo(str)
    costo_financiero_efectivo_total_maximo: Optional[float] = _campo(float)
    cuota_inicial: Optional[float] = _campo(float)


@dataclass
class PrestamoPersonal(_Prestamo):
    """
    A personal loan.

    :param monto_minimo_otorgable: Lowest amount
    """

    monto_minimo_otorgable: Optional[float] = _campo(float)


@dataclass
class PrestamoHipotecario(_Prestamo):
    """
    A mortgage.

    :param relacion_monto_tasacion: Highest amount, as a percentage of the appraisal
    :param destino_fondos: What the money is for
    """

    relacion_monto_tasacion: Optional[float] = _campo(float)
    destino_fondos: Optional[str] = _campo(str)


@dataclass
class PrestamoPrendario(_Prestamo):
    """
    A loan secured by a pledge, such as a car loan.

    :param monto_minimo_otorgable: Lowest amount
    :param relacion_monto_tasacion: Highest amount, as a percentage of the appraisal
    :param destino_fondos: What the money is for
    """

    monto_minimo_otorgable: Optional[float] = _campo(float)
    relacion_monto_tasacion: Optional[float] = _campo(float)
    destino_fondos: Optional[str] = _campo(str)


@dataclass
class TarjetaCredito(_Oferta):
    """
    A credit card.

    :param comision_maxima_administracion_mantenimiento: Highest maintenance fee
    :param comision_maxima_renovacion: Highest renewal fee
    :param tasa_efectiva_anual_maxima_financiacion: Highest effective annual rate for
        financing the balance, as a percentage
    :param tasa_efectiva_anual_maxima_adelanto_efectivo: Highest effective annual rate
        for cash advances, as a percentage
    :param ingreso_minimo_mensual: Lowest monthly income required
    :param antiguedad_laboral_minima_meses: Months of employment required
    :param edad_maxima_solicitada: Highest age accepted
    :param segmento: The segment, e.g. ``"Internacional"``
    """

    comision_maxima_administracion_mantenimiento: Optional[float] = _campo(float)
    comision_maxima_renovacion: Optional[float] = _campo(float)
    tasa_efectiva_anual_maxima_financiacion: Optional[float] = _campo(float)
    tasa_efectiva_anual_maxima_adelanto_efectivo: Optional[float] = _campo(float)
    ingreso_minimo_mensual: Optional[float] = _campo(float)
    antiguedad_laboral_minima_meses: Optional[int] = _campo(int)
    edad_maxima_solicitada: Optional[int] = _campo(int)
    segmento: Optional[str] = _campo(str)

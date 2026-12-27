"""
Régimen de Transparencia Module.

This module provides data models for the BCRA Régimen de Transparencia API.
"""

from .transparencia import (
    CajaAhorro,
    PaqueteProductos,
    PlazoFijo,
    PrestamoHipotecario,
    PrestamoPersonal,
    PrestamoPrendario,
    TarjetaCredito,
)

__all__ = [
    "CajaAhorro",
    "PaqueteProductos",
    "PlazoFijo",
    "PrestamoHipotecario",
    "PrestamoPersonal",
    "PrestamoPrendario",
    "TarjetaCredito",
]

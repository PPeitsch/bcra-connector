"""
Sector Externo Module.

This module provides data models for the BCRA Estadísticas del Sector Externo API.
"""

from .sector_externo import (
    ConceptoCambiario,
    ConceptoInfo,
    EvolucionCambiaria,
    PeriodLike,
    Sector,
    as_periodo,
)

__all__ = [
    "ConceptoCambiario",
    "ConceptoInfo",
    "EvolucionCambiaria",
    "PeriodLike",
    "Sector",
    "as_periodo",
]

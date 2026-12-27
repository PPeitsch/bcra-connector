"""Integration tests for the Régimen de Transparencia API (live BCRA API)."""

import dataclasses

import pytest

from bcra_connector import BCRAConnector, BCRANotFoundError

NACION = 11


@pytest.mark.integration
@pytest.mark.parametrize(
    "method",
    [
        "savings_accounts",
        "packages",
        "time_deposits",
        "personal_loans",
        "mortgages",
        "pledge_loans",
        "credit_cards",
    ],
)
def test_every_field_shows_up_in_the_api(method: str) -> None:
    """A field that is null in every row is misspelled, or no longer sent."""
    rows = getattr(BCRAConnector().transparencia, method)()
    assert len(rows) > 0
    # Time deposits report the currency as null in every row.
    known = {"denominacion"} if method == "time_deposits" else set()
    empty = {
        f.name
        for f in dataclasses.fields(rows[0])
        if all(getattr(row, f.name) is None for row in rows)
    }
    assert empty <= known


@pytest.mark.integration
def test_filter_by_entity() -> None:
    rows = BCRAConnector().transparencia.time_deposits(NACION)
    assert {row.codigo_entidad for row in rows} == {NACION}


@pytest.mark.integration
def test_unknown_entity() -> None:
    with pytest.raises(BCRANotFoundError):
        BCRAConnector().transparencia.time_deposits(99999)

"""Integration tests for the Sector Externo API (live BCRA API)."""

import pytest

from bcra_connector import BCRAConnector, BCRAServerError

PUBLISHED = "202609"
FUTURE = "209901"


@pytest.fixture
def connector() -> BCRAConnector:
    return BCRAConnector()


@pytest.mark.integration
def test_balance_is_inflows_minus_outflows(connector: BCRAConnector) -> None:
    balance = connector.sector_externo.balance(PUBLISHED)
    goods, inflows, outflows = (balance.find(c) for c in (1014, 1015, 1016))
    assert goods and inflows and outflows
    assert goods.monto == pytest.approx(inflows.monto - outflows.monto, abs=0.01)


@pytest.mark.integration
def test_a_parent_of_the_market_adds_up_its_children(connector: BCRAConnector) -> None:
    market = connector.sector_externo.market(PUBLISHED)
    assert market.has_data
    for concepto in market.walk():
        if concepto.hijos:
            total = sum(h.monto for h in concepto.hijos)
            assert concepto.monto == pytest.approx(total, abs=0.01)


@pytest.mark.integration
def test_sector_0_is_the_total(connector: BCRAConnector) -> None:
    sectors = connector.sector_externo.sectors(PUBLISHED, codigo_concepto=1000)
    total = sectors.find(1000, sector=0)
    assert total is not None
    rest = sum(c.monto for c in sectors.conceptos if c.sector != 0)
    assert rest == pytest.approx(total.monto, abs=1)


@pytest.mark.integration
def test_an_unpublished_month_has_no_data(connector: BCRAConnector) -> None:
    assert not connector.sector_externo.market(FUTURE).has_data
    assert not connector.sector_externo.balance(FUTURE).has_data
    assert not connector.sector_externo.sectors(FUTURE).has_data


@pytest.mark.integration
def test_catalogs(connector: BCRAConnector) -> None:
    assert len({c.tipo for c in connector.sector_externo.concepts()}) == 3
    try:
        sectors = connector.sector_externo.sector_list()
    except BCRAServerError as e:
        pytest.skip(f"the BCRA fails on its own catalog of sectors: {e}")
    assert len(sectors) > 0

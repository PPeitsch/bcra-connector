"""
Example demonstrating the Sector Externo (mercado de cambios) API module.
Prints the exchange balance of the last published month.
"""

from datetime import date, timedelta

from bcra_connector import BCRAApiError, BCRAConnector


def last_published(connector):
    """The balance of the last month with data, looking back up to six months."""
    month = date.today().replace(day=1)
    for _ in range(6):
        month = (month - timedelta(days=1)).replace(day=1)
        balance = connector.sector_externo.balance(month)
        if balance.has_data:  # an unpublished month comes with zeros
            return balance
    return None


def main():
    """Print the first three levels of the exchange balance."""
    connector = BCRAConnector()

    try:
        balance = last_published(connector)
    except BCRAApiError as e:
        print(f"API error: {e}")
        return
    if balance is None:
        print("No data in the last six months.")
        return

    print(f"Exchange balance of {balance.periodo}, in millions of dollars")
    for top in balance.conceptos:
        print(f"{top.monto:12,.1f}  {top.descripcion}")
        for concept in top.hijos:
            print(f"{concept.monto:12,.1f}    {concept.descripcion}")


if __name__ == "__main__":
    main()

"""
Example demonstrating the Régimen de Transparencia API module.
Compares the time deposit rates that each entity reports.
"""

from datetime import date, timedelta

from bcra_connector import BCRAApiError, BCRAConnector


def main():
    """Print the ten highest time deposit rates reported in the last 90 days."""
    connector = BCRAConnector()

    try:
        deposits = connector.transparencia.time_deposits()
    except BCRAApiError as e:
        print(f"API error: {e}")
        return

    # The entities load the data themselves, and some rows are years old.
    since = date.today() - timedelta(days=90)
    recent = [
        d
        for d in deposits
        if d.tasa_efectiva_anual_minima is not None
        and d.fecha_informacion is not None
        and d.fecha_informacion >= since
    ]
    recent.sort(key=lambda d: d.tasa_efectiva_anual_minima, reverse=True)

    print(f"{len(deposits)} time deposits, {len(recent)} updated since {since}")
    for d in recent[:10]:
        print(
            f"{d.tasa_efectiva_anual_minima:6.2f}%  {d.descripcion_entidad}: "
            f"{d.nombre_completo} (from {d.plazo_minimo_invertir_dias} days)"
        )


if __name__ == "__main__":
    main()

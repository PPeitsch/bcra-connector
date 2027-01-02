# bcra-connector

[![PyPI version](https://img.shields.io/pypi/v/bcra-connector.svg)](https://pypi.org/project/bcra-connector/)
[![Python versions](https://img.shields.io/pypi/pyversions/bcra-connector.svg)](https://pypi.org/project/bcra-connector/)
[![Tests](https://github.com/PPeitsch/bcra-connector/actions/workflows/test-and-publish.yaml/badge.svg)](https://github.com/PPeitsch/bcra-connector/actions/workflows/test-and-publish.yaml)
[![Documentation](https://readthedocs.org/projects/bcra-connector/badge/?version=latest)](https://bcra-connector.readthedocs.io/)

**English** | [Español](https://github.com/PPeitsch/bcra-connector/blob/main/README.es.md)

Python client for the public APIs of Argentina's Central Bank (BCRA): exchange rates, monetary
series, the debtor registry, reported checks and what each bank offers. No token or sign-up needed.

```bash
pip install bcra-connector
```

```python
from bcra_connector import BCRAConnector

bcra = BCRAConnector()

# Official exchange rate, pesos per dollar
print(bcra.cambiarias.pair("USD", "ARS", days=7)[-1])
# {'fecha': datetime.date(2026, 12, 24), 'tasa': 1630.0}

# International reserves, in millions of dollars
print(bcra.monetarias.history("Reservas internacionales", days=30)[0])
# DetalleMonetaria(fecha=datetime.date(2026, 12, 22), valor=52115.0)
```

## What you can query

| What | Client | For example | BCRA's name for the API |
|---|---|---|---|
| Monetary series | `bcra.monetarias` | reserves, inflation, interest rates, monetary base: over 4,000 series | Estadísticas Monetarias v4.0 |
| Exchange rates | `bcra.cambiarias` | official rates, by date, currency or pair | Estadísticas Cambiarias v1.0 |
| Debtor registry | `bcra.deudores` | debts, 24-month history and rejected checks of a tax ID (CUIT/CUIL) | Central de Deudores v1.0 |
| Reported checks | `bcra.cheques` | whether a check was reported as lost, stolen or altered | Cheques Denunciados v1.0 |
| Bank products | `bcra.transparencia` | what each bank offers: time deposit rates, loans, credit cards, packages | Régimen de Transparencia v1.0 |
| Foreign exchange market | `bcra.sector_externo` | the market by month since 2003, by concept and sector | Sector Externo v1.0 |

Methods are in English. The clients and the fields of the results keep the names the BCRA gives them, in
Spanish, so they match its documentation.

## Examples

**Debts of a person or company**, by tax ID (CUIT/CUIL), with each bank's classification (1 is normal, 5 is
irrecoverable):

```python
debtor = bcra.deudores.debts("30-12345678-1")  # dashes are optional

print(debtor.denominacion)  # name
for debt in debtor.periodos[0].entidades:
    # bank, classification, amount in thousands of pesos
    print(debt.entidad, debt.situacion, debt.monto)

# BCRANotFoundError if the CUIT has none
checks = bcra.deudores.rejected_checks("30-12345678-1")
```

**A whole series as a pandas DataFrame** (`pip install "bcra-connector[pandas]"`):

```python
df = bcra.monetarias.history("Reservas internacionales", days=30).to_dataframe()
#         fecha    valor
# 0  2026-12-22  52115.0
# 1  2026-12-21  52131.0
```

**Time deposit rates, by bank**

```python
for deposit in bcra.transparencia.time_deposits():
    # bank, effective annual rate (%), date the bank last updated it
    print(deposit.descripcion_entidad, deposit.tasa_efectiva_anual_minima, deposit.fecha_informacion)
```

**Has a check been reported?**

```python
bcra.cheques.is_reported("BANCO DE LA NACION ARGENTINA", 12345678)  # True or False
```

More in the [usage guide](https://bcra-connector.readthedocs.io/en/latest/usage.html) and in [`examples/`](https://github.com/PPeitsch/bcra-connector/tree/main/examples).

## Why not call the API directly

- **It holds up against the real API.** Retries with exponential backoff that honour `Retry-After`,
  a rate limiter, configurable timeouts, and typed exceptions (`BCRANotFoundError`,
  `BCRARateLimitError`, `BCRAServerError`).
- **Typed responses.** Dataclasses instead of nested dicts, dates as `datetime.date`, and full type
  hints.
- **Personal data stays out of your logs.** CUIT/CUIL numbers are masked (`30********2`) in the
  connector's logs and in the messages of its exceptions.
- **It explains each debt.** Normal since, days in arrears, refinancings and legal situation
  (reorganization, bankruptcy), when the API reports them.
- **Configurable.** Your own `requests.Session`, a CA bundle, timeouts and rate limit.

## Documentation

[Installation](https://bcra-connector.readthedocs.io/en/latest/installation.html) · [Usage](https://bcra-connector.readthedocs.io/en/latest/usage.html) · [Configuration](https://bcra-connector.readthedocs.io/en/latest/configuration.html) · [API reference](https://bcra-connector.readthedocs.io/en/latest/api_reference.html) · [Changelog](https://github.com/PPeitsch/bcra-connector/blob/main/CHANGELOG.md)

## Rate Limits

The BCRA doesn't publish rate limits, but it does enforce them: the debtor registry has
answered `429 Too Many Requests` at about 5 requests per second. The connector throttles
itself to **2 requests per second** by default, a conservative guess rather than an official
limit, and on a 429 or 503 waits what the server's `Retry-After` asks (up to 30 seconds).

`RateLimitConfig(calls, period)` is a sustained rate: once the first `calls` requests have
gone out back to back, the rest are spaced `period / calls` seconds apart. With the default,
a long loop sends one request every half second.

The limiter lives in each connector instance: several processes or workers don't coordinate
with each other, so if they share the API, splitting the budget is up to your application.
See [Configuration](https://bcra-connector.readthedocs.io/en/latest/configuration.html) to
change the limit (`rate_limit=`) or the cap (`max_retry_after=`).

## Citing and supporting the project

If you use bcra-connector in a paper, a report or a product, we'd appreciate a mention, for example:

> Data from the Central Bank of Argentina (BCRA), retrieved with
> [bcra-connector](https://github.com/PPeitsch/bcra-connector).

It is a request, not a condition: the license only asks you to keep its notice in copies of the code. For
academic work, GitHub's *Cite this repository* button gives the reference in APA and BibTeX.

This project is built and maintained in spare time. If it is useful to you,
[a star on GitHub](https://github.com/PPeitsch/bcra-connector) helps other people find it.

## Contributing

Contributions are welcome: see the [guidelines](https://github.com/PPeitsch/bcra-connector/blob/main/.github/CONTRIBUTING.md) and the
[code of conduct](https://github.com/PPeitsch/bcra-connector/blob/main/.github/CODE_OF_CONDUCT.md). To report a vulnerability, see the
[security policy](https://github.com/PPeitsch/bcra-connector/blob/main/.github/SECURITY.md).

## License

[MIT](https://github.com/PPeitsch/bcra-connector/blob/main/LICENSE). This project is not affiliated with or endorsed by the Central Bank of
Argentina.

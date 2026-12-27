# bcra-connector

[![PyPI version](https://img.shields.io/pypi/v/bcra-connector.svg)](https://pypi.org/project/bcra-connector/)
[![Python versions](https://img.shields.io/pypi/pyversions/bcra-connector.svg)](https://pypi.org/project/bcra-connector/)
[![Tests](https://github.com/PPeitsch/bcra-connector/actions/workflows/test-and-publish.yaml/badge.svg)](https://github.com/PPeitsch/bcra-connector/actions/workflows/test-and-publish.yaml)
[![Documentation](https://readthedocs.org/projects/bcra-connector/badge/?version=latest)](https://bcra-connector.readthedocs.io/)

**English** | [Español](https://github.com/PPeitsch/bcra-connector/blob/main/README.es.md)

Python client for the public APIs of Argentina's Central Bank (BCRA): exchange rates, monetary
series, the Central de Deudores (debtor registry) and reported cheques. No token or sign-up needed.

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

| BCRA API | Client | For example |
|---|---|---|
| Estadísticas Monetarias v4.0 | `bcra.monetarias` | reserves, inflation, interest rates, monetary base: over 4,000 series |
| Estadísticas Cambiarias v1.0 | `bcra.cambiarias` | official exchange rates, by date, currency or pair |
| Central de Deudores v1.0 | `bcra.deudores` | debts, 24-month history and rejected cheques of a CUIT/CUIL |
| Cheques Denunciados v1.0 | `bcra.cheques` | whether a cheque was reported as lost, stolen or altered |
| Régimen de Transparencia v1.0 | `bcra.transparencia` | what each bank offers: time deposit rates, loans, credit cards, packages |
| Sector Externo v1.0 | `bcra.sector_externo` | the foreign exchange market by month since 2003, by concept and sector |

## Examples

**Debts of a CUIT in the Central de Deudores**, by bank and with their classification (1 is normal, 5 is
irrecoverable):

```python
deudor = bcra.deudores.debts("30-12345678-1")  # dashes are optional

print(deudor.denominacion)
for deuda in deudor.periodos[0].entidades:
    print(deuda.entidad, deuda.situacion, deuda.monto)  # thousands of pesos

# BCRANotFoundError if the CUIT has none
cheques = bcra.deudores.rejected_checks("30-12345678-1")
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
for pf in bcra.transparencia.time_deposits():
    print(pf.descripcion_entidad, pf.nombre_completo, pf.tasa_efectiva_anual_minima, pf.fecha_informacion)
```

**Has a cheque been reported?**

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
  (concurso, quiebra), when the API reports them.
- **Configurable.** Your own `requests.Session`, a CA bundle, responses in English or Spanish.

## Documentation

[Installation](https://bcra-connector.readthedocs.io/en/latest/installation.html) · [Usage](https://bcra-connector.readthedocs.io/en/latest/usage.html) · [Configuration](https://bcra-connector.readthedocs.io/en/latest/configuration.html) · [API reference](https://bcra-connector.readthedocs.io/en/latest/api_reference.html) · [Changelog](https://github.com/PPeitsch/bcra-connector/blob/main/CHANGELOG.md)

## Rate Limits

The BCRA doesn't publish rate limits, but it does enforce them: the Central de Deudores has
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

## Contributing

Contributions are welcome: see the [guidelines](https://github.com/PPeitsch/bcra-connector/blob/main/.github/CONTRIBUTING.md) and the
[code of conduct](https://github.com/PPeitsch/bcra-connector/blob/main/.github/CODE_OF_CONDUCT.md). To report a vulnerability, see the
[security policy](https://github.com/PPeitsch/bcra-connector/blob/main/.github/SECURITY.md).

## License

[MIT](https://github.com/PPeitsch/bcra-connector/blob/main/LICENSE). This project is not affiliated with or endorsed by the Banco Central de la República
Argentina.

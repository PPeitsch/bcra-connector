# bcra-connector

[![PyPI version](https://img.shields.io/pypi/v/bcra-connector.svg)](https://pypi.org/project/bcra-connector/)
[![Python versions](https://img.shields.io/pypi/pyversions/bcra-connector.svg)](https://pypi.org/project/bcra-connector/)
[![Tests](https://github.com/PPeitsch/bcra-connector/actions/workflows/test-and-publish.yaml/badge.svg)](https://github.com/PPeitsch/bcra-connector/actions/workflows/test-and-publish.yaml)
[![Documentation](https://readthedocs.org/projects/bcra-connector/badge/?version=latest)](https://bcra-connector.readthedocs.io/es/latest/)

[English](https://github.com/PPeitsch/bcra-connector/blob/main/README.md) | **Español**

Cliente Python para las API públicas del Banco Central de la República Argentina (BCRA): tipo de
cambio, variables monetarias, Central de Deudores y cheques denunciados. No hace falta token ni registro.

```bash
pip install bcra-connector
```

```python
from bcra_connector import BCRAConnector

bcra = BCRAConnector()

# Tipo de cambio oficial, pesos por dólar
print(bcra.cambiarias.pair("USD", "ARS", days=7)[-1])
# {'fecha': datetime.date(2026, 12, 24), 'tasa': 1630.0}

# Reservas internacionales, en millones de dólares
print(bcra.monetarias.history("Reservas internacionales", days=30)[0])
# DetalleMonetaria(fecha=datetime.date(2026, 12, 22), valor=52115.0)
```

## Qué se puede consultar

| API del BCRA | Cliente | Por ejemplo |
|---|---|---|
| Estadísticas Monetarias v4.0 | `bcra.monetarias` | reservas, inflación, tasas de interés, base monetaria: más de 4.000 series |
| Estadísticas Cambiarias v1.0 | `bcra.cambiarias` | cotizaciones oficiales, por fecha, moneda o par |
| Central de Deudores v1.0 | `bcra.deudores` | deudas, historia de 24 meses y cheques rechazados de un CUIT/CUIL |
| Cheques Denunciados v1.0 | `bcra.cheques` | si un cheque fue denunciado como extraviado, sustraído o adulterado |
| Régimen de Transparencia v1.0 | `bcra.transparencia` | lo que ofrece cada banco: tasas de plazos fijos, préstamos, tarjetas, paquetes |
| Sector Externo v1.0 | `bcra.sector_externo` | el mercado de cambios por mes desde 2003, por concepto y sector |

## Ejemplos

**Deudas de un CUIT en la Central de Deudores**, por banco y con su situación (1 es normal, 5 es
irrecuperable):

```python
deudor = bcra.deudores.debts("30-12345678-1")  # los guiones son opcionales

print(deudor.denominacion)
for deuda in deudor.periodos[0].entidades:
    print(deuda.entidad, deuda.situacion, deuda.monto)  # en miles de pesos

# BCRANotFoundError si el CUIT no tiene
cheques = bcra.deudores.rejected_checks("30-12345678-1")
```

**Una serie como DataFrame de pandas** (`pip install "bcra-connector[pandas]"`):

```python
df = bcra.monetarias.history("Reservas internacionales", days=30).to_dataframe()
#         fecha    valor
# 0  2026-12-22  52115.0
# 1  2026-12-21  52131.0
```

**Tasas de plazos fijos, por banco**

```python
for pf in bcra.transparencia.time_deposits():
    print(pf.descripcion_entidad, pf.nombre_completo, pf.tasa_efectiva_anual_minima, pf.fecha_informacion)
```

**¿Un cheque está denunciado?**

```python
bcra.cheques.is_reported("BANCO DE LA NACION ARGENTINA", 12345678)  # True o False
```

Hay más en la [guía de uso](https://bcra-connector.readthedocs.io/es/latest/usage.html) y en [`examples/`](https://github.com/PPeitsch/bcra-connector/tree/main/examples).

## Por qué no llamar a la API directamente

- **Aguanta la API real.** Reintentos con espera exponencial que respetan `Retry-After`, límite de
  ritmo, timeouts configurables y excepciones con tipo (`BCRANotFoundError`, `BCRARateLimitError`,
  `BCRAServerError`).
- **Respuestas con tipos.** Dataclasses en vez de diccionarios anidados, fechas como `datetime.date` y
  type hints completos.
- **Los datos personales no llegan a tus logs.** Los CUIT/CUIL salen enmascarados (`30********2`) en los
  logs del conector y en los mensajes de sus excepciones.
- **Explica cada deuda.** Desde cuándo está en situación normal, días de atraso, refinanciaciones y
  situación jurídica (concurso, quiebra), cuando la API los informa.
- **Configurable.** Tu propia `requests.Session`, un CA bundle, timeouts y límite de consultas.

## Límite de consultas

El BCRA no publica un límite, pero lo aplica: la Central de Deudores respondió `429 Too Many Requests` a
unas 5 consultas por segundo. El conector se limita solo a **2 por segundo**, un valor prudente y no
oficial, y ante un 429 o un 503 espera lo que pide `Retry-After` (hasta 30 segundos). El límite es de
cada instancia: si varios procesos comparten la API, repartirlo le toca a tu aplicación. Se cambia con
`rate_limit=` ([configuración](https://bcra-connector.readthedocs.io/es/latest/configuration.html)).

## Cómo citarlo y apoyar el proyecto

Si usás bcra-connector en un trabajo, un informe o un producto, te agradecemos que lo menciones, por ejemplo:

> Datos del Banco Central de la República Argentina (BCRA), obtenidos con
> [bcra-connector](https://github.com/PPeitsch/bcra-connector).

Es un pedido, no una condición: la licencia sólo exige conservar su aviso en las copias del código. Para
trabajos académicos, el botón *Cite this repository* de GitHub da la referencia en APA y BibTeX.

Este proyecto se hace y se mantiene en tiempo libre. Si te sirve,
[una estrella en GitHub](https://github.com/PPeitsch/bcra-connector) ayuda a que otros lo encuentren.

## Contribuir

Las contribuciones son bienvenidas: ver la [guía](https://github.com/PPeitsch/bcra-connector/blob/main/.github/CONTRIBUTING.md) y el
[código de conducta](https://github.com/PPeitsch/bcra-connector/blob/main/.github/CODE_OF_CONDUCT.md). Para reportar una vulnerabilidad, la
[política de seguridad](https://github.com/PPeitsch/bcra-connector/blob/main/.github/SECURITY.md).

## Licencia

[MIT](https://github.com/PPeitsch/bcra-connector/blob/main/LICENSE). Este proyecto no está afiliado al Banco Central de la República Argentina ni avalado
por él.

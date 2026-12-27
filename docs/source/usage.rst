Usage
=====

This guide provides an overview of how to use the BCRA API Connector for various tasks.

Initializing the Connector
--------------------------

To start using the BCRA API Connector, first import the necessary classes and create an instance of the `BCRAConnector`:

.. code-block:: python

   import os
   import sys
   import logging
   from datetime import date, datetime, timedelta
   from bcra_connector import BCRAConnector

   # Initialize the connector (default language is Spanish)
   connector = BCRAConnector()

   # For English responses, use:
   # connector = BCRAConnector(language="en-US")

Dates
-----

Every parameter that takes a date accepts a :class:`datetime.date`, a
:class:`datetime.datetime` or an ISO 8601 string, and they are interchangeable:

.. code-block:: python

   from datetime import date

   connector.cambiarias.quotations(date(2024, 6, 12))
   connector.cambiarias.quotations("2024-06-12")     # same request

A ``datetime`` has its time dropped — the BCRA API works in whole days — and a string
is parsed, so a malformed one fails immediately with a ``ValueError`` naming the
parameter instead of becoming an opaque API error:

.. code-block:: python

   connector.cambiarias.quotations("12/06/2024")
   # ValueError: 'fecha' must be an ISO 8601 date (YYYY-MM-DD), got '12/06/2024'

Dates always come **back** as :class:`datetime.date`, everywhere in the library.

Fetching Principal Variables
----------------------------

To retrieve all principal variables published by BCRA:

.. code-block:: python

   variables = connector.monetarias.list()
   for var in variables[:5]:  # Print first 5 for brevity
       print(f"{var.descripcion}: {var.ult_valor_informado} ({var.ult_fecha_informada})")

This returns a :class:`~bcra_connector.Page` of `PrincipalesVariables` objects, each
containing information about a specific variable including metadata like `tipo_serie`,
`periodicidad`, and `moneda`. See `Paged results`_ below.

Retrieving Historical Data
--------------------------

To fetch historical data for a specific variable:

.. code-block:: python

   id_variable = 1  # e.g., Reservas Internacionales del BCRA
   end_date = datetime.now()
   start_date = end_date - timedelta(days=30)
   response = connector.monetarias.series(id_variable, desde=start_date, hasta=end_date)
   for result in response:
       for detalle in result.detalle[:5]:  # The API returns newest first
           print(f"{detalle.fecha}: {detalle.valor}")

   print(f"{response.received} of {response.count} available")

This returns a :class:`~bcra_connector.Page` of `DatosVariable` results, each with a
`detalle` list of `DetalleMonetaria` data points.

Getting the Latest Value
------------------------

To retrieve the most recent value for a variable:

.. code-block:: python

   latest = connector.monetarias.latest(id_variable)
   print(f"Latest value for Variable {id_variable}: {latest.valor} ({latest.fecha})")

Using the Cheques Module
------------------------

To fetch information about financial entities:

.. code-block:: python

   entities = connector.cheques.entities()
   for entity in entities[:5]:  # Print first 5 for brevity
       print(f"{entity.codigo_entidad}: {entity.denominacion}")

To check if a specific check is reported:

.. code-block:: python

   codigo_entidad = 11  # Example entity code
   numero_cheque = 20377516  # Example check number
   cheque = connector.cheques.reported(codigo_entidad, numero_cheque)
   print(f"Check {cheque.numero_cheque} is {'reported' if cheque.denunciado else 'not reported'}")

Using the Estadísticas Cambiarias Module
----------------------------------------

To fetch the list of all currencies:

.. code-block:: python

   currencies = connector.cambiarias.currencies()
   for currency in currencies[:5]:  # Print first 5 for brevity
       print(f"{currency.codigo}: {currency.denominacion}")

To get currency quotations for a specific date:

.. code-block:: python

   fecha = date(2024, 6, 12)  # a datetime or "2024-06-12" work too
   quotations = connector.cambiarias.quotations(fecha)
   for detail in quotations.detalle[:5]:  # Print first 5 for brevity
       print(f"{detail.codigo_moneda}: {detail.tipo_cotizacion}")

To fetch the evolution of a specific currency:

.. code-block:: python

   moneda = "USD"
   fecha_desde = date(2024, 6, 1)
   fecha_hasta = date(2024, 6, 30)
   evolution = connector.cambiarias.series(moneda, fecha_desde, fecha_hasta)
   for quotation in evolution[:5]:  # Print first 5 for brevity
       print(f"{quotation.fecha}: {quotation.detalle[0].tipo_cotizacion}")

Each quotation has two rates: ``tipo_cotizacion`` (pesos per unit) and ``tipo_pase``
(US dollars per unit). The API reports ``tipo_cotizacion`` as ``0`` for ARS, gold (XAU)
and silver (XAG), and ``tipo_pase`` as ``0`` for USD itself and for ``REF`` (the
Com. 3500 reference rate).

To get the evolution of a currency pair:

.. code-block:: python

   for point in connector.cambiarias.pair("USD", "ARS", days=7):
       print(f"{point['fecha']}: {point['tasa']:.2f}")  # pesos per dollar

``tasa`` follows the ``BASE/QUOTE`` convention: the amount of the quote currency for one
unit of the base currency (``EUR/USD`` ~ 1.15 dollars per euro). The rate is computed
through the dollar, so any currency with ``tipo_pase`` works (including ARS and XAU), and
a pair against USD needs a single request. ``REF`` has no dollar rate and yields no points.

Using the Central de Deudores Module
------------------------------------

The Central de Deudores endpoints live in ``connector.deudores``. To query debtor
information, historical debts, and rejected checks by CUIT/CUIL:

.. code-block:: python

   # Replace with a real CUIT/CUIL. One without records in the registry raises
   # BCRANotFoundError (see Error Handling below).
   identificacion = "20123456789"

   # Get current debts
   deudor = connector.deudores.debts(identificacion)
   print(f"Debtor: {deudor.denominacion}")
   for periodo in deudor.periodos:
       for entidad in periodo.entidades:
           print(f"- {entidad.entidad}: Situación {entidad.situacion}, ${entidad.monto}k")

   # Get historical debts (last 24 months)
   historico = connector.deudores.historical(identificacion)
   print(f"Historical periods found: {len(historico.periodos)}")

   # Get rejected checks
   rejected = connector.deudores.rejected_checks(identificacion)
   for causal in rejected.causales:
       print(f"Causal: {causal.causal}")
       for entidad in causal.entidades:
           print(f"  - Entity {entidad.entidad}: {len(entidad.detalle)} checks")

Each entity in ``debts()`` also says why the debtor has that classification:

- ``fecha_sit1``: since when the debtor is in situation 1 (normal) with the entity, or
  ``None`` when the API doesn't report it.
- ``dias_atraso_pago``: days of payment arrears. The BCRA reports them only for
  consumer or housing debt in a non-normal situation; otherwise ``None``.
- ``refinanciaciones``, ``recategorizacion_oblig``, ``situacion_juridica`` (concordato,
  concurso preventivo, gestión judicial or quiebra) and ``irrec_disposicion_tecnica``:
  flags, ``False`` when not set.

.. code-block:: python

   for entidad in deudor.periodos[0].entidades:
       if entidad.situacion_juridica:
           print(f"{entidad.entidad}: legal situation (concurso, quiebra...)")
       elif entidad.refinanciaciones:
           print(f"{entidad.entidad}: situation {entidad.situacion}, refinanced")

``historical()`` doesn't return these fields: in its entities they keep their defaults.
To follow them over time, store them from ``debts()`` every month.

Using the Régimen de Transparencia Module
-----------------------------------------

``connector.transparencia`` returns the conditions each entity reports for its products:
``savings_accounts()``, ``packages()``, ``time_deposits()``, ``personal_loans()``,
``mortgages()``, ``pledge_loans()`` and ``credit_cards()``.

.. code-block:: python

   # Every entity
   for pf in connector.transparencia.time_deposits():
       print(pf.descripcion_entidad, pf.nombre_completo, pf.tasa_efectiva_anual_minima)

   # Only one, by its code (see connector.cheques.entities())
   loans = connector.transparencia.personal_loans(11)

   # As a DataFrame
   df = connector.transparencia.credit_cards().to_dataframe()

An entity that doesn't report the product raises ``BCRANotFoundError``. Any field other
than the entity may be ``None``, and each entity updates its data on its own: some rows are
years old, so check ``fecha_informacion`` before comparing.

Using the Sector Externo Module
-------------------------------

``connector.sector_externo`` returns the foreign exchange market of a month, since January
2003, as a tree of concepts. The month is a ``date``, ``"2026-09"`` or ``"202609"``.

.. code-block:: python

   balance = connector.sector_externo.balance("2026-09")
   if balance.has_data:
       for concepto in balance.conceptos:
           print(concepto.descripcion, concepto.monto)
       goods = balance.find(1014)            # one concept, by its code
       df = balance.to_dataframe()           # one row per concept

   market = connector.sector_externo.market("2026-09")
   sectors = connector.sector_externo.sectors("2026-09", codigo_sector=10)

``concepts()`` and ``sector_list()`` return the catalogs of codes. Before using the amounts:

- **Units:** millions of dollars in ``market()`` and ``balance()``, dollars in ``sectors()``.
- **Signs:** the outflows are negative in ``market()`` and ``sectors()``, and positive in
  ``balance()``.
- **Totals:** the amount of a parent already takes its children into account, and sector 0 is
  the total of the others. Don't add up a whole column.
- **Unpublished months:** the API doesn't fail, it answers with zeros or with nothing.
  ``has_data`` is ``False`` and the connector logs a warning.

DataFrame Conversion
--------------------

Most data models include a ``to_dataframe()`` method for easy integration with data
analysis workflows. This requires ``pandas`` to be installed
(``pip install "bcra-connector[pandas]"``).

A ``Page`` converts itself, one row per result; single objects convert themselves too:

.. code-block:: python

   # Convert the catalog of principal variables to a DataFrame
   df_vars = connector.monetarias.list().to_dataframe()

   # Convert Central de Deudores info to DataFrame
   deudor = connector.deudores.debts(identificacion)
   df_deudas = deudor.to_dataframe()

   # Convert Rejected Checks to DataFrame
   rejected = connector.deudores.rejected_checks(identificacion)
   df_checks = rejected.to_dataframe()

For any other list of models — a slice of a page, a filtered selection, models you
collected yourself — the package-level ``to_dataframe()`` does the same:

.. code-block:: python

   from bcra_connector import to_dataframe

   catalog = connector.monetarias.list()
   df = to_dataframe(v for v in catalog if v.moneda == "USD")

Date columns come out as ``datetime64[ns]``, whichever call built the frame, so the
usual time-series work needs no conversion first:

.. code-block:: python

   # monetarias.series() answers with a page of one series, whose detalle holds the
   # data points: convert the series itself to get one row per point.
   df = connector.monetarias.series(1, desde="2024-01-01")[0].to_dataframe()

   monthly = df.set_index("fecha")["valor"].resample("ME").mean()
   df["mes"] = df["fecha"].dt.month

Statistics over a series
------------------------

The library computes no statistics: that is not a connector's job, and doing it in
pandas makes explicit what is being computed. ``generate_variable_report()`` and
``get_variable_correlation()`` existed until 1.0; these are the equivalents.

A summary of a series is one call:

.. code-block:: python

   df = connector.monetarias.series(1, desde="2024-01-01")[0].to_dataframe()

   df["valor"].describe()          # count, mean, std, min, quartiles, max
   df["valor"].iloc[-1]            # latest value
   df["valor"].pct_change().iloc[-1] * 100

Note that ``describe()`` reports the *sample* standard deviation, while the old report
used the population one (``std_dev``); ``df["valor"].std(ddof=0)`` is that number.

For a correlation, align the two series on their dates first — which is the step that
decides what the number means:

.. code-block:: python

   from bcra_connector import to_dataframe

   a = connector.monetarias.series(1, desde="2024-01-01")[0].to_dataframe()
   b = connector.monetarias.series(4, desde="2024-01-01")[0].to_dataframe()
   paired = a.set_index("fecha")["valor"].to_frame("a").join(
       b.set_index("fecha")["valor"].to_frame("b"), how="inner"
   )

   paired.corr()                       # levels: both carry a trend
   paired.pct_change().dropna().corr()  # returns, usually what you want

Paged results
-------------

Every endpoint that returns more than one row answers with a
:class:`~bcra_connector.Page`. It behaves like the list it replaced — iterate it, take
its length, index it, slice it, compare it to a list — and it also carries what the API
reported about the result set:

.. code-block:: python

   page = connector.cambiarias.series("USD", limit=50)

   for quotation in page:          # iterate, as with a list
       ...
   first = page[0]                 # index
   recent = page[:10]              # slice (a plain list)

   page.count                      # total results the endpoint reported
   page.offset                     # where this page starts
   page.limit                      # page size that was asked for
   page.has_more                   # whether there is anything past this page

``count`` is the total the endpoint reported, which is not always the length of the
page: the helpers that walk the whole range (``monetarias.list()``,
``monetarias.history()``, ``cambiarias.evolution()``) already return every row, so for
them ``has_more`` is ``False``. When an endpoint reports nothing usable, ``count`` is
``None`` and ``has_more`` is ``False``.

In ``monetarias.series()`` a row is not one result: ``count`` and ``offset`` are data
points, while the page holds groups of them, so ``len(page)`` is usually 1. There
``page.received`` is the number of data points the page brought (elsewhere it is
``None``), and it is what to advance by:

.. code-block:: python

   offset = 0
   while True:
       page = connector.monetarias.series(1, desde="1996-01-01", limit=3000, offset=offset)
       for group in page:
           for point in group.detalle:
               ...
       if not page.has_more:
           break
       offset += page.received

Error Handling
--------------

Every API failure raises ``BCRAApiError`` or one of its subclasses, so catching
``BCRAApiError`` handles all of them. The subclasses and the ``status_code`` attribute
(``None`` when there was no HTTP response, e.g. a timeout) let you react to specific
outcomes without parsing messages:

- ``BCRANotFoundError``: HTTP 404 (unknown variable, CUIT without data, unknown entity).
- ``BCRARateLimitError``: HTTP 429 that persisted after the retries.
- ``BCRAServerError``: HTTP 5xx that persisted after the retries.

Invalid arguments raise ``ValueError`` instead: a negative ``days``, a CUIT that isn't
11 digits, or an entity name in ``cheques.is_reported()`` that matches no entity or
several.

.. code-block:: python

   from bcra_connector import (
       BCRAApiError,
       BCRAConnector,
       BCRANotFoundError,
       BCRAServerError,
   )

   connector = BCRAConnector()
   try:
       deudor = connector.deudores.debts("20123456789")
   except BCRANotFoundError:
       deudor = None  # No data for this CUIT
   except BCRAServerError as e:
       print(f"BCRA unavailable (HTTP {e.status_code}), try again later")
   except BCRAApiError as e:
       print(f"Request failed: {e}")

Error messages mask CUIT/CUIL numbers (``30********2``), so they are safe to log or send
to an error tracker. For the same reason the underlying ``requests`` exception is not
chained to them: its message has the full URL. ``status_code`` and the exception class
tell you what happened.

Advanced Usage
--------------

For more advanced usage examples, including error handling, different configurations, and data visualization, please refer to the :doc:`examples` section.

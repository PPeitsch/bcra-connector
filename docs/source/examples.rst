Examples
========

This section provides detailed examples of how to use the BCRA API Connector for various tasks.

Fetching Principal Variables
----------------------------

The following example demonstrates how to fetch and visualize the principal variables from the BCRA API.

.. literalinclude:: ../../examples/01_get_principales_variables.py
   :language: python
   :lines: 6-

Running it saves a bar plot of the top 10 principal variables to
``docs/build/_static/images/``.

Retrieving Historical Data
--------------------------

This example shows how to retrieve historical data for a specific variable and plot it.

.. literalinclude:: ../../examples/02_get_datos_variable.py
   :language: python
   :lines: 6-

Running it saves a line plot of the variable's values over time.

Getting Latest Values
---------------------

Here's how to fetch and compare the latest values for multiple variables.

.. literalinclude:: ../../examples/03_get_latest_value.py
   :language: python
   :lines: 6-

Running it saves a bar plot comparing the latest values.

Error Handling
--------------

The following example demonstrates how the connector handles various error scenarios.

.. literalinclude:: ../../examples/04_error_handling.py
   :language: python
   :lines: 6-

Connector Configuration
-----------------------

This example showcases different configuration options for the BCRA API Connector.

.. literalinclude:: ../../examples/05_connector_configuration.py
   :language: python
   :lines: 6-

Reported Checks
---------------

This example demonstrates how to interact with the checks API (Cheques Denunciados), including fetching financial entities and checking for reported checks.

.. literalinclude:: ../../examples/06_cheques_api.py
   :language: python
   :lines: 6-

Exchange Rates
--------------

This example shows how to use the exchange rates API (Estadísticas Cambiarias) to fetch currencies, quotations, and evolution data.

.. literalinclude:: ../../examples/07_exchange_statistics.py
   :language: python
   :lines: 6-

Debtor Registry
---------------

This example queries the debtor registry (Central de Deudores): the debts, the 24-month history and the rejected checks of a tax ID (CUIT/CUIL).

.. literalinclude:: ../../examples/08_central_deudores.py
   :language: python
   :lines: 14-

Bank Products
-------------

This example compares the time deposit rates that each entity reports (Régimen de Transparencia).

.. literalinclude:: ../../examples/09_regimen_transparencia.py
   :language: python
   :lines: 6-

Foreign Exchange Market
-----------------------

This example prints the exchange balance of the last published month (Sector Externo).

.. literalinclude:: ../../examples/10_sector_externo.py
   :language: python
   :lines: 6-

These examples provide a comprehensive overview of the BCRA API Connector's capabilities and usage patterns.

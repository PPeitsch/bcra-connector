.. meta::
   :description: Python client for the public APIs of Argentina's Central Bank (BCRA): exchange rates, monetary series, debtor registry by tax ID (CUIT), reported checks and bank products.
   :keywords: BCRA, BCRA API, Python, Central Bank of Argentina, exchange rate, debtor registry, Central de Deudores, CUIT, rejected checks

bcra-connector: Python client for the BCRA APIs
===============================================

The BCRA API Connector is a Python library that provides a convenient interface to interact with the public APIs of the Central Bank of Argentina (BCRA, for its name in Spanish):

* Monetary series and principal variables (*Estadísticas Monetarias* v4.0)
* Exchange rates (*Estadísticas Cambiarias* v1.0)
* Debtor registry (*Central de Deudores* v1.0)
* Reported checks (*Cheques Denunciados* v1.0)
* Bank products (*Régimen de Transparencia* v1.0)
* Foreign exchange market (*Estadísticas del Sector Externo* v1.0)

Methods are in English. The clients and the fields of the results keep the names the BCRA
gives them, in Spanish, so they match its documentation.

This documentation is also available `in Spanish <https://bcra-connector.readthedocs.io/es/latest/>`_.

Features
--------

* Fetch the catalog of monetary series and their full history (paginated automatically)
* Get the latest value for a variable, or look it up by name
* Check whether a check is reported, by entity name
* Retrieve exchange rates, currency evolution and currency pairs
* Query debts and rejected checks by CUIT/CUIL
* Compare what each bank offers: time deposits, loans, credit cards and packages
* Follow the foreign exchange market by month, concept and sector
* Typed dataclasses for every response, with optional pandas conversion
* Typed exceptions (``BCRANotFoundError``, ``BCRARateLimitError``, ``BCRAServerError``)
* Retries with exponential backoff, rate limiting and configurable timeouts
* Library-friendly logging: silent unless your application configures it

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   installation
   usage
   examples
   configuration
   api_reference
   changelog
   contributing

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`

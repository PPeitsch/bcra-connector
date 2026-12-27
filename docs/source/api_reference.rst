API Reference
=============

This section provides a detailed reference for the BCRA API Connector's classes and
methods, automatically generated from the source code.

BCRAConnector
-------------

The facade: configuration, lifecycle and the domain clients below. Every call
goes through one of the clients.

.. automodule:: src.bcra_connector.bcra_connector
   :members:
   :undoc-members:
   :show-inheritance:

Domain Clients
--------------

One per BCRA API, reached as ``connector.monetarias``, ``connector.cheques``,
``connector.cambiarias``, ``connector.deudores``, ``connector.transparencia`` and
``connector.sector_externo``.

.. automodule:: src.bcra_connector.clients.monetarias
   :members:
   :show-inheritance:

.. automodule:: src.bcra_connector.clients.cheques
   :members:
   :show-inheritance:

.. automodule:: src.bcra_connector.clients.cambiarias
   :members:
   :show-inheritance:

.. automodule:: src.bcra_connector.clients.deudores
   :members:
   :show-inheritance:

.. automodule:: src.bcra_connector.clients.transparencia
   :members:
   :show-inheritance:

.. automodule:: src.bcra_connector.clients.sector_externo
   :members:
   :show-inheritance:

Shared Models
-------------

.. automodule:: src.bcra_connector.models
   :members:
   :undoc-members:
   :show-inheritance:

Exceptions
----------

.. automodule:: src.bcra_connector.exceptions
   :members:
   :show-inheritance:

Monetary Series (Estadísticas Monetarias)
-----------------------------------------

.. automodule:: src.bcra_connector.principales_variables.principales_variables
   :members:
   :undoc-members:
   :show-inheritance:

Reported Checks (Cheques Denunciados)
-------------------------------------

.. automodule:: src.bcra_connector.cheques.cheques
   :members:
   :undoc-members:
   :show-inheritance:

Exchange Rates (Estadísticas Cambiarias)
----------------------------------------

.. automodule:: src.bcra_connector.estadisticas_cambiarias.estadisticas_cambiarias
   :members:
   :undoc-members:
   :show-inheritance:

Debtor Registry (Central de Deudores)
-------------------------------------

.. automodule:: src.bcra_connector.central_deudores.central_deudores
   :members:
   :undoc-members:
   :show-inheritance:

Bank Products (Régimen de Transparencia)
----------------------------------------

.. automodule:: src.bcra_connector.transparencia.transparencia
   :members:
   :undoc-members:
   :show-inheritance:

Foreign Exchange Market (Sector Externo)
----------------------------------------

.. automodule:: src.bcra_connector.sector_externo.sector_externo
   :members:
   :undoc-members:
   :show-inheritance:

Rate Limiter
------------

.. automodule:: src.bcra_connector.rate_limiter
   :members:
   :undoc-members:
   :show-inheritance:

Timeout Config
--------------

.. automodule:: src.bcra_connector.timeout_config
   :members:
   :undoc-members:
   :show-inheritance:

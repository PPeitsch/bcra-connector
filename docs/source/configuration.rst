Configuration
=============

The BCRA API Connector offers several configuration options to customize its behavior. This guide explains each option and how to use it.

Initialization Options
----------------------

When creating a new instance of the `BCRAConnector`, you can pass the following parameters:

.. code-block:: python

   from bcra_connector import BCRAConnector

   connector = BCRAConnector(
       language="es",
       verify_ssl=True,
       debug=False
   )

Language
~~~~~~~~

The `language` parameter sets the language asked of the API. Available options are:

- `"es"` (default): Spanish
- `"en"`: English

The BCRA may answer in Spanish anyway. A region is dropped (`"es-AR"` is sent as `"es"`), because Estadísticas Monetarias has answered with an error 500 to it.

Example:

.. code-block:: python

   from bcra_connector import BCRAConnector

   connector = BCRAConnector(language="en")

SSL Verification
~~~~~~~~~~~~~~~~

The `verify_ssl` parameter determines whether SSL certificates should be verified during API requests. By default, it's set to `True`.

To disable SSL verification (not recommended for production):

.. code-block:: python

   from bcra_connector import BCRAConnector

   connector = BCRAConnector(verify_ssl=False)

Behind a proxy that inspects TLS, pass the path to its CA bundle instead of disabling
verification. A path that doesn't exist raises ``ValueError`` right away:

.. code-block:: python

   connector = BCRAConnector(verify_ssl="/etc/ssl/certs/corporate-ca.pem")

Custom Session
~~~~~~~~~~~~~~

Pass your own ``requests.Session`` to control adapters, proxies or connection pooling.
The connector sets its headers on it and uses it for every request; since the session is
yours, ``close()`` leaves it open:

.. code-block:: python

   import requests
   from requests.adapters import HTTPAdapter

   session = requests.Session()
   session.mount("https://", HTTPAdapter(pool_maxsize=50))
   session.proxies = {"https": "http://proxy.corp:8080"}

   connector = BCRAConnector(session=session)

Closing the Connection
~~~~~~~~~~~~~~~~~~~~~~

Each connector keeps a ``requests`` session with pooled connections. Call ``close()``
when you're done, or use it as a context manager:

.. code-block:: python

   from bcra_connector import BCRAConnector

   with BCRAConnector() as connector:
       latest = connector.monetarias.latest(1)

Requests are sent with ``User-Agent: bcra-connector/<version>``.

Debug Mode
~~~~~~~~~~

The connector logs through the standard ``logging`` module under the ``bcra_connector``
logger, and doesn't configure any output: nothing is printed unless your application
configures logging. To see its records, configure logging as usual:

.. code-block:: python

   import logging

   logging.basicConfig(level=logging.INFO)
   logging.getLogger("bcra_connector").setLevel(logging.DEBUG)  # only this library

``debug=True`` is a shortcut for troubleshooting: it sets the ``bcra_connector`` logger
to ``DEBUG`` and, only if no handler would receive the records, adds one that writes to
stderr.

.. code-block:: python

   from bcra_connector import BCRAConnector

   connector = BCRAConnector(debug=True)

CUIT/CUIL numbers are masked in log messages and in the messages of the exceptions the
connector raises.

Retry Behavior
--------------

The connector retries transient failures (HTTP 429 and 5xx, timeouts and connection
errors) with exponential backoff: the delay is ``retry_delay * 2 ** attempt``.

- ``retries``: attempts per request before giving up (default: 3)
- ``retry_delay``: base delay between retries, in seconds (default: 1)

.. code-block:: python

   from bcra_connector import BCRAConnector

   connector = BCRAConnector(retries=5, retry_delay=2)

When a 429 or 503 response carries a ``Retry-After`` header (in seconds or as an HTTP
date), the connector waits what the server asks instead of the exponential delay, up to
``max_retry_after`` seconds (default: 30). A longer value is cut down to that cap, so a
malformed header can't hang your application.

On a 429 the connector also logs the response headers at ``WARNING``: the BCRA doesn't
document its limits, and those headers are the only hint of what it expects.

Rate Limiting
-------------

The connector throttles its own requests on the client side. The BCRA doesn't publish
rate limits, so ``DEFAULT_RATE_LIMIT`` (2 calls per second) is a conservative guess,
not an official limit: the debtor registry has answered 429 at about 5 requests per
second. Pass ``rate_limit`` to change it:

.. code-block:: python

   from bcra_connector import BCRAConnector, RateLimitConfig

   connector = BCRAConnector(rate_limit=RateLimitConfig(calls=1, period=1.0))

``calls`` per ``period`` is the sustained rate: a loop that keeps requesting gets one
request every ``period / calls`` seconds. After an idle spell, up to ``calls`` requests
go out back to back before the spacing starts (it is a token bucket), so no window of
``period`` seconds carries more than about twice ``calls``.

The limiter belongs to the connector instance and lives in the process. Several
processes or workers, each with its own connector, don't coordinate with each other: if
they share the BCRA's budget, splitting it between them is up to your application.

Catalog Cache
-------------

Name-based helpers (``monetarias.find``, ``monetarias.history``) and
``cheques.is_reported`` look names up in reference catalogs: the variables catalog and
the list of financial entities. Each connector instance reuses those catalogs for
``cache_ttl`` seconds (default: 300) instead of downloading them on every lookup.

- ``connector.clear_cache()`` drops the cached catalogs so the next lookup refetches them.
- ``cache_ttl=0`` disables the cache.
- ``monetarias.list()`` and ``cheques.entities()`` are never cached: call them
  when you need fresh data (the catalog includes each series' latest value).

.. code-block:: python

   connector = BCRAConnector(cache_ttl=0)

Transport
---------

The remaining transport knobs, all constructor arguments with sensible defaults:

- ``base_url``: root of the BCRA API (default: ``"https://api.bcra.gob.ar"``). Point it
  at a mock server or a proxy when testing.
- ``page_size``: page size asked of Monetarias v4.0 (default: 3000, the largest it
  accepts; without an explicit limit the API returns 1000).
- ``fx_page_size``: page size asked of Estadísticas Cambiarias v1.0 (default: 1000, the
  largest it accepts).
- ``max_pages``: safety cap on how many pages the helpers that walk a whole range will
  fetch (default: 100). It stops a paging loop against an endpoint that ignores
  ``Offset``.

.. code-block:: python

   connector = BCRAConnector(base_url="http://localhost:8080", page_size=100)

Every setting is fixed when the connector is constructed: build another instance to
configure it differently.

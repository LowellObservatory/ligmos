Quick Start Guide
=================

Installation
------------

ligmos is not published on PyPI; install from source::

    git clone https://github.com/LowellObservatory/ligmos.git
    cd ligmos
    pip install -e .

Or, if you already have the source tree, an in-place development
install works as well::

    pip install -e .

Basic Usage
-----------

Import the main modules::

    from ligmos import utils
    from ligmos import workers

Configuration Files
~~~~~~~~~~~~~~~~~~~

ligmos uses INI-style configuration files. Example::

    [instrument-1]
    host = localhost
    port = 22
    user = observer
    enabled = True

    [database-main]
    host = localhost
    port = 8086
    user = writer
    password = secret

Common Patterns
~~~~~~~~~~~~~~~

Setting up an ActiveMQ connection::

    from ligmos.utils import amq

    helper = amq.amqHelper(
        default_host='localhost',
        topics=['topic1', 'topic2'],
        user='username',
        passw='password'
    )

Parsing configuration::

    from ligmos.utils import confparsers
    from ligmos.utils import classes

    config, common = confparsers.parseConfig(
        'config.conf',
        classes.baseTarget,
        passfile='passwords.conf'
    )

Next Steps
----------

- See the :doc:`api/index` for detailed API documentation
- Check the :doc:`examples` for more usage examples
- Report issues on `GitHub <https://github.com/LowellObservatory/ligmos/issues>`_

Building This Documentation
---------------------------

Run from the repository root::

    python -m venv .venv
    .venv/bin/pip install -e .                    # package + all runtime deps
    .venv/bin/pip install -r docs/requirements.txt  # sphinx
    .venv/bin/sphinx-build -b html docs/ docs/_build/html

The first step installs the package and everything in its
``install_requires`` (including pytz). This is required because
autodoc imports every ligmos module at build time, so a venv with
only the Sphinx dependencies will fail on the first missing
runtime import.

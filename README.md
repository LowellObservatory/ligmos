# ligmos

Helper utilities for Lowell Observatory codes.

**Documentation:** <https://LowellObservatory.github.io/ligmos/>

[![Tests](https://github.com/LowellObservatory/ligmos/actions/workflows/tests.yml/badge.svg)](https://github.com/LowellObservatory/ligmos/actions/workflows/tests.yml)
[![Docs](https://github.com/LowellObservatory/ligmos/actions/workflows/docs.yml/badge.svg)](https://github.com/LowellObservatory/ligmos/actions/workflows/docs.yml)
[![CodeQL](https://github.com/LowellObservatory/ligmos/actions/workflows/codeql-analysis.yml/badge.svg)](https://github.com/LowellObservatory/ligmos/actions/workflows/codeql-analysis.yml)
[![Codacy Badge](https://app.codacy.com/project/badge/Grade/300ef9d970c44328bde4d1c0a0d68a74)](https://www.codacy.com/gh/LowellObservatory/ligmos/dashboard?utm_source=github.com&amp;utm_medium=referral&amp;utm_content=LowellObservatory/ligmos&amp;utm_campaign=Badge_Grade)

Shared building blocks for the observatory's data servants and other
codes: ActiveMQ/STOMP messaging, InfluxDB time-series storage,
instrument configuration, XML schema validation, alarms, system
monitoring, and SSH helpers.

## Requirements

- Python 3.10 or greater
- On a bare system: `libffi-dev` and `libssl-dev` (needed for the
  pynacl and cryptography dependencies to compile). An Anaconda or
  Miniconda environment avoids both.

## Installation

ligmos is not published on PyPI; install from source:

```bash
git clone https://github.com/LowellObservatory/ligmos.git
cd ligmos
pip install -e .
```

Then look for any compilation/installation failures in the
dependencies.

## Quick example

```python
from ligmos.utils import amq

helper = amq.amqHelper(
    default_host='localhost',
    topics=['topic1', 'topic2'],
    user='username',
    passw='password',
)
```

See the [documentation](https://LowellObservatory.github.io/ligmos/examples.html)
for more usage examples, including configuration parsing, worker setup,
database, and SSH operations.

## What's inside

- **Messaging** — `amq` (broker + STOMP), `amqListeners`, `messageParsers`, `packetizer`
- **Configuration and workers** — `confparsers`, `classes`, `common`, `workerSetup`, `connSetup`, `confUtils`, `defaultParser`
- **Data and persistence** — `database` (InfluxDB), `xmlschemas`, `hashes`, `dateutils`, `files`
- **Alarms and monitoring** — `alarms`, `multialarm`, `cpumem`, `pingaling`, `pids`
- **Device and host interfaces** — `ssh`, `rsyncer`, `serialComm`
- **Astronomy** — `ephemera` (astronomical/observing calculations)
- **Logging** — `logs`

The full reference, with function-level detail for every module, lives
in the [API documentation](https://LowellObservatory.github.io/ligmos/api/index.html).

## Development / testing

To run the test suite:

```bash
pip install -e .[test]
pytest
```

`tests/api_snapshot.json` records the public API surface (function/class
names, parameters, defaults). If a change alters the public API, this file
must be regenerated and the change called out in the PR description.

To rebuild the documentation locally, follow the
["Building This Documentation"](https://LowellObservatory.github.io/ligmos/quickstart.html#building-this-documentation)
section of the quick start guide.

## License

[Mozilla Public License 2.0 (MPL-2.0)](https://www.mozilla.org/en-US/MPL/2.0/)

# Installing

## What you need

- **Python 3.12 or newer.** The command is a Python program. `python3 --version`
  shows which version you have. Supported is every Python version that is
  still maintained, from 3.12 on.

## Install the command

The package `sdb-reader` is installed from the Python Package Index. Without
a version the newest one is installed; `sdb-reader==<version>` names one.
[CHANGELOG.md](../../CHANGELOG.md) says what each version changed.

With [uv](https://docs.astral.sh/uv/), which also fetches a Python if your
machine lacks one:

```bash
uv tool install sdb-reader
```

With pip, in an environment of its own:

```bash
python3 -m venv sdb-reader-env
sdb-reader-env/bin/pip install sdb-reader
```

With pip the command is then `sdb-reader-env/bin/sdb-reader`. Check that it
runs; the command prints its version:

```bash
sdb-reader --version
```

The command brings three packages with it: `structlog`, `tesserocr` for text
recognition, and `pymupdf-lite`, the lean distribution of the PDF library
PyMuPDF. If the environment already holds the full `PyMuPDF`, remove it first:
both provide the same module, and two copies of it in one environment
overwrite each other.

## Text recognition

A scanned sheet is a PDF whose pages are pictures. The program reads such a
page by text recognition. You install nothing for it: Tesseract and its German
language data come with the package, in one fixed version, so that a scan gives
the same text on every machine. A `tesseract` already on your machine is not
used. Which version read a scan is in the output, under `extraction.tesseract`.

## Licence

`sdb-reader` is free software under the GNU Affero General Public License,
version 3 or later ([LICENSE](../../LICENSE)). You may use it for any
purpose. If you pass it on, or offer a service built on it over a network,
the licence obliges you to offer the source code under the same licence.

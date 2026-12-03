"""Reads the picture of one page by text recognition (SDB-224).

Run as a script, in a process of its own: a crash in the recognition then ends
this process and not the caller's, and a page that takes too long can be
stopped. Takes the picture's pixels on standard input and its measures as
arguments, and prints the text, or with ``words`` a table of the words with
their positions (TSV).

It imports nothing of the package, so that a page costs the start of Python
and of the recognition, and no more.
"""

from __future__ import annotations

import sys
from pathlib import Path

import tesserocr

# German only: every sheet the reader takes is.
LANGUAGE = "deu"
TESSDATA = Path(__file__).with_name("tessdata")


def main() -> None:
    width, height, bytes_per_pixel, bytes_per_line, dpi = map(int, sys.argv[1:6])
    with tesserocr.PyTessBaseAPI(
        path=str(TESSDATA), lang=LANGUAGE, psm=tesserocr.PSM.AUTO
    ) as api:
        api.SetImageBytes(
            sys.stdin.buffer.read(), width, height, bytes_per_pixel, bytes_per_line
        )
        api.SetSourceResolution(dpi)
        text = api.GetTSVText(0) if "words" in sys.argv[6:] else api.GetUTF8Text()
    sys.stdout.buffer.write(text.encode())


if __name__ == "__main__":
    main()

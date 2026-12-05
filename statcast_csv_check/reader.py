from __future__ import annotations
import csv
import io
from pathlib import Path
from typing import List, Tuple
from .catalog import CATALOG

class InputError(Exception):
    pass

def parse(raw: bytes) -> Tuple[bool, List[List[str]]]:
    if not raw:
        raise InputError('empty file')
    if b'\x00' in raw:
        raise InputError('invalid CSV (contains NUL byte)')
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError as e:
        raise InputError('invalid UTF-8 ({})'.format(e))
    if not text.strip():
        raise InputError('empty file')
    try:
        rows = list(csv.reader(io.StringIO(text, newline=''), strict=True))
    except csv.Error as e:
        raise InputError('invalid CSV ({})'.format(e))
    if not rows or not rows[0]:
        raise InputError('empty file')
    missing = sorted(set(CATALOG['required']) - set(rows[0]))
    if missing:
        raise InputError('missing required column(s): ' + ', '.join(missing))
    return raw.startswith(b'\xef\xbb\xbf'), rows

def read(path: str) -> Tuple[bool, List[List[str]]]:
    try:
        raw = Path(path).read_bytes()
    except OSError as e:
        raise InputError('unreadable file ({})'.format(e))
    return parse(raw)

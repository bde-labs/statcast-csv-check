from __future__ import annotations
import datetime
import decimal
import re
from typing import Optional

def integer(value: str) -> Optional[int]:
    if not re.fullmatch(r'[+-]?[0-9]+', value):
        return None
    digits = value.lstrip('+-')
    result = 0
    for start in range(0, len(digits), 9):
        chunk = digits[start:start + 9]
        result = result * (10 ** len(chunk)) + int(chunk)
    return -result if value.startswith('-') else result

def integer_text(value: str) -> str:
    digits = value.lstrip('+-').lstrip('0') or '0'
    return '-' + digits if value.startswith('-') and digits != '0' else digits

def number(value: str) -> Optional[decimal.Decimal]:
    if not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', value):
        return None
    try:
        d = decimal.Decimal(value)
        return d if d.is_finite() and (d.is_zero() or abs(d.adjusted()) <= 1000) else None
    except (decimal.DecimalException, ValueError):
        return None

def date(value: str) -> Optional[datetime.date]:
    m = re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})', value)
    if m:
        try:
            return datetime.date(*map(int, m.groups()))
        except ValueError:
            pass
    return None

def year(value: str) -> Optional[int]:
    return int(value) if re.fullmatch(r'[0-9]{4}', value) else None

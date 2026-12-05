from __future__ import annotations
from collections import Counter
from typing import Any, Dict, List, Tuple
from .catalog import CATALOG

def inspect(header: List[str], bom: bool) -> Tuple[str, List[str], List[Dict[str, Any]]]:
    findings: List[Dict[str, Any]] = []
    def add(severity: str, message: str) -> None:
        findings.append(dict(row=0, check='columns', severity=severity, message=message))
    if bom:
        add('info', 'UTF-8 BOM stripped from header')
    counts = Counter(header)
    unique = list(dict.fromkeys(header))
    for name in unique:
        if counts[name] > 1:
            add('error', "duplicate header column '{}' at columns {}".format(name, ', '.join(str(i + 1) for i, v in enumerate(header) if v == name)))
    for name in unique:
        if name not in CATALOG['columns_119']:
            if name in CATALOG['documented_only']:
                add('warning', "documented-only column '{}' does not appear in real Statcast exports".format(name))
            else:
                add('warning', "unknown column '{}' is not in the bundled 119-column Statcast header list".format(name))
    layout = 'statcast-search-nonstandard' if any(counts[n] > 1 or n not in CATALOG['columns_119'] for n in unique) else 'statcast-search-119' if set(header) == set(CATALOG['columns_119']) else 'statcast-search-subset'
    return layout, [n for n in unique if n in CATALOG['undocumented_real']], findings

from __future__ import annotations
from typing import Any, Dict, List
from . import reader, rules_columns, rules_keys_ranges, rules_play_fields, rules_zone_plane

def analyze(raw: bytes, filename: str = '<bytes>') -> Dict[str, Any]:
    bom, rows = reader.parse(raw)
    header = rows[0]
    index: Dict[str, int] = {}
    for i, name in enumerate(header):
        if name not in index:
            index[name] = i
    layout, undocumented, findings = rules_columns.inspect(header, bom)
    def add(row: int, check: str, severity: str, message: str) -> None:
        findings.append(dict(row=row, check=check, severity=severity, message=message))
    seen: Dict[Any, int] = {}
    seasons = set()
    samples: List[Any] = []
    tracked = automatic = 0
    for i, values in enumerate(rows[1:], 1):
        if len(values) != len(header):
            add(i, 'columns', 'error', 'row has {} fields, expected {}'.format(len(values), len(header)))
            continue
        row = {name: values[pos] for name, pos in index.items()}
        n = rules_keys_ranges.check(row, i, seen, seasons, add)
        t, a = rules_play_fields.check(row, i, add)
        tracked += t
        automatic += a
        rules_zone_plane.geometry(n, i, add)
        top, bot = n['sz_top'], n['sz_bot']
        if top is not None and bot is not None and top > bot > 0:
            try:
                samples.append((i, bot / top, n['year']))
            except ArithmeticError:
                pass
    if automatic:
        add(0, 'play-fields', 'info', 'found {} automatic_ball row(s) (excluded from tracked pitch count)'.format(automatic))
    label, messages = rules_zone_plane.classify(samples)
    for message in messages:
        add(0, 'zone-plane', 'warning', message)
    counts = {s: sum(f['severity'] == s for f in findings) for s in ('error','warning','info')}
    return dict(file=filename, bom=bom, layout=layout, row_count=len(rows)-1, tracked_pitches=tracked, automatic_ball_rows=automatic, zone_plane=label, seasons=sorted(seasons), counts=counts, undocumented_columns_present=undocumented, findings=findings)

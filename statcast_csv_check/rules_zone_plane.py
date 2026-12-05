from __future__ import annotations
from decimal import Decimal
from typing import List, Optional, Tuple

Sample = Tuple[int, Decimal, Optional[int]]
ABS = Decimal('0.5047')
TOL = Decimal('0.0005')

def classify_ratios(values: List[Decimal]) -> str:
    if len(values) < 20:
        return 'insufficient-rows'
    if all(abs(v - ABS) <= TOL for v in values):
        return 'abs-2026'
    return 'operator-pre-2026' if max(values) - min(values) > Decimal('0.05') else 'ambiguous'

def ranges(rows: List[int]) -> str:
    rows = sorted(set(rows))
    result = []
    if not rows:
        return ''
    start = last = rows[0]
    for n in rows[1:]:
        if n == last + 1:
            last = n
        else:
            result.append(str(start) if start == last else '{}-{}'.format(start, last))
            start = last = n
    result.append(str(start) if start == last else '{}-{}'.format(start, last))
    return ', '.join(result)

def _classify_group(group: List[Sample]) -> Tuple[str, Optional[Tuple[List[Sample], List[Sample]]]]:
    label = classify_ratios([s[1] for s in group])
    if label != 'abs-2026':
        selected: List[Sample] = []
        run: List[Sample] = []
        for s in group + [(0, Decimal(0), None)]:
            if abs(s[1] - ABS) <= TOL:
                run.append(s)
            else:
                if len(run) >= 20:
                    selected.extend(run)
                run = []
        chosen = {s[0] for s in selected}
        other = [s for s in group if s[0] not in chosen]
        if len(selected) >= 20 and len(other) >= 20 and max(s[1] for s in other) - min(s[1] for s in other) > Decimal('0.05'):
            return 'mixed', (selected, other)
    return label, None

def classify(samples: List[Sample]) -> Tuple[str, List[str]]:
    years = sorted({y for _, _, y in samples if y is not None})
    messages: List[str] = []
    def docs(y: int, label: str, group: List[Sample]) -> None:
        if (y <= 2025 and label == 'abs-2026') or (y >= 2026 and label == 'operator-pre-2026'):
            messages.append('game_year {} rows {} show {} strike-zone ratios; Statcast docs moved plate_x/plate_z to middle-of-plate and sz_top/sz_bot to the ABS zone starting in 2026'.format(y, ranges([r for r, _, _ in group]), label))
    def mixed(a: List[Sample], b: List[Sample]) -> None:
        messages.append('mixed strike-zone definitions: abs-2026 (rows {}); operator-pre-2026 (rows {})'.format(ranges([x[0] for x in a]), ranges([x[0] for x in b])))
    if len(years) >= 2:
        groups: List[Tuple[Optional[int], List[Sample]]] = [(y, [s for s in samples if s[2] == y]) for y in years]
        unyeared = [s for s in samples if s[2] is None]
        if unyeared:
            groups.append((None, unyeared))
        classified = [(y, g, *_classify_group(g)) for y, g in groups]
        for y, g, label, _ in classified:
            if y is not None:
                docs(y, label, g)
        kinds = {label for _, _, label, _ in classified} - {'insufficient-rows'}
        if 'mixed' in kinds or {'abs-2026', 'operator-pre-2026'} <= kinds:
            abs_rows = [s for _, g, label, parts in classified for s in (parts[0] if parts else g if label == 'abs-2026' else [])]
            op_rows = [s for _, g, label, parts in classified for s in (parts[1] if parts else g if label == 'operator-pre-2026' else [])]
            mixed(abs_rows, op_rows)
            return 'mixed', messages
        season_kinds = {label for y, _, label, _ in classified if y is not None} - {'insufficient-rows'}
        if season_kinds:
            return next(iter(kinds)) if len(kinds) == 1 else 'ambiguous', messages
        label, parts = _classify_group(samples)
        if parts is not None:
            mixed(*parts)
        return label, messages
    label, parts = _classify_group(samples)
    if parts is not None:
        mixed(*parts)
        return 'mixed', messages
    if years:
        docs(years[0], label, samples)
    return label, messages

def geometry(n, index, add):
    z, x, p, top, bot = (n[k] for k in ('zone','plate_x','plate_z','sz_top','sz_bot'))
    valid = top is not None and bot is not None and top > bot > 0
    def emit(severity, message):
        add(index, 'zone-plane', severity, message)
    if z is not None and 1 <= z <= 9:
        if x is not None and x.copy_abs() > Decimal('0.9'):
            emit('error', 'zone {} has abs(plate_x)={} exceeding 0.9 feet'.format(z, x.copy_abs()))
        if p is not None and valid and (p < bot - Decimal('0.2') or p > top + Decimal('0.2')):
            emit('error', 'zone {} has plate_z={} more than 0.2 feet outside sz_bot..sz_top ({}..{})'.format(z, p, bot, top))
    elif z is not None and 11 <= z <= 14 and x is not None and p is not None and valid and x.copy_abs() < Decimal('0.708') and bot < p < top:
        emit('warning', 'zone {} lies strictly inside strike-zone rectangle (abs(plate_x)={} < 0.708, sz_bot < plate_z < sz_top)'.format(z, x.copy_abs()))

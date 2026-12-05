from __future__ import annotations
from typing import Any, Callable, Dict, Set, Tuple
from .model import integer, integer_text, number, date, year

def check(row: Dict[str, str], index: int, seen: Dict[Tuple[int, ...], int], seasons: Set[int], add: Callable[..., None]) -> Dict[str, Any]:
    def emit(severity: str, message: str) -> None:
        add(index, 'keys-and-ranges', severity, message)
    keys = []
    for col in ('game_pk', 'at_bat_number', 'pitch_number'):
        v = row[col]
        n = integer(v)
        if not v:
            emit('error', col + ' is empty')
        elif n is None:
            emit('error', "{}='{}' is not a valid integer".format(col, v))
        elif n < 1:
            emit('error', '{}={} must be at least 1'.format(col, integer_text(v)))
        keys.append(n if n is not None and n >= 1 else None)
    if all(n is not None for n in keys):
        key = tuple(keys)
        if key in seen:
            key_text = ', '.join(integer_text(row[col]) for col in ('game_pk', 'at_bat_number', 'pitch_number'))
            emit('error', 'duplicate pitch key ({}) first seen at row {}'.format(key_text, seen[key]))
        else:
            seen[key] = index
    for col, maximum in (('balls', 3), ('strikes', 2), ('outs_when_up', 2)):
        v = row.get(col, '')
        n = integer(v)
        if v and (n is None or not 0 <= n <= maximum):
            emit('error', "{}='{}' must be an integer from 0 to {}".format(col, v, maximum))
    for col, options, description in (('type', ('B','S','X'), 'B, S, or X'), ('inning_topbot', ('Top','Bot'), 'Top or Bot'), ('stand', ('L','R'), 'L or R'), ('p_throws', ('L','R'), 'L or R')):
        v = row.get(col, '')
        if v and v not in options:
            emit('error', "{}='{}' must be {}".format(col, v, description))
    v = row.get('zone', '')
    zone = integer(v)
    if v and (zone is None or zone not in set(range(1,10)) | set(range(11,15))):
        emit('error', "zone='{}' must be 1 to 9 or 11 to 14".format(v))
        zone = None
    ds = row.get('game_date', '')
    dt = date(ds)
    if ds and dt is None:
        emit('error', "game_date='{}' is not a valid ISO date".format(ds))
    ys = row.get('game_year', '')
    yr = year(ys)
    if ys and yr is None:
        emit('error', "game_year='{}' must be a 4-digit year".format(ys))
    if yr is not None:
        seasons.add(yr)
        if dt and yr != dt.year:
            emit('error', 'game_year={} does not match game_date year {}'.format(yr, dt.year))
    nums: Dict[str, Any] = {}
    bounds = {'plate_z': (-2,12,'feet'), 'release_speed': (40,110,'mph'), 'launch_angle': (-90,90,'degrees')}
    for col in ('plate_x','plate_z','release_speed','launch_angle','launch_speed','hc_x','hc_y','sz_top','sz_bot'):
        v = row.get(col, '')
        n = number(v)
        nums[col] = n
        if v and n is None:
            emit('error', "{}='{}' is not a valid number".format(col, v))
        elif n is not None:
            if col in bounds:
                lo, hi, unit = bounds[col]
                if n < lo or n > hi:
                    emit('warning', '{}={} is outside plausible range {} to {} {}'.format(col, v, lo, hi, unit))
            if col in ('sz_top','sz_bot') and n <= 0:
                emit('error', '{}={} must be positive'.format(col, v))
    top, bot = nums['sz_top'], nums['sz_bot']
    if top is not None and bot is not None and top > 0 and bot > 0 and bot >= top:
        emit('error', 'sz_bot={} must be less than sz_top={}'.format(row['sz_bot'], row['sz_top']))
    nums.update(zone=zone, year=yr)
    return nums

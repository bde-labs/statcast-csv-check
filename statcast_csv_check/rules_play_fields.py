from __future__ import annotations
from typing import Callable, Dict, Tuple

def check(row: Dict[str, str], index: int, add: Callable[..., None]) -> Tuple[int, int]:
    def error(message: str) -> None:
        add(index, 'play-fields', 'error', message)
    coords = [c for c in ('hc_x','hc_y') if row.get(c, '')]
    if coords and 'type' in row and row['type'] != 'X':
        error("hit coordinate(s) {} filled when type='{}' (expected X)".format(', '.join(coords), row['type']))
    fields = [c for c in ('launch_speed','launch_angle') if row.get(c, '')]
    if fields and row.get('type') == 'B':
        error("batted-ball field(s) {} filled when type='B'".format(', '.join(fields)))
    if row.get('description') == 'automatic_ball':
        if row.get('plate_x', ''):
            error("automatic_ball row has filled plate_x='{}'".format(row['plate_x']))
        return 0, 1
    return (1 if row['pitch_type'] else 0), 0

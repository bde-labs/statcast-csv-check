from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict

CATALOG: Dict[str, Any] = json.loads(Path(__file__).with_name('columns_119.json').read_text(encoding='utf-8'))

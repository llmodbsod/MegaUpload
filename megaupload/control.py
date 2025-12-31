from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, List

from .events import EVENT_DIR

CONTROL_FILE = EVENT_DIR / "control.json"


def _load_all_control() -> Dict[str, Any]:
    if not CONTROL_FILE.exists():
        return {}
    try:
        import json

        with CONTROL_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {}
        return data
    except Exception:
        return {}


def _save_all_control(data: Dict[str, Any]) -> None:
    import json

    CONTROL_FILE.parent.mkdir(parents=True, exist_ok=True)
    with CONTROL_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_disabled_boards(sketch: str) -> List[str]:
    """
    Retourne la liste des boards désactivées pour un sketch donné.
    """
    data = _load_all_control()
    sketch_data = data.get(sketch, {})
    disabled = sketch_data.get("disabled_boards", [])
    if isinstance(disabled, list):
        return [str(x) for x in disabled]
    return []


def set_board_disabled(sketch: str, board_name: str, disabled: bool) -> None:
    """
    Active/désactive une board pour un sketch.
    """
    data = _load_all_control()
    sketch_data = data.get(sketch, {})
    disabled_list = set(str(x) for x in sketch_data.get("disabled_boards", []))

    if disabled:
        disabled_list.add(board_name)
    else:
        disabled_list.discard(board_name)

    sketch_data["disabled_boards"] = sorted(disabled_list)
    data[sketch] = sketch_data
    _save_all_control(data)


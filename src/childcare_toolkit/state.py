"""_meta/state.json の読み書き(バッチの冪等性を支える状態ファイル)。"""

from __future__ import annotations

import json
from pathlib import Path

STATE_RELATIVE_PATH = "_meta/state.json"


def load_last_message_id(kb_root: Path) -> str | None:
    state_path = kb_root / STATE_RELATIVE_PATH
    if not state_path.exists():
        return None
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # 壊れていても処理を止めない。最初から取り直すだけで実害はない
        return None
    value = data.get("last_message_id")
    return str(value) if value else None


def save_last_message_id(kb_root: Path, message_id: str) -> None:
    state_path = kb_root / STATE_RELATIVE_PATH
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps({"last_message_id": message_id}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

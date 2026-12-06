"""新着メッセージを capture/ への生ログとして追記する。"""

from __future__ import annotations

from pathlib import Path

from .discord_client import CapturedMessage


def append_capture(kb_root: Path, messages: list[CapturedMessage]) -> None:
    """日付ごとのMarkdownファイルに、生ログとして追記する(消さない・編集しない)。"""
    capture_dir = kb_root / "capture"
    capture_dir.mkdir(parents=True, exist_ok=True)

    by_date: dict[str, list[CapturedMessage]] = {}
    for message in messages:
        date_key = message.created_at[:10] or "unknown-date"
        by_date.setdefault(date_key, []).append(message)

    for date_key, day_messages in by_date.items():
        file_path = capture_dir / f"{date_key}.md"
        with file_path.open("a", encoding="utf-8") as f:
            for message in day_messages:
                f.write(f"## {message.created_at} ({message.author_name})\n\n")
                if message.content:
                    f.write(f"{message.content}\n\n")
                if message.has_image:
                    f.write("[写真添付: 今回は未処理。アルバム機能で対応予定]\n\n")
                if message.has_audio:
                    f.write("[音声メモ添付: 今回は未処理。文字起こし機能で対応予定]\n\n")


def build_classification_input(messages: list[CapturedMessage]) -> str:
    """分類対象として、今回新規に取得したテキストメッセージだけを抜き出す。"""
    lines = []
    for message in messages:
        if not message.content:
            continue
        lines.append(f"- ({message.created_at}) {message.content}")
    return "\n".join(lines)

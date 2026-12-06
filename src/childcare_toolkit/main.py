"""夜間バッチのエントリーポイント: Discord取得 → capture追記 → 分類 → commit/push → Discord返信。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import capture_writer, classify, discord_client, state

# classify.write_entries が書き込むディレクトリ + capture/の生ログ + state.json のみを
# コミット対象として許可する。これ以外のパスが変更されていたら、バグまたは想定外の
# 書き込みとみなしてコミットを中止する(プロンプトインジェクション対策の第二防衛線)。
ALLOWED_PATH_PREFIXES = (
    "capture/",
    "journal/",
    "knowledge/",
    "ideas/business/",
    "private/",
    "_meta/state.json",
)


def run(kb_root: Path) -> None:
    bot_token = _require_env("DISCORD_BOT_TOKEN")
    channel_id = _require_env("DISCORD_CHANNEL_ID")

    last_message_id = state.load_last_message_id(kb_root)
    messages = discord_client.fetch_new_messages(channel_id, bot_token, last_message_id)

    if not messages:
        print("[main] no new messages, skipping (no commit, no notification)")
        return

    capture_writer.append_capture(kb_root, messages)

    classification_input = capture_writer.build_classification_input(messages)
    entries = classify.run_classification(classification_input)
    day = messages[-1].created_at[:10] or "unknown-date"
    summary = classify.write_entries(kb_root, entries, day)

    state.save_last_message_id(kb_root, messages[-1].message_id)

    skipped_images = sum(1 for m in messages if m.has_image)
    skipped_audio = sum(1 for m in messages if m.has_audio)

    _git_commit_and_push(kb_root, len(messages))
    _notify(channel_id, bot_token, summary, skipped_images, skipped_audio)


def _git_commit_and_push(kb_root: Path, message_count: int) -> None:
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", *args],
            cwd=kb_root,
            check=True,
            capture_output=True,
            text=True,
        )

    status = git("status", "--porcelain")
    changed_paths = [line[3:].strip() for line in status.stdout.splitlines() if line.strip()]
    if not changed_paths:
        print("[main] nothing to commit (classification produced no file changes)")
        return

    unexpected = [p for p in changed_paths if not p.startswith(ALLOWED_PATH_PREFIXES)]
    if unexpected:
        raise RuntimeError(
            "Refusing to commit: unexpected paths changed "
            f"(possible bug or unsafe content): {unexpected}"
        )

    git("add", *changed_paths)
    git("commit", "-m", f"capture: {message_count}件のDiscordメッセージを処理")
    git("push")


def _notify(
    channel_id: str, bot_token: str, summary: dict, skipped_images: int, skipped_audio: int
) -> None:
    parts = [
        f"journal {summary['journal']}件",
        f"knowledge {summary['knowledge']}件",
        f"ideas {summary['ideas_business']}件",
        f"private {summary['private']}件",
    ]
    message = f"📝 昨夜のメッセージを処理しました → {' / '.join(parts)}"
    if skipped_images:
        message += f"\n🖼️ 写真{skipped_images}枚は今回未対応です(アルバム機能は次のステップで追加予定)"
    if skipped_audio:
        message += f"\n🎤 音声メモ{skipped_audio}件は今回未対応です(文字起こし機能は次のステップで追加予定)"

    discord_client.post_message(channel_id, bot_token, message)


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Required environment variable is missing: {name}")
    return value


if __name__ == "__main__":
    run(Path.cwd())

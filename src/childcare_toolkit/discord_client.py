"""Discordチャンネルからメッセージを取得・投稿するための薄いREST APIクライアント。"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

API_BASE = "https://discord.com/api/v10"


@dataclass(frozen=True)
class CapturedMessage:
    message_id: str
    created_at: str
    author_name: str
    content: str
    has_image: bool
    has_audio: bool


def fetch_new_messages(
    channel_id: str, bot_token: str, after_id: str | None
) -> list[CapturedMessage]:
    """前回処理したメッセージID以降の新着メッセージを古い順に取得する。

    ボット自身の投稿(処理結果の返信)は、二重処理を避けるため除外する。
    """
    headers = {"Authorization": f"Bot {bot_token}"}
    params: dict[str, str | int] = {"limit": 100}
    if after_id:
        params["after"] = after_id

    with httpx.Client(timeout=30.0) as client:
        response = client.get(
            f"{API_BASE}/channels/{channel_id}/messages", headers=headers, params=params
        )
        response.raise_for_status()
        raw_messages = response.json()

    if not isinstance(raw_messages, list):
        raise ValueError(f"Unexpected Discord API response shape: {raw_messages!r}")

    messages = [_parse_message(m) for m in raw_messages if not _is_bot_message(m)]
    # Discordは新しい順/古い順どちらで返すか保証されないため、IDで明示的に昇順ソートする
    messages.sort(key=lambda m: int(m.message_id))
    return messages


def post_message(channel_id: str, bot_token: str, content: str) -> None:
    """処理結果の要約などをDiscordチャンネルに投稿する。"""
    headers = {"Authorization": f"Bot {bot_token}"}
    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            f"{API_BASE}/channels/{channel_id}/messages",
            headers=headers,
            json={"content": content},
        )
        response.raise_for_status()


def _is_bot_message(raw: dict) -> bool:
    author = raw.get("author") or {}
    return bool(author.get("bot", False))


def _parse_message(raw: dict) -> CapturedMessage:
    attachments = raw.get("attachments") or []
    content_types = [a.get("content_type") or "" for a in attachments]
    author = raw.get("author") or {}
    return CapturedMessage(
        message_id=str(raw["id"]),
        created_at=str(raw.get("timestamp", "")),
        author_name=str(author.get("username", "unknown")),
        content=str(raw.get("content", "")),
        has_image=any(ct.startswith("image/") for ct in content_types),
        has_audio=any(ct.startswith("audio/") for ct in content_types),
    )

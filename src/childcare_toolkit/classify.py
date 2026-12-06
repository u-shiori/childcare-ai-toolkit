"""Claude Code CLI(headless)を使って新着メッセージをjournal/knowledge/ideas/privateへ分類する。"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

CLASSIFY_PROMPT_TEMPLATE = """\
このリポジトリのCLAUDE.mdに書かれている分類ルールに従って、以下の新着メッセージを \
journal/ ・ knowledge/ ・ ideas/business/ ・ private/ に振り分けて、適切なファイルに \
書き込んでください(新規作成でも既存ファイルへの追記でも構いません)。

# 新着メッセージ(古い順)
{messages}

すべての振り分けが終わったら、最後に必ず次の形式の行を1行だけ出力してください。\
前後に他の文章を付けないこと。
SUMMARY: {{"journal": <件数>, "knowledge": <件数>, "ideas_business": <件数>, "private": <件数>}}
"""

DEFAULT_SUMMARY = {"journal": 0, "knowledge": 0, "ideas_business": 0, "private": 0}


def run_classification(kb_root: Path, messages_text: str, timeout_sec: int = 600) -> dict:
    """Claude Codeをheadlessで起動し、分類結果の件数サマリを返す。

    LLM出力は構造が保証されないため、パース失敗時は0件サマリにフォールバックする
    (呼び出し元をクラッシュさせない)。
    """
    if not messages_text.strip():
        return dict(DEFAULT_SUMMARY)

    prompt = CLASSIFY_PROMPT_TEMPLATE.format(messages=messages_text)

    result = subprocess.run(
        [
            "claude",
            "-p",
            prompt,
            "--permission-mode",
            "acceptEdits",
            "--allowedTools",
            "Read Write Edit",
            "--output-format",
            "json",
        ],
        cwd=kb_root,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
    )

    if result.returncode != 0:
        print(f"[classify] claude CLI failed (exit={result.returncode}): {result.stderr[:2000]}")
        return dict(DEFAULT_SUMMARY)

    return _parse_summary(result.stdout)


def _parse_summary(stdout: str) -> dict:
    # Stage 1: --output-format json の最終オブジェクトからresultテキストを取り出す
    final_text = stdout
    try:
        payload = json.loads(stdout)
        if isinstance(payload, dict) and "result" in payload:
            final_text = str(payload["result"])
    except json.JSONDecodeError:
        pass  # stdoutがJSONでなくても、素のテキストとしてそのまま探しにいく

    # Stage 2: "SUMMARY: {...}" の行を抜き出してスキーマ検証する
    match = re.search(r"SUMMARY:\s*(\{.*\})", final_text)
    if not match:
        print(f"[classify] SUMMARY line not found in output: {final_text[:500]}")
        return dict(DEFAULT_SUMMARY)

    try:
        summary = json.loads(match.group(1))
    except json.JSONDecodeError:
        print(f"[classify] SUMMARY line was not valid JSON: {match.group(1)[:500]}")
        return dict(DEFAULT_SUMMARY)

    if not isinstance(summary, dict):
        return dict(DEFAULT_SUMMARY)

    return {key: int(summary.get(key, 0) or 0) for key in DEFAULT_SUMMARY}

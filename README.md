# childcare-ai-toolkit

Discord に投げた育児の記録(テキスト・感情・気づき)を、[Claude Code](https://claude.com/claude-code) が毎晩自動で日記・ノウハウ・事業アイデアに分類してくれる仕組みのコード一式。

個人情報は一切含まない。データ本体は別の非公開リポジトリ(`childcare-knowledge-base`)に入っており、このリポジトリは「仕組み」だけを公開している。

## 仕組み

```mermaid
flowchart LR
    A[Discordに投げる] --> B[GitHub Actions\n毎日深夜cron]
    B --> C[Discord APIで\n新着メッセージ取得]
    C --> D[capture/に生ログ追記]
    D --> E[Claude Code CLI\nheadlessで分類]
    E --> F[journal/knowledge/\nideas/private に保存]
    F --> G[git commit & push]
    G --> H[Discordに結果を返信]
```

1. 本人がDiscordにテキスト/音声メモを投げる(整形しない)
2. 毎晩、GitHub Actionsが新着メッセージを取得し `capture/` に追記する
3. Claude Code CLI(`claude -p`, headless)が、`childcare-knowledge-base` リポジトリの `CLAUDE.md` に書かれた分類ルールに従って `journal/` / `knowledge/` / `ideas/business/` / `private/` に振り分ける
4. 結果をコミット・pushし、処理件数をDiscordに返信する(本人はGitHubを開かなくても確認できる)

## セットアップに必要なもの

- Discord Bot(`Read Message History` 権限、対象チャンネルに参加済み) → `DISCORD_BOT_TOKEN` / `DISCORD_CHANNEL_ID`
- Anthropic APIキー(Claude Pro契約とは別の、API利用分の課金が発生する) → `ANTHROPIC_API_KEY`

これらを `childcare-knowledge-base` リポジトリのGitHub Secretsに設定する(ワークフローはそちら側に置く)。

## ローカルでの動作確認

```bash
cd ../childcare-knowledge-base  # データ用リポジトリのルートで実行する
export DISCORD_BOT_TOKEN=...
export DISCORD_CHANNEL_ID=...
export ANTHROPIC_API_KEY=...
uv run --project ../childcare-ai-toolkit python -m childcare_toolkit
```

## スコープ

現時点(フェーズ0)では、テキストメッセージの capture → journal/knowledge/ideas/private への分類までを自動化している。写真→アルバム化、音声メモの文字起こし、週次発信ドラフト、月次システムレビューは次のステップ。

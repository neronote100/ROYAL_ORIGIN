# 🌙 ROYAL ORIGIN
まだ見ぬ同期に、会いにいこう。

非公式のnote投稿開始日検索。公開記事の初投稿候補を日付から検索するコミュニティプロジェクトです。

- [公開カレンダー](https://neronote100.github.io/ROYAL_ORIGIN/) ・ [実行履歴](https://github.com/neronote100/ROYAL_ORIGIN/actions/workflows/origin.yml)
- 現行の開発方針は [引き継ぎ書](docs/CODEX_HANDOFF.md) と [Comment Reader 連携・検証手順](docs/COMMENT_READER.md) を参照してください。
- 城下町の指定44人と既存同期を維持し、2026年12月5日以降の「#はじめてのnote」を対象に公開お題ページの新着50件を毎時08分・38分頃に確認します。GitHub Actions の混雑で遅れる場合があります。閲覧操作で収集は起動しません。無料構成で外部検索API・過去日の探索・認証の流用は行いません。
- 新人は本人RSSと照合した初投稿の有力候補です。全履歴や削除・非公開記事は確認できません。訂正・掲載除外は Issues で管理者が確認します。個人情報や認証情報は投稿しないでください。
- note株式会社とは無関係です。

## ローカル
Python 3.12（外部ライブラリ不要）。python -m unittest discover -s engine -p 'test_*.py'。python -m http.server 3000 --directory site で閲覧。

## 公開メタデータの取込

既存の Swipe Reader の公開JSONと、端末内で変換した Comment Reader の公開JSONを取り込めます。Actions の Run workflow で main の `reader_json` に公開項目だけを入力します。生の応答や認証情報は渡さないでください。[公開お題ページの新着50件](docs/COMMENT_READER.md) は実データで確認しました。本番でタグRSSへ切り替える場合は Actions 変数 `ORIGIN_PUBLIC_NEW_ALLOWED` を `false` に設定します。

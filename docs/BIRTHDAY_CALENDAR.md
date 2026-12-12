# ROYAL ORIGIN 誕生日カレンダー (2026-12-12)
ユーザーの方針変更: 世代・開始年を問わず、noteを始めた月日をみんなで祝う。登録はプロフィールURL＋月日。実際の生年月日ではない。初期登録は従来の城下町44人のみ。外部同期候補65人・新人候補は登録しない。旧データはGit履歴・リポジトリに残すが、新しいPages公開物には含めない。
- 自動収集/検索の定期workflowを停止。登録/閲覧はnoteへの通信なし。外部検索/AI/クレジットサービスなし。
- D1: note ID（重複は大文字小文字を区別しない）、表示名（初期メンバーは既存名、自己登録はID）、月・日、登録種別、管理コードのSHA-256のみ。誕生日の年、メール、本文、Cookieは保存しない。公開APIに管理コード/hashを含めない。
- 2/29登録可能。自己申告で本人確認はしない。重複防止、登録時に一度だけ発行する管理コードで日付訂正/削除。初期メンバー・誤登録・コード紛失は管理者がD1管理画面で対応。なりすましを完全には防げない。サイトの公開同意は必須。新規登録は全体500件/JST日で安全上の上限、Cloudflare自身の無料枠も別途存在する。
- PagesはD1が未設定なら静的44人を表示、登録ボタン無効。Workerをデプロイするまでは実際の一般登録はできない。

## 初回デプロイ（Cloudflareアカウントで実行）
既存Worker名 royal-origin-api を引き継ぐ。CloudflareでD1データベースを作成後、IDを設定。既存Workerの旧 /catalog /sync /debuts は置換後なくなる（旧データはGitで保管）。
```sh
cd cloudflare
npx wrangler d1 create royal-origin-birthdays
# wrangler.toml の database_id を発行されたIDに置換
npx wrangler d1 migrations apply royal-origin-birthdays --remote
npx wrangler deploy
```
D1は無料プランを確認。Worker /health が registration:true、/birthdays/calendar が44人になり、サイトの登録ボタンが有効になることを確認。初回登録テストは本人のテスト用IDのみ、管理コードで削除。DB未設定のまま本番公開を成功扱いにしない。
管理者による訂正・削除は本人からの申出を確認後、Cloudflare D1コンソールで実施。管理コード/ハッシュを他者へ送らない。公開登録の不正利用が目立つ場合は登録停止・追加の防止策を検討。

# 🌙 ROYAL ORIGIN
まだ見ぬ同期に、会いにいこう。

非公式のnote投稿開始日検索。公開記事の初投稿候補を日付から検索するコミュニティプロジェクトです。

- 公開予定: https://neronote100.github.io/ROYAL_ORIGIN/
- 管理者: Settings → Pages → Source を GitHub Actions に設定。Actions → ROYAL ORIGIN update and publish → Run workflow で初回公開。
- 毎日 05:23 JST 頃に実行（遅延・停止の可能性あり）。手動実行では target_date を指定できます。
- 外部検索を有効化する場合、Brave Search API の契約・利用条件・課金を確認したうえで Settings → Secrets and variables → Actions に BRAVE_SEARCH_API_KEY を設定。未設定はRSSのみ。初回のバックフィルは2026-08-25から過去へ1日ずつ進みます。
- 自動収集は robots.txt に従い、内部API・月別アーカイブ・note検索ページは巡回しません。公式RSSと許可された外部検索APIを使用。外部検索候補の公開日時は記事のメタデータが取得できる場合のみ採用。RSSは最新記事のみで網羅性なし。
- 初投稿日は登録日とは異なり、削除・非公開記事や検索未収録記事は確認できません。候補・本人申告・公開履歴確認済を区別します。本人申告・確認済は管理者レビューで追加するものとし、自動昇格しません。
- 自己登録、訂正、除外、調査依頼は Issues を管理者が確認。自己登録は本人性と根拠を確認し site/data/catalog.json に追加、調査依頼は手動workflow入力、掲載除外は engine/config.json の exclude に ID を加え、カタログからも削除して公開します。公開Git履歴に残る場合は履歴削除も検討してください。
- 記録項目は公開ID、表示名、候補日、根拠URL、確認区分、発見日。本文・画像・個人属性は保存しません。個人情報をIssuesに投稿しないでください。
- 公開検索の結果は網羅性を保証しません。アクセス拒否・規約変更があれば停止・見直し。
- note株式会社とは無関係です。

## ローカル
Python 3.12（外部ライブラリ不要）。python -m unittest discover -s engine -p 'test_*.py'。python -m http.server 8000 --directory site で閲覧。

## 新規発掘と進捗
サイトの「新規発掘を実行」は日付を含むGitHub Issueを作成する画面へ移動します。GitHubで送信すると issues.opened で自動実行。公開サイトは実際のbotコメントから工程進捗を表示し、完了時にカタログを再読込します。匿名のワンクリック起動は未対応です。期間は最大3日、公開依頼は全体で1日3件に制限。GitHub Actionsの同時実行制御により待機中の依頼が取り消されることがあり、起動待ちの場合はActionsを確認してください。タグRSSは利用可否を実行時に検証し、失敗を履歴に記録します。過去日を網羅するには外部検索APIが必要です。
## Ver.2 daily-first
Public searches use the saved catalog only. Daily collection at 05:23 JST (best effort) plus manual/push start, with same-JST-day guard. Maximum 3 tag RSS, 12 member RSS, 5 new creator RSS and one bounded sitemap shard plus robots/index per day. No paid search; no automated archives/API. A 403/429/503 stops the run. Member display is limited to public note IDs, names, and public article links; no Discord aliases or private records. Observed dates are not first-post dates; candidates remain candidates. Cloudflare read-only Worker source is under cloudflare/; deployment requires account connection. Public request Issues are now manual review, not auto-triggered. 

## Current scope (2026-12-12)
The supplied public member list is the exclusive allowlist (43 supplied note IDs plus nero_notelover, 44 total). No general discovery, hashtag RSS, sitemap or outside account lookup. Search, member display, daily collection and Worker catalog are limited to that roster. Historical Git commits may contain older public records. No CSV membership numbers, plans, or contact details are imported. Only oldest observed dates are shown as reference, not confirmed first-post dates.

## Town-first sync discovery
Official members remain exactly 44. External candidates are stored separately in sync_candidates and only accepted when public article metadata independently matches one of the 39 member dates and an introductory title. Follower counts are taken from public profile pages only when unambiguous. Unknown counts are not zero. Daily maximum: 1 robots, 3 tag feeds, 8 article and 8 profile requests; stop on 403/429/503. Existing manually found URLs are a verification queue, not verified candidates. For new historical searches, create a Tavily Researcher free account (no billing/overage), add repository Actions secret TAVILY_API_KEY and variable TAVILY_FREE_ONLY=true. Do not enable paid plans. Up to 4 basic queries per day and 120 attempts per month, independently verify note metadata; no snippets or article bodies stored. Review provider sharing conditions before activating. Without the key, process queue and RSS only; historical discovery remains limited. Cloudflare /sync?member=... returns date-specific candidates sorted by followers; static Pages fallback works if Worker cache is stale.

## Current mode: forward newcomer discovery
From 2026-12-05, poll the public RSS for はじめてのnote and 自己紹介 once per JST day, collect the newest entries, verify an exact single-item author RSS and article publication metadata, keep candidates and official preview URLs, no image files. Max 12 author and 12 article checks daily; no Tavily, no past-date query, no private API or archive crawling. Retain old town sync candidates but do not search old dates. RSS is a limited sample, not proof of lifetime first publication or complete seven-day coverage. All previously accepted newcomers remain searchable. /debuts returns date-filtered results; the website falls back to Pages if Worker is stale.

## Six-hour feed capture and reader import
RSS sampling now runs at 05:23, 11:23, 17:23 and 23:23 JST, with a shared maximum of 12 author verifications per day (3 per slot), stop for the day on access restrictions. Pending leads age out after seven days; accepted entries remain. Imported metadata in engine/debut_imports/*.json uses the existing Nero Swipe Reader fields (url, urlname, name, nickname, publishAt). Format: {"format":"royal-origin-hashtag-v1","hashtag":"はじめてのnote","items":[...]}. Only already obtained public metadata may be supplied; no credentials, account identifiers, like states, article bodies, or automated access to disallowed APIs. Each lead still needs public RSS and article verification. The public tag page probe found no normal next-page link, and robots.txt disallows /api/* for crawlers. Seven-day completeness is not claimed.

## Discovery v2
Hourly public RSS capture, primary tag plus rotating secondary, five tags at initial bootstrap. Official media:thumbnail and note:creatorName are used directly; no article-page fetch for new records. Verification requires matching oldest entry in a non-truncated (<25) creator RSS; same-second ambiguity and incomplete feeds are rejected. Previously observed earlier articles exclude leads locally. The verification limit is one author RSS per hour, 24 per day (old 12 cap retained on migration day). Stops on access restrictions. Capture and verification are separate phases with durable checkpoint. Coverage is partial and no 100/day guarantee. No unofficial API.

## Current policy v3 — はじめてのnote only
Only the exact official hashtag はじめてのnote is used for new discovery and reader imports. Other-tag-only leads are removed from the active verification queue; earlier observed public articles remain as local negative evidence. Scheduled capture at :08 and :38 JST, one verification in the second half of each hour, 24/day max (12 migration day). Previously registered town and historical sync records are retained. No claim of complete coverage. No internal API.

## Hashtag search bridge (v4)
The reader feature branch adds a user-triggered exact-tag latest-50 search, including previously liked articles, and a separate public metadata export button. No background note API calls or credential transfer. Upload the generated JSON into engine/debut_imports/ on GitHub; the workflow imports immediately before the regular collection guard, prioritizes imported candidates and deduplicates by file hash and URL. Creator RSS remains required for verification; imported tag membership is reported evidence, not independently verified. Public RSS remains the unattended fallback; there is no authorized server-side hashtag API connection. No automatic browser upload or release of the reader extension has been performed.

## Reader import without committing a JSON file
On the reader preview, fetch the exact tag latest 50, then copy the public JSON and open the main workflow dispatch page. Paste it into optional `reader_json` and run on main. The workflow validates/imports it before the RSS schedule guard, without shell interpolation or credentials in the payload. Public article metadata only; dispatch inputs may be retained in workflow history. Duplicate snapshots and URLs are ignored. This is a user-triggered bridge, not unattended access to note's internal API.

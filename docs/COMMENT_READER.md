# Comment Reader 連携と初投稿候補の検証

2026-12-12 に ROYAL_ORIGIN の `35b1807` から調査。運用経路は公開お題ページの新着一覧、代替の公開タグRSS、利用を許された取得済みデータのオフライン取込。対象は完全一致の「#はじめてのnote」のみ。

## 公開お題ページでの新着50件実測

2026-12-12 JST に [#はじめてのnote の新着](https://note.com/contest/はじめてのnote?f=new) を確認。通常のハッシュタグURLは人気順に転送された。公開ページ内の「新着」リンクを使うと、初期HTMLに公開記事50件が含まれていた。ログイン、内部API、追加ページ、個別記事の照会は不要だった。

| 実測 | 結果 |
|---|---|
| 14:09 のサンプル | 13:20:21〜14:06:58 の50記事、28投稿者。先頭25件は14:08頃のタグRSSとURL・秒単位の日時・順序が一致 |
| 先行投稿 | 50件内で22件、既存の公開観測から追加8件で計30件。残る20件は未確認 |
| 14:11 開始の隔離実行 | 13:24:28〜14:11:21 の50記事。上のサンプルと47記事が重複。検証待ち39件から既存の先行投稿あり14件を除外、新規20件で45件。本人RSS照会0件 |
| 公開状態 | 実測用データは公開カタログへ追加していない。確認待ちは新人の人数に含めない |

この2時点の比較から30分間隔での網羅性は判断できない。対象ページのHTML構造は変更され得る。公開HTMLには一覧用の抜粋等も含まれるが、ページ自体、本文、コメント、スキ関連の値は保存しない。スクリプトを実行せず、経路・タグ・新着順・50件分のキーと一覧の一致・公開状態・日時の降順を検査する。重複があっても51件目以降の取得は行わない。前記事の有無や総記事数を示す確実な項目は見つからず、引き続き投稿者ごとに照合する。

### 運用と切り戻し

- 本番の GitHub Actions は毎時08分と38分に実行予定。遅延・未実行があり得る。対象は公開お題ページの新着一覧で、実行時刻が同じ30分枠の再起動は取得を省略する。一覧の取得は最大48回/日。robots.txt 確認と上限付きの本人RSS確認は別に数える。閲覧操作では収集しない。
- [robots.txt](https://note.com/robots.txt) の一般クローラー規則で対象ページの除外は確認されなかった。個別許諾を取得したという意味ではない。規約や配信条件の変更時には運用を見直す。緊急に全収集を止める場合は Actions で origin.yml を無効にし、実行中なら中止する。
- 本番でリポジトリの Actions 変数 `ORIGIN_PUBLIC_NEW_ALLOWED` が未設定のときは `true` として扱う。タグRSSへ戻すには `false` にする。ローカルの Python 単独実行は明示的に `true` とした場合のみ新着一覧を使う。Workerの再配備や新たな認証は不要。
- 401・403・429・503、robots拒否、リダイレクトの場合はその日（JST）の取得を止める。Retry-After が翌日以降まで続く場合も指定時刻まで両経路を停止する。新着一覧の不一致や通信障害では前回正常値を維持し、同じ枠で再取得しない。次の枠からタグRSSを使う。通信障害なら翌日から新着一覧に復帰する。形式不一致なら、原因を解消後に `false` で一度新しい枠の収集を終えてから変数を削除して再開する。
- 検証は Actions の `DEBUT RESULTS` と、main の `site/data/catalog.json`、Pages、Worker の `debut_stats.feed_ranges["はじめてのnote"]` で行う。`source` が `contest_new`、`count` が50、`sampled_at` が更新されていることを確認する。`stopped`、`capture_failed`、`contest_suspended` も見る。定期実行は `event=schedule` で確認する。
- 利用可能な取得済みの初期HTMLがある場合、次のコマンドは通信せずにURL・投稿者ID・公開日時・先行投稿の判定だけをCSVに出力する。HTMLを GitHub に送らない。

```sh
python engine/previous_report.py --new-page < /path/to/new.html > /tmp/royal-origin-new50.csv
```

## P0 の調査結果

- [Comment Reader の Worker](https://github.com/neronote100/nero_comment_reader/blob/e297893/mcp/worker.js#L705-L860) では、`/event/source-page` と `list_event_source_page` が `getEventSourcePage` → `fetchEventSourcePage` → `noteJson` を呼ぶ。新着順、ページ指定、Cookie ヘッダーなし、キャッシュ指定20秒。取得先は note の内部API。正規化済み一覧には本文プレビューとスキ数が含まれ、サムネイル、公開記事数、フォロワー数、前記事は渡らない。公開日時には作成日時の代替値があり得るので、本人RSS照合が必要。
- [画面](https://github.com/neronote100/nero_comment_reader/blob/e297893/app.js#L510-L555) は取得直後にコメント確認へ進み、未コメントだけを表示する。`/event/search` も加工済みで最大10件。今回使えるのは加工前の一覧。定期同期はコメント用で、秋の企画の保存データは別マガジン用。対象タグ50件の定期保存先は確認できなかった。Worker の /health は正常。稼働中のコミットとイベント検索の実応答は未確認。
- Swipe Reader の main は `84bfee9`。新着50件の公開JSON出力は[試験ブランチ](https://github.com/neronote100/nero-swipe-reader/commit/b2177c43cde5f098ee9fd69351e7322481a544ad)のみ。[ビルド成功](https://github.com/neronote100/nero-swipe-reader/actions/runs/48929996092)。拡張側の重複除去前の件数は受信側では復元できない。ouji-note-mcp の `8c7406f` の OIDC は別用途。認証・Cookie・スキ操作は使わない。
- [利用規約 第25版](https://note.com/terms)、[robots.txt](https://note.com/robots.txt)、[公式APIの案内](https://www.help-note.com/hc/ja/articles/46643492548121)、[RSSの案内](https://www.help-note.com/hc/ja/articles/4402395202841)を確認。一般クローラーの /api/* は除外。公式APIの案内は note pro の法人連携向け。無料で任意の第三者のタグ新着50件を無人取得し、メタデータを再掲できる許諾は確認できていない。RSSの案内にもタグの50件取得保証はない。Comment Reader 経由を含め、内部APIの無人取得は追加しない。
- 内部APIは対象外のままとする。今回の運用対象は上記の公開ページに限定し、一般公開されている一覧情報を少ない回数で読み取る。HTTP 200 や模擬テストは利用許諾の根拠にならない。

## 取得済みデータを渡す

既に利用許可があるページだけを端末内で処理する。生のページはリポジトリ、Actions、Issues に入れない。入力は `capturedAt` と、先頭から連続する取得済みの source-page 応答（または MCP の structuredContent）をまとめた JSON。以下は架空の最終ページ。

```json
{"capturedAt":"2026-12-12T04:00:00Z","pages":[
  {"ok":true,"sourceType":"hashtag","source":"#はじめてのnote","page":1,"nextPage":null,"count":1,
   "articles":[{"key":"nabcdef","articleUrl":"https://note.com/example/n/nabcdef","authorUrlname":"example","authorName":"Example","title":"記事","publishedAt":"2026-12-12T12:34:56+09:00"}]}
]}
```

```sh
python engine/comment_reader.py < /path/to/authorized-pages.json > /tmp/royal-public.json
```

変換はネットワークを使わない。取得済みの先頭50行、または明示された最終ページまでで停止。欠落、循環、空ページ、不正な記事、部分失敗は全体を拒否。本文やスキ情報は出力しない。出力の公開項目を確認してから既存の `reader_json` 入力に渡せる。入力は履歴に残り得る。Swipe Reader の v1 は変換不要。両経路とも提供されたタグ情報として扱い、欠損する公開値を推測しない。

## 状態と運用

- `windows` に取得元別の直近記事キー、`feed_ranges` と `reader_windows` に除外前件数、ユニーク数、JST範囲、前回重複数を保持。初回重複は null、0 は取得漏れの可能性。取得時刻不明の旧形式では取込時刻を使用。一覧の欠落・失敗時は前回正常値を維持する。リーダー入力があっても定期取得の回数は増減しない。
- タグ根拠と本人RSS一致を別に記録。本人RSSが25件未満、記事と時刻が一致し、先行記事・同秒の別記事・欠損がないときだけ候補にする。旧キューの分単位の日時は同じ分まで照合し、秒は本人RSSから取得。既知の先行記事はローカル除外。登録後の先行記事は `review_older` で要確認とし自動削除しない。
- 旧キュー22件は [旧状態](https://github.com/neronote100/ROYAL_ORIGIN/blob/f526d9b/engine/debut_state.json) と対象タグ、URL、日時、タイトル等が一致。当時の [1回目](https://github.com/neronote100/ROYAL_ORIGIN/actions/runs/48923190125) はRSSのみ、[2回目](https://github.com/neronote100/ROYAL_ORIGIN/actions/runs/48924103135) も入力JSONなし。これらだけ取得元を補った。タイトルはタグ所属の根拠にしない。
- `queue` は保留を含む。確認失敗・対象不在・不完全なRSSは翌日以降1回再評価できる。満杯、同秒、時刻不一致、証拠不足は保留。従来の14日を過ぎた候補は待ち行列から外し、保留を処理済み台帳に書かない。1時間に最大1人、通常24人/日なので、全件合格でも100人/日は達成できない。
- main の Actions は本人RSS照会の前に収集結果・予約済み回数・停止フラグを Git に保存。競合で保存できなければ照会しない。中断で予約だけ残ると当日は安全側に停止する。401/403/429/503、robots拒否も停止。予約前にランナーが消失した場合は未保存のタグ取得結果を失う可能性がある。同一実行枠の通常の再起動は照会しない。公開内容に差分のない定期実行は Pages 配信を省略する。
- カタログは既存スキーマ1のまま。Worker の変更・再デプロイは不要。戻す場合はコードの変更のみを戻し、最新の台帳とカタログを古いコピーで上書きしない。

## 検証方法

```sh
python -m unittest discover -s engine -p 'test_*.py'
# 任意。Playwright と Chromium のある環境で外部通信を模擬
python tests/calendar_smoke.py
# 任意。隣に nero_comment_reader を配置した環境で Node.js 24 を使用
node tests/comment_reader_contract.mjs
```

既存 main の[実行ログ](https://github.com/neronote100/ROYAL_ORIGIN/actions/runs/48930738008)と Pages・Worker のカタログは城下町44人、同期8人、新人候補1人、待ち39件。12月12日13時30分頃の公開タグRSS実測は25件（12:57:48〜13:26:32 JST）、画像URLあり25件。コピーへの適用で待ち47件、同一データの再適用で増加なし。移行日12件を消費済みのため本人照会は追加していない。Comment Reader 本体を用いた模擬2ページ50件と実RSSの計測は別の検証であり、この時点での実検索50件は未達。後続の公開お題ページでの実測は本書冒頭に記載。


公開確認では Pages の HTML・カタログと Worker の /health・/catalog・/debuts が HTTP 200。Python 標準クライアントでの再確認中に Worker へのリクエストで HTTP 403 が一度発生した。原因は未特定。公開ページを Chromium で確認した際は Worker の /catalog が HTTP 200 で、読み込んだ JSON は main と一致した。画像リクエストはこの確認では無効にした。

## 記事一覧から先行投稿の有無を判断する

[Comment Reader の creatorArticles](https://github.com/neronote100/nero_comment_reader/blob/e297893/scripts/sync-comments.mjs#L89-L118) と [fetchCreatorArticlesLive](https://github.com/neronote100/nero_comment_reader/blob/e297893/mcp/worker.js#L409-L435) が使う記事キー、記事URL、公開日時の3項目を流用する。投稿者IDは記事URLから確認する。既存の取得処理は王子の投稿を対象としており、任意の人の投稿履歴は提供していない。対象を広げるための認証や内部API呼び出しは行わない。

変換元の JSON に、利用許可のある取得済みの投稿者別一覧があれば、任意の `creatorArticles` として加えられる。上の例に追加する場合の形式は次の通り。

```json
{"creatorArticles":[
  {"key":"nabcdef","url":"https://note.com/example/n/nabcdef","publishedAt":"2026-12-12T12:34:56+09:00"},
  {"key":"nabcdee","url":"https://note.com/example/n/nabcdee","publishedAt":"2026-12-11T11:30:00+09:00"}
]}
```

対象自身のURLと公開日時が一致し、同じ投稿者の別記事がそれより前にあるときだけ、観測範囲内の先行記事のURLと日時を `previousArticle` として添える。提供一覧は保留理由 `reported_older` に使い、永久除外の根拠にはしない。投稿者別一覧がなければ、タグ一覧内で同じ確認を行う。抜けのある一覧では、直前の記事を特定できなくても先行投稿の存在を判断できる。本文、プレビュー、コメント、スキ情報は判定と出力に使わない。

定期処理では検証待ちの公式タグRSSと過去の観測を投稿者ごとに突き合わせ、先行投稿が確認できた記事を本人RSS照会の前に除外する。旧記録で秒が不明な場合は同じ分の順序を決めない。先行記事が見当たらないだけなら未確認とし、本人RSSの照合が成功した場合だけ「公開RSS内になし」とする。削除・非公開を含む全履歴は判断できない。

```sh
# 保存済みの検証待ちと登録済み新人候補から端末内で作成。通信・状態変更なし
python engine/previous_report.py > /tmp/royal-origin-previous.csv
```

12月12日の再検証で、保存済みの検証待ち39件から先行投稿あり14件を抽出し、残り25件は未確認。登録済み候補1件は本人の公開RSS内で先行投稿なし。同じ実測タグRSS25件を前節と同じコピーに適用すると、先行記事の照合を追加した結果、検証待ちは47件から33件に減った。本人RSS照会を14回節約したという意味ではない。既存の時間別上限と投稿者別の優先処理は維持する。

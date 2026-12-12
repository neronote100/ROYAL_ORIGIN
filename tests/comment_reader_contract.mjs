// Offline integration check against the sibling checkout. Run from the repository root.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";

const capturedAt = "2026-12-12T04:30:00Z";
let calls = 0;
globalThis.fetch = async (url, init) => {
  calls++;
  const u = new URL(url);
  assert.equal(decodeURI(u.pathname), "/api/v3/hashtags/はじめてのnote/notes");
  assert.equal(u.searchParams.get("order"), "new");
  assert.equal(Number(u.searchParams.get("page")), calls);
  const headers = new Headers(init.headers);
  assert.ok(!headers.has("cookie") && !headers.has("authorization"));
  const notes = Array.from({ length: 25 }, (_, j) => {
    const i = j + (calls - 1) * 25;
    return {
      key: "n" + i.toString(16),
      user: { urlname: "u" + i, nickname: "User" + i },
      name: "Title" + i,
      body: "must-not-export",
      like_count: 150,
      liked: true,
      publish_at: new Date(Date.parse(capturedAt) - i * 1000).toISOString(),
    };
  });
  return Response.json({ data: { notes, next_page: calls + 1 } });
};

const { default: worker } = await import("../../nero_comment_reader/mcp/worker.js");
const pages = [];
for (const page of [1, 2]) {
  const url = new URL("https://example.test/event/source-page");
  url.search = new URLSearchParams({ type: "hashtag", q: "はじめてのnote", page });
  const response = await worker.fetch(new Request(url), {});
  const data = await response.json();
  assert.equal(data.ok, true);
  assert.equal(data.articles[0].preview, "must-not-export");
  pages.push(data);
}
assert.equal(calls, 2);

function python(args, input) {
  const result = spawnSync("python", args, { input, encoding: "utf8" });
  assert.equal(result.status, 0, result.stderr);
  return result.stdout;
}
const exported = python(["engine/comment_reader.py"], JSON.stringify({ capturedAt, pages }));
assert.doesNotMatch(exported, /must-not-export|like|preview/i);
const check = `
import sys
sys.path.insert(0, 'engine')
from reader_import import merge_exports
state = {}
raw = sys.stdin.buffer.read()
stats = merge_exports(state, {}, [raw, raw], '2026-12-12', set())
assert stats['new'] == 50 and len(state['queue']) == 50
assert state['queue'][-1]['published_at'] == '2026-12-12T13:29:11+09:00'
assert all(item['reader_sources'] == ['comment_reader'] for item in state['queue'])
`;
python(["-c", check], exported);
console.log("Comment Reader → public v1 → verification queue: 50 synthetic items, zero network requests");

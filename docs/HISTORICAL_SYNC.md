# Historical sync search
- Date-only independent search, not catalog/seed URL replay. Existing 65 candidates are a comparison baseline, not ground truth.
- Four basic search requests per JST day, 120/month maximum, and four public article checks/day. Requires a Tavily API key and explicit TAVILY_FREE_ONLY=true Actions variable after confirming no pay-as-you-go. No key or consent: no searches; live RSS/contest collection unchanged.
- Prioritize least-searched dates then fewer registered candidates. Query variants use exact hashtag and date; article date and tag evidence required. Results remain candidates, not proven earliest posts. Existing records retained.
- Benchmark runs on feature branch without writing catalog. Separate sample test verifies actual public article pages using URLs from independent ChatGPT web search; this tests parser, not independent GitHub search.
- Existing note stop/Retry-After respected; if historical search receives access denial, halt historical and record retry date where supplied. Do not use internal API or search-page scraping.
- Search overlap is measured before excluding known rows. A known URL returned from a date query is a rediscovery; a verified rediscovery additionally passes the article check. New results are not assumed to be true first posts. No claim of complete recall.

## First execution (2026-12-12 JST)
[GitHub Actions run 48959226540](https://github.com/neronote100/ROYAL_ORIGIN/actions/runs/48959226540): 64 tests passed; TAVILY_API_KEY absent and TAVILY_FREE_ONLY unset; autonomous provider did not run. Three independently web-searched known article URLs passed real public HTML date/tag validation (3/3). No historical production candidates added by this run. Configure the key and free-only flag to enable independent discovery; do not paste secrets into chat or repository files.

# Troubleshooting

| Symptom | Fix |
|---|---|
| `Not acknowledged. Re-run with --yes ...` | Expected on first non-interactive run (CI, cron). Pass `--yes` once you've read the notice. |
| Crawl finds 0 or very few pages | Check `--include-subdomains` if content lives on a subdomain; check the site isn't blocking the crawl in `robots.txt`; try `--ignore-robots` only if you're authorised to and need to confirm that's the cause. |
| `wordlist` output is huge | Lower `--max-words`, raise `--min-length`, or use `--mutate none`/`basic` instead of `full`. |
| Few/no people or products found | Many sites render content with JavaScript, which CrawlX doesn't execute; or the site simply doesn't use JSON-LD/meta tags — the terminology list will still pick up recurring vocabulary. |
| `report` command fails with a missing file | `report` needs `--entities` (and `--words`, `--crawl` for full stats); run `extract` and `wordlist` first, or just use `crawlx run`. |
| Map/report charts look empty | Normal for a very small crawl (e.g. a 1-page site) — there's simply little to chart. |
| Need to re-run just the demo | `crawlx demo --out demo-output/` doesn't need any flags or network access. |

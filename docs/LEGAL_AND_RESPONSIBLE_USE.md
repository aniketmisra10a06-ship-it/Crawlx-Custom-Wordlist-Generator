# Legal & responsible use

*This is general information, not legal advice. Laws differ by country and even by city.*

## Before you crawl anything

- [ ] You own the target site, or have explicit, documented authorisation to test it (a signed engagement
      letter / rules of engagement is standard practice for third-party penetration tests).
- [ ] You've checked the site's `robots.txt` and terms of service, and you're not using `--ignore-robots`
      without a specific reason covered by your authorisation.
- [ ] You understand local law on computer access and scraping (e.g. computer-misuse laws, the US Computer
      Fraud and Abuse Act, the EU/UK GDPR for any personal data you collect, website terms of service).
- [ ] The wordlist you produce will only be used against accounts/systems you're authorised to test.

## Handling the output

CrawlX's `people` extraction surfaces real names from public pages. Treat the resulting wordlist and report
like any other personal data you've collected: don't publish it, store it only as long as you need it for the
authorised engagement, and delete it afterwards.

## What CrawlX will not do

Bypass authentication, paywalls or CAPTCHAs; spoof a browser's identity to evade blocking; ignore robots.txt by
default; brute-force or spray credentials; or target an individual rather than an organisation's own public
site. Pull requests adding these will be declined (see `CONTRIBUTING.md`).

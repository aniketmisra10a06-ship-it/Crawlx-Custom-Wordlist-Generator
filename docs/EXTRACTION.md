# What gets extracted, and how

![frame](img/mutation.png)

## People

1. JSON-LD `Person` objects (weight 3).
2. Context cues — `by`, `author`, `posted by`, `CEO`, `founder`, `co-founder`, `director`, `manager`, `dr.`,
   `prof.` immediately followed by up to two capitalised words (weight 2).
3. `<meta name="author">` (weight 2).

Candidates are filtered through `_is_plausible_name`: 2–3 words, none of them a common sentence-initial/UI
word (`the`, `home`, a month or weekday name, etc.), each at least 2 characters.

## Products

1. JSON-LD `Product.name` (weight 3).
2. Headings on a page where the heading itself, or one of its first three paragraphs, contains a price/currency
   cue (`$`, `€`, `£`, `USD`, `price`, `buy now`, `add to cart`, `in stock`, `SKU`) — weight 2, skipped if the
   phrase exactly matches an already-found organisation name.

## Dates

Four regexes (ISO `YYYY-MM-DD`, slash `D/M/YYYY`, `Month D, YYYY`, `D Month YYYY`) plus
`article:published_time` / `article:modified_time` / `og:updated_time` meta tags. Bare four-digit years are
tallied separately in `Entities.years` and fed into the mutation engine's suffix list.

## Organisation name

JSON-LD `Organization`/`Corporation`/`LocalBusiness`/`WebSite.name` (weight 3), then `og:site_name` /
`application-name` / `twitter:site` meta tags (weight 2), then the tail of the `<title>` after a `-` or `|`
separator (weight 1).

## Terminology

Everything else: a frequency count of unigrams and bigrams across all crawled pages
(`extract/keywords.py::term_frequencies`), with a ~90-word built-in stopword list removed. All-caps tokens
(`API`, `SKU`) are kept in their original case as likely acronyms; everything else is lowercased before
counting. This is intentionally unclassified — it's where product codes, internal jargon and acronyms that
don't fit the other categories end up.

## Known false positives

Because the rules are intentionally generous, expect to sometimes see: a brand name duplicated between
"organisation" and "terminology", a product heading that includes a trailing common word, or a person's title
(e.g. "QA") swept in as part of a name when it directly follows a possessive. These are cheap false positives
by design — the wordlist's ranking and deduplication in `wordlist.py` absorb them.

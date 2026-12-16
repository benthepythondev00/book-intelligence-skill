---
name: book-intelligence
description: Search Open Library book metadata through the Open Library Book Intelligence Apify Actor and return structured JSON rows for works, authors, subjects and ISBN searches, with title, authors, first publish year, edition count, cover URLs, ebook access, languages and reader counts. Use for book lookups, ISBN-to-work resolution, author discovery, subject browsing, reading app catalogs and Open Library bibliographic exports.
---

# Open Library Book Intelligence

## What this skill does

Open Library Book Intelligence reads the public [Open Library API](https://openlibrary.org/developers/api) through the [Open Library Book Intelligence Apify Actor](https://apify.com/benthepythondev/book-intelligence) and returns structured JSON rows from the 20+ million book catalog behind the Internet Archive. One input selects a mode and filters, and each saved row is billed as one result.

Three modes return rows in live runs on 2026-12-16, and each mode has a different row schema:

| Mode | Returns | Row fields | Source endpoint |
| --- | --- | --- | --- |
| `search` (default) | Book works | 26 fields: `key`, `title`, `authors`, `author_keys`, `first_publish_year`, `edition_count`, `cover_url` and more | `https://openlibrary.org/search.json` |
| `by_subject` | Works in a subject | 9 fields: `key`, `title`, `authors`, `edition_count`, `first_publish_year`, `cover_id`, `cover_url`, `subject`, `scraped_at` | `https://openlibrary.org/subjects/{subject}.json` |
| `authors` | Author records | 9 fields: `key`, `name`, `alternate_names`, `birth_date`, `death_date`, `top_work`, `work_count`, `top_subjects`, `scraped_at` | `https://openlibrary.org/search/authors.json` |
| `by_isbn` | Fails for valid ISBNs | Run fails on the Open Library 302 redirect; use `search` with the ISBN instead | `https://openlibrary.org/isbn/{isbn}.json` |

Use this skill for book metadata lookups, ISBN-to-work resolution, author and subject discovery, reading app catalogs and bibliographic exports. Read the verified limits below before treating any run as a complete catalog. No Open Library API key exists to set.

## Output fields

Every row in `search` mode has 26 fields. The full field table, live samples for all three working modes and observed null behavior are in [references/output-fields.md](references/output-fields.md). `by_subject` and `authors` rows are much smaller than `search` rows, so check which mode you call before reading fields.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/book-intelligence-skill --skill book-intelligence -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/book-intelligence`

Only your Apify token is required. Open Library needs no key.

## Cost rule

The Actor charges `$0.001` per row saved to the dataset on the Apify Free plan (`$1.00` per 1,000 results) plus an Actor Start event at `$0.00005` per GB of memory (minimum one event). Paid plans pay less per row: `$0.0009` on Bronze, `$0.00085` on Silver and `$0.0008` on Gold, with start events of `$0.000045`, `$0.0000425` and `$0.00004`. The Store page displays `from $0.80 / 1,000 results`.

Only rows actually pushed are billed, not `maxResults` alone. At the 512 MB memory used by the bundled script, the start event is one event (`$0.00005` on Free), so the worst-case Free plan cap for one call is `maxResults * $0.001 + $0.00005`: `$0.00305` for 3 rows, `$0.01005` for 10, `$0.10005` for 100 and `$1.00005` for 1,000. The Actor's default run memory is 4096 MB, which charged 4 start events (`$0.0002` on Free) in a live run. Pass `maxTotalChargeUsd` in the synchronous endpoint URL query string and state the estimate before the first paid run. A run with zero rows still bills the start event.

## Verified limits and traps

These behaviors were checked live against the Actor, its runs and the Open Library API on 2026-12-16:

1. Empty input `{}` succeeds with zero rows. The schema has no default query (`prefill: "dune"` only pre-fills the Console form), so `mode: search` with no `query`, `title`, `author` or `subject` sends no search terms and Open Library returns `numFound: 0`. A `language` filter alone also returned zero rows. Pass at least one of `query`, `title`, `author` or `subject`.
2. Search mode omits 12 catalog fields in practice. The Actor never sends Open Library's `fields` parameter, and the default `search.json` response omits `subtitle`, `isbn`, `subject`, `publisher`, `publish_place`, `number_of_pages_median`, `ratings_average`, `ratings_count`, `want_to_read_count`, `currently_reading_count`, `already_read_count` and `ia_collection_s`. On `dune` rows those Actor fields came back `null` or `[]`. A direct probe with `fields=*` returned 10 of them for `Dune` (`isbn`, `subject`, `publisher`, `publish_place`, `number_of_pages_median` 605, `ratings_average` 4.3234673, `ratings_count` 473, `want_to_read_count` 3706, `currently_reading_count` 274, `already_read_count` 766); `subtitle` and `ia_collection_s` stayed null. The Actor has no `fields` input, so plan for empty values or read the work endpoint directly.
3. `by_isbn` fails for every valid ISBN tested. Open Library answers `GET /isbn/{isbn}.json` with HTTP 302 to `/books/{OL...}M.json` (8 of 8 valid ISBNs on 2026-12-16), and the Actor's HTTP client does not follow redirects, so the run fails with a 302 `httpx.HTTPStatusError` and sync HTTP 400 `run-failed`. An invalid ISBN such as `0000000000` returns 404 and the Actor pushes one error row `{"isbn": "0000000000", "error": "ISBN not found", "scraped_at": "..."}`. Use `mode: search` with the ISBN as `query`: `9780451524935` returned one `search` row for `1984` (`/works/OL1168083W`).
4. `search` paginates in pages of 100 and caps at 1,000. A run with `query: "dune"` and `maxResults: 105` returned 105 rows and charged 105 result events. `q=dune` reported `numFound: 48793` upstream. If a query has fewer matches than `maxResults`, the run returns only the available rows (`query: "9780451524935"` with `maxResults: 2` returned 1 row).
5. `by_subject` lowercases the subject and replaces spaces with underscores. `subject: "science_fiction"` with `maxResults: 60` returned 60 rows; the upstream subject endpoint returned 100 works when asked for `limit=100`. An unknown subject (`zzzznotasubjectxyz`) returned HTTP 200 with an empty `works` list and the Actor succeeded with zero rows. The `subject` field in each row echoes the value you sent.
6. `authors` defaults to `stephen king` when both `author` and `query` are missing, and `author` wins over `query`. `author: "stephen king"` with `maxResults: 3` returned Stephen King (`OL19981A`), another Stephen King (`OL7829294A`) and Anthony Stephen King (`OL529440A`). `alternate_names` is not truncated (59 entries on the first row), while `top_subjects` keeps the first 10. Upstream `search/authors.json` returned 92 total docs for `stephen king`.
7. The Apify platform validates input before a run starts. `mode: "bogus"` returns HTTP 400 `invalid-input` listing the four allowed values; `maxResults: 0` returns `Field input.maxResults must be >= 1`; `maxResults: 1001` returns `Field input.maxResults must be <= 1000`. No run starts and nothing is billed.
8. Search filters run server-side. `title: "dune"` returned 2 Dune rows, `author` and `subject` work alone, and `subject: "science_fiction"` plus `language: "eng"` returned 3 matching works. Query relevance order varies with Open Library; `q=dune` returned Dune, Dune Messiah and Children of Dune first.
9. Search rows truncate upstream lists: `isbn` to 5 values, `subjects` to 10, `publishers` to 5 and `publish_places` to 5. `cover_url` is built from `cover_i` as `https://covers.openlibrary.org/b/id/{cover_i}-M.jpg` and is null when no cover exists. Every row gets its own UTC `scraped_at` timestamp with a `+00:00` suffix.
10. Transient upstream statuses 429, 500, 502, 503 and 504 and transport errors are retried up to 5 attempts with 2, 4, 8 and 16 second backoff. Open Library asks clients to identify their app, cache responses and avoid using its API as a high-traffic backend; for bulk catalog work download the Open Library data dumps.

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/book-intelligence/scripts/query_book_intelligence.py \
  --query dune --max-results 3
```

Preview the exact request and cost cap without spending:

```bash
python3 skills/book-intelligence/scripts/query_book_intelligence.py \
  --query dune --max-results 3 --dry-run
```

Browse a subject or search authors:

```bash
python3 skills/book-intelligence/scripts/query_book_intelligence.py \
  --mode by_subject --subject science_fiction --max-results 3

python3 skills/book-intelligence/scripts/query_book_intelligence.py \
  --mode authors --author "stephen king" --max-results 3
```

Resolve an ISBN through search mode (do not use `--mode by_isbn`):

```bash
python3 skills/book-intelligence/scripts/query_book_intelligence.py \
  --query 9780451524935 --max-results 2
```

Useful flags: `--mode` (`search`, `by_subject`, `authors`), `--query`, `--title`, `--author`, `--subject`, `--language` (search mode), `--max-results` (1 to 1,000, default 3), `--contains`, `--year-min`, `--year-max`, `--sort` (`none`, `title`, `year`, `rating`), `--max-charge-usd`, `--timeout 300`, `--output rows.json`, `--token ...`. Local filters inspect only the rows returned by the paid call and do not fetch more rows.

## Actor inputs

The Actor reads eight optional keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Used in | Notes |
| --- | --- | --- | --- | --- |
| `mode` | string | `"search"` | all | `search`, `by_isbn`, `by_subject` or `authors`; `by_isbn` fails on valid ISBNs |
| `query` | string | none (prefill `"dune"`) | `search`, `authors` fallback | Search text; an ISBN works as a query |
| `title` | string | none | `search` | Filter by book title |
| `author` | string | none | `search`, `authors` | Search filter, or author query in `authors` mode |
| `subject` | string | none | `search`, `by_subject` | Search filter, or subject slug (Actor defaults `by_subject` to `science_fiction`) |
| `language` | string | none | `search` | Language code such as `eng`, `spa`, `fra`, `deu`; alone returns zero rows |
| `isbns` | array of strings | `[]` | `by_isbn` | Hyphens stripped; valid ISBNs fail on the 302 redirect |
| `maxResults` | integer | `100` | all | 1 to 1,000; schema prefill in Console is 10 |

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~book-intelligence/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.00305&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mode":"search","query":"dune","maxResults":3}'
```

The `maxTotalChargeUsd` cap goes in the URL query string, never in the JSON body. See [references/openlibrary-api.md](references/openlibrary-api.md) for the upstream endpoints, response shapes, field mapping, rights and usage guidelines.

## Workflow

1. Pick the mode that matches the fields you need: `search` for work discovery, `by_subject` for subject lists, `authors` for author records. For an ISBN, use `search` with the ISBN as `query`.
2. Decide how many rows you need. State the worst-case Free plan cost before the first paid run, and remember that `search` mode returns empty `isbn`, `subjects`, `publishers`, `publish_places`, page count, rating and reader-count fields.
3. Run with `--dry-run`, then run with the cap set.
4. Keep `key` (`/works/OL...W` in search and `by_subject`; `OL...A` in authors) for joins. Keep `cover_url`, `authors`, `first_publish_year` and `edition_count` for display. Treat empty `isbn` and `subjects` as expected in search rows on 2026-12-16, not as missing data in the catalog.
5. For monitoring, save an Apify Task with the same input and compare works by `key` across runs. Search result order follows Open Library relevance and can change between runs.
6. If a `by_isbn` run fails with a 302 redirect error, switch to `search` with the ISBN as `query`. If a search returns zero rows, check that you passed `query`, `title`, `author` or `subject`; a `language` filter alone returns zero.
7. When library, publishing or legal decisions depend on a record, verify it against Open Library directly and respect the Open Library usage guidelines and rights statement below.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, defaults, validation, modes, retries, truncation, failures, permissions and tiered cost caps.
- [references/output-fields.md](references/output-fields.md): all fields for the three working modes, live sample rows, observed counts and null behavior.
- [references/openlibrary-api.md](references/openlibrary-api.md): the Open Library endpoints, response shapes, mapped and dropped fields, the 302 redirect, rights and usage guidelines.
- [examples/input-default.json](examples/input-default.json): runnable search input.
- [examples/input-subject.json](examples/input-subject.json): runnable `by_subject` input.
- [examples/input-authors.json](examples/input-authors.json): runnable `authors` input.
- [examples/input-isbn-search.json](examples/input-isbn-search.json): ISBN resolved through search mode.
- [examples/real-sample-output.json](examples/real-sample-output.json): first row returned by the live `dune` search run on 2026-12-16.
- [examples/real-sample-subject-output.json](examples/real-sample-subject-output.json): first row returned by the live `science_fiction` subject run.
- [examples/real-sample-author-output.json](examples/real-sample-author-output.json): first row returned by the live `stephen king` author run.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [Open Library Book Intelligence on Apify](https://apify.com/benthepythondev/book-intelligence). Related Apify Actors: [Open Library Intelligence](https://apify.com/benthepythondev/openlibrary-book-intelligence), [Openlibrary Authors Scraper](https://apify.com/benthepythondev/openlibrary-authors-scraper), [Gutendex Books Scraper](https://apify.com/benthepythondev/gutendex-books-scraper), [Gutendex Books List2 Scraper](https://apify.com/benthepythondev/gutendex-books-list2-scraper), [Crossref Scraper](https://apify.com/benthepythondev/crossref-papers-scraper).

Open Library is an initiative of the Internet Archive. The Internet Archive does not assert any new copyright or other proprietary rights over material in the Open Library database; existing rights may apply on some contributions and in some jurisdictions. See the [Open Library licensing statement](https://openlibrary.org/developers/licensing), [API documentation](https://openlibrary.org/developers/api) and [usage guidelines](https://openlibrary.org/developers/api#usage). This skill package is an independent wrapper maintained by `benthepythondev`, not an Internet Archive product.

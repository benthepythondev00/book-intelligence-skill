# Open Library Book Intelligence: Agent Skill (SKILL.md) for coding agents

Open Library Book Intelligence is an Apify Actor that reads the public Open Library API and returns structured JSON rows for book works, subject listings and author records. This repository packages it as a portable agent skill (`skills/book-intelligence/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can search the 20+ million title Open Library catalog without writing an HTTP client for the Open Library API.

The skill teaches an agent when to use the Actor, which input keys it reads, what each paid run costs and how to cap it, and which behaviors were verified against live runs and the Open Library API on 2026-12-16. The bundled Python script uses only the standard library, validates inputs, prints the exact request and charge cap with `--dry-run`, calls the Apify REST API, applies local filters and sorting, and can write rows to a file.

## Install

```bash
npx skills add benthepythondev00/book-intelligence-skill --skill book-intelligence -y
```

Requires an Apify API token in `APIFY_TOKEN` (or the Apify CLI sign-in) for live runs. A dry run needs no token and no Open Library key exists to set.

## Quick start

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

Resolve an ISBN through search mode instead of the broken `by_isbn` mode:

```bash
python3 skills/book-intelligence/scripts/query_book_intelligence.py \
  --query 9780451524935 --max-results 2
```

The Actor is billed at `$0.001` per row saved plus a `$0.00005` Actor Start event per GB of memory on the Apify Free plan at 512 MB (`$1.00` per 1,000 results; paid plans go lower, down to `$0.0008` per row on Gold). The Store page displays `from $0.80 / 1,000 results`. The worst-case Free plan cap for a call at 512 MB is `maxResults * $0.001 + $0.00005`: `$0.00305` for 3 rows, `$0.01005` for 10, `$0.10005` for 100 and `$1.00005` for 1,000. State the estimate before the first paid run and keep the `maxTotalChargeUsd` cap. A failed or empty run still bills the start event.

## What is inside

| File | Contents |
| --- | --- |
| [skills/book-intelligence/SKILL.md](skills/book-intelligence/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`) and progressive disclosure to references. |
| [skills/book-intelligence/scripts/query_book_intelligence.py](skills/book-intelligence/scripts/query_book_intelligence.py) | Standard-library CLI: validates mode and limits, estimates cost, enforces a charge cap, calls the Apify REST API and applies local filters and sorting. |
| [skills/book-intelligence/references/actor-inputs.md](skills/book-intelligence/references/actor-inputs.md) | Actor input keys, platform validation, mode behavior, retries, truncation, failures, permissions and tiered cost caps. |
| [skills/book-intelligence/references/output-fields.md](skills/book-intelligence/references/output-fields.md) | Every field per mode with its upstream path, live sample rows, observed counts and null behavior. |
| [skills/book-intelligence/references/openlibrary-api.md](skills/book-intelligence/references/openlibrary-api.md) | The Open Library endpoints, response shapes, mapped fields, the 302 redirect, rights and usage guidelines, and dated live probes. |
| [skills/book-intelligence/examples/input-default.json](skills/book-intelligence/examples/input-default.json) | Runnable Actor input (`{"mode":"search","query":"dune","maxResults":3}`). |
| [skills/book-intelligence/examples/input-subject.json](skills/book-intelligence/examples/input-subject.json) | Runnable `by_subject` Actor input. |
| [skills/book-intelligence/examples/input-authors.json](skills/book-intelligence/examples/input-authors.json) | Runnable `authors` Actor input. |
| [skills/book-intelligence/examples/input-isbn-search.json](skills/book-intelligence/examples/input-isbn-search.json) | ISBN looked up through search mode. |
| [skills/book-intelligence/examples/real-sample-output.json](skills/book-intelligence/examples/real-sample-output.json) | First row returned by a live `dune` search run on 2026-12-16. |
| [skills/book-intelligence/examples/real-sample-subject-output.json](skills/book-intelligence/examples/real-sample-subject-output.json) | First row returned by a live `science_fiction` subject run. |
| [skills/book-intelligence/examples/real-sample-author-output.json](skills/book-intelligence/examples/real-sample-author-output.json) | First row returned by a live `stephen king` author run. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Actor API, including tiered prices, and fails on drift with `--check`. |
| [scripts/make_sample.py](scripts/make_sample.py) | Rebuilds or checks the search sample row from the public Open Library search endpoint with the Actor field mapping. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, prose hygiene, documented limits, script validation, cost caps, local filters, dry-run CLI, snapshot consistency, sample rows and prohibited links. |

## Data source and limits

The Actor calls Open Library endpoints for search (`https://openlibrary.org/search.json`), subjects (`https://openlibrary.org/subjects/{subject}.json`), authors (`https://openlibrary.org/search/authors.json`) and ISBN lookup (`https://openlibrary.org/isbn/{isbn}.json`). No Open Library API key is required. The Actor runs with limited permissions and only pushes dataset rows.

Behaviors worth knowing before you rely on a result:

- **Three working modes have different schemas.** `search` returns 26 fields per work, `by_subject` returns 9 fields per work and `authors` returns 9 fields per author. Check the mode before reading a field.
- **Search mode omits 12 catalog fields in practice.** The Actor does not send Open Library's `fields` parameter, so Open Library's default search response leaves `subtitle`, `isbn`, `subjects`, `publishers`, `publish_places`, `number_of_pages_median`, `ratings_average`, `ratings_count`, `want_to_read_count`, `currently_reading_count`, `already_read_count` and `ia_collection` empty (`[]` or `null`) on observed rows. A direct probe with `fields=*` returned 10 of them for `Dune`; `subtitle` and `ia_collection_s` stayed null.
- **`by_isbn` fails for valid ISBNs.** Open Library answers `/isbn/{isbn}.json` with HTTP 302 to `/books/{OL...}M.json` (8 of 8 valid ISBNs tested), and the Actor's HTTP client does not follow redirects, so the run fails with a `302 Found` `httpx.HTTPStatusError` and sync HTTP 400 `run-failed`. Invalid ISBNs such as `0000000000` return 404 and produce one error row `{"isbn": "0000000000", "error": "ISBN not found", "scraped_at": "..."}`. Use `search` mode with the ISBN as `query`: `9780451524935` returned one row for `1984`.
- **Empty input returns zero rows and succeeds.** `{}` runs `mode: search` with no query and Open Library answers `numFound: 0`. A `language` filter alone also returned zero rows. Pass `query`, `title`, `author` or `subject`.
- **`search` paginates in pages of 100 and caps at 1,000.** `query: "dune"` with `maxResults: 105` returned 105 rows; upstream `q=dune` reported `numFound: 48793`. Queries with fewer matches return only what exists.
- **`by_subject` defaults to `science_fiction` and accepts up to the requested limit.** `subject: "science_fiction"` with `maxResults: 60` returned 60 rows; an unknown subject returned HTTP 200 with an empty `works` list and the Actor succeeded with zero rows.
- **`authors` defaults to `stephen king` and returns untruncated `alternate_names`.** `author: "stephen king"` with `maxResults: 3` returned three authors; the first row had 59 alternate names while `top_subjects` was capped at 10.
- **Platform validation runs before the Actor.** `mode: "bogus"`, `maxResults: 0` and `maxResults: 1001` return HTTP 400 `invalid-input` and no run starts.
- **Memory changes the start charge.** At 512 MB the Actor charges one start event; the default 4096 MB run memory charged four start events (`$0.0002` on Free).

## Rights and attribution

Open Library is an initiative of the Internet Archive. The Internet Archive does not assert any new copyright or other proprietary rights over material in the Open Library database, and notes that existing rights issues may apply on some contributions and in some jurisdictions. Read the [Open Library licensing statement](https://openlibrary.org/developers/licensing), [API documentation](https://openlibrary.org/developers/api) and [usage guidelines](https://openlibrary.org/developers/api#usage). Open Library asks API clients to identify their application, cache responses and use the free data dumps for bulk work rather than treating the API as a high-traffic commercial backend.

The skill package is an independent wrapper maintained by `benthepythondev`, not an Internet Archive product. Preserve attribution and review the Open Library terms before redistributing bulk rows. Bibliographic metadata is not legal, publishing or library advice; verify consequential decisions against the authoritative source.

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
python3 scripts/make_sample.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Actor API and confirms the committed metadata still matches the live Actor. `make_sample.py --check` calls the public Open Library search endpoint and confirms the search sample row still matches the first `dune` work.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing, or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/book-intelligence
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/book-intelligence
- Markdown twin: https://apify.com/benthepythondev/book-intelligence.md

Related Apify Actors: [Open Library Intelligence](https://apify.com/benthepythondev/openlibrary-book-intelligence), [Openlibrary Authors Scraper](https://apify.com/benthepythondev/openlibrary-authors-scraper), [Gutendex Books Scraper](https://apify.com/benthepythondev/gutendex-books-scraper), [Gutendex Books List2 Scraper](https://apify.com/benthepythondev/gutendex-books-list2-scraper), [Crossref Scraper](https://apify.com/benthepythondev/crossref-papers-scraper).

## License

MIT for the skill package and scripts. Open Library metadata remains subject to the Internet Archive Open Library licensing statement linked above.

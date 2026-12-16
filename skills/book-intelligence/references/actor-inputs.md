# Actor inputs and run behavior

Actor: `benthepythondev/book-intelligence` (Actor ID `OSsa1S3URuVUxJln4`, public, not deprecated, build 1.0.13 tested on 2026-12-16).

## Input schema

| Key | Type | Required | Default | Bounds | Purpose |
| --- | --- | --- | --- | --- | --- |
| `mode` | string | no | `"search"` | `search`, `by_isbn`, `by_subject`, `authors` | Selects the Open Library endpoint |
| `query` | string | no | none (Console prefill `"dune"`) | non-empty when supplied | Search text for `search`; fallback author query for `authors` when `author` is missing |
| `title` | string | no | none | non-empty when supplied | Title filter for `search` |
| `author` | string | no | none | non-empty when supplied | Author filter for `search`; author query for `authors` |
| `subject` | string | no | none (code default `science_fiction` in `by_subject`) | non-empty when supplied | Subject filter for `search`; subject slug for `by_subject` |
| `language` | string | no | none | non-empty when supplied | Language code filter for `search`, such as `eng`, `spa`, `fra` or `deu` |
| `isbns` | array of strings | no | `[]` | ISBN-10 or ISBN-13 strings | ISBNs for `by_isbn`; hyphens are stripped before the request |
| `maxResults` | integer | no | `100` | 1 to 1,000 | Maximum rows pushed across the run (Console prefill `10`) |

The schema declares no required fields. The Console prefill `"dune"` applies only when the Console form submits it; a direct API call with `{}` sends no `query` and returns zero rows.

## Platform validation observed live on 2026-12-16

| Input | Result |
| --- | --- |
| `{}` | HTTP 201, 0 rows, SUCCEEDED, charged 1 start event and 0 result events |
| `{"mode":"search","query":"dune","maxResults":3}` | HTTP 201, 3 rows, SUCCEEDED, charged 1 start event and 3 result events |
| `{"mode":"search","maxResults":100}` | HTTP 201, 0 rows, SUCCEEDED |
| `{"mode":"search","language":"eng","maxResults":2}` (upstream probe) | Open Library returns `numFound: 0`; the Actor returns 0 rows |
| `{"mode":"search","title":"dune","maxResults":2}` | HTTP 201, 2 rows (`Dune`, `Dune Messiah`) |
| `{"mode":"search","subject":"science_fiction","language":"eng","maxResults":3}` | HTTP 201, 3 rows (`Death's End`, `The Invisible Man`, `The Caves of Steel`) |
| `{"mode":"search","query":"9780451524935","maxResults":2}` | HTTP 201, 1 row (`1984`, `/works/OL1168083W`) |
| `{"mode":"by_subject","subject":"science_fiction","maxResults":3}` | HTTP 201, 3 rows |
| `{"mode":"by_subject","subject":"zzzznotasubjectxyz","maxResults":3}` | HTTP 201, 0 rows, SUCCEEDED |
| `{"mode":"authors","author":"stephen king","maxResults":3}` | HTTP 201, 3 author rows |
| `{"mode":"authors","maxResults":2}` | HTTP 201, 2 rows, falls back to `stephen king` |
| `{"mode":"by_isbn","isbns":["9780451524935"]}` | HTTP 400 `run-failed`, run FAILED on the 302 redirect, charged 1 start event and 0 results |
| `{"mode":"by_isbn","isbns":["0000000000"]}` | HTTP 201, 1 row `{"isbn":"0000000000","error":"ISBN not found","scraped_at":"..."}` |
| `{"mode":"by_isbn"}` | HTTP 201, 0 rows, SUCCEEDED |
| `{"mode":"bogus","query":"dune","maxResults":2}` | HTTP 400 `invalid-input`: `Field input.mode must be equal to one of the allowed values: "search", "by_isbn", "by_subject", "authors"`, no run started |
| `{"mode":"search","query":"dune","maxResults":0}` | HTTP 400 `invalid-input`: `Field input.maxResults must be >= 1`, no run started |
| `{"mode":"search","query":"dune","maxResults":1001}` | HTTP 400 `invalid-input`: `Field input.maxResults must be <= 1000`, no run started |

## Mode request construction

### search

`GET https://openlibrary.org/search.json` with query parameters `limit`, `offset` and any supplied `q`, `title`, `author`, `subject` and `language`. The Actor requests no `fields` parameter, so Open Library's default field set applies. The Actor loops:

1. Start at `offset=0`; request `limit=min(100, maxResults - results_count)`.
2. Push each `docs[]` item formatted by the search mapping until `maxResults` is reached or `docs` is empty.
3. Stop when `offset + 100 >= numFound`; otherwise add 100 to `offset` and sleep 0.3 seconds.

The local variable `search_query` (fallback `"fiction"`) is only written to the log; it is never sent as `q`. A search with no `query`, `title`, `author` or `subject` therefore sends only `limit` and `offset` and returns zero rows.

### by_subject

`GET https://openlibrary.org/subjects/{subject}.json?limit={maxResults}` where `subject` is lowercased and spaces become underscores. Empty or missing `subject` defaults to `science_fiction`. The Actor pushes `data.works[:maxResults]`. An unknown subject returns HTTP 200 with an empty `works` array and the run succeeds with zero rows.

### authors

`GET https://openlibrary.org/search/authors.json?q={author_query}&limit={maxResults}` where `author_query = author or query or "stephen king"`. The Actor pushes `data.docs[:maxResults]`, each mapped to 9 author fields.

### by_isbn

For each ISBN, hyphens are stripped and the Actor calls `GET https://openlibrary.org/isbn/{isbn}.json` with 0.3 second spacing. A 404 produces one error row `{"isbn": ..., "error": "ISBN not found", "scraped_at": ...}`. A valid ISBN returns HTTP 302 to `/books/{OL...}M.json`; the HTTP client does not follow redirects and `raise_for_status()` fails the whole run with a `302 Found` `httpx.HTTPStatusError`. Because a 302 aborts the run, even a list of mixed valid and invalid ISBNs fails on the first valid one.

## Retries and failures

The Actor retries upstream requests up to 5 attempts with 2, 4, 8 and 16 second backoff for statuses 429, 500, 502, 503 and 504 and for transport and timeout errors. Other non-success statuses stop immediately. `maxResults: 1000` is the schema cap; the Actor does not paginate beyond 1,000 rows even when `numFound` is larger.

## Permissions and runtime defaults

- Permissions: limited (`actorPermissionLevel: LIMITED_PERMISSIONS`); the code only pushes dataset rows.
- Default run options: build `latest`, memory 4096 MB, timeout 3600 seconds.
- The bundled CLI pins `memory=512`, `timeout=300` and sends `maxTotalChargeUsd` in the synchronous endpoint URL query string.
- Memory affects the start charge: 512 MB charged 1 `apify-actor-start` event; the 4096 MB default charged 4 start events.

## Tiered pay-per-event pricing

Pricing metadata observed on the public Actor API on 2026-12-16 (pricing change started 2026-08-02):

| Event | Free | Bronze | Silver | Gold |
| --- | --- | --- | --- | --- |
| `apify-actor-start` (per GB, minimum 1) | `$0.00005` | `$0.000045` | `$0.0000425` | `$0.00004` |
| `apify-default-dataset-item` (per row saved) | `$0.001` | `$0.0009` | `$0.00085` | `$0.0008` |

Per 1,000 results that is `$1.00` on Free, `$0.90` on Bronze, `$0.85` on Silver and `$0.80` on Gold. The public Actor API listed these four tiers on 2026-12-16, and the Store page markdown twin displayed `from $0.80 / 1,000 results`.

Worst-case Free plan caps for one call at 512 MB (`maxResults * $0.001 + $0.00005`):

| `maxResults` | Worst-case cap |
| --- | --- |
| 3 | `$0.00305` |
| 10 | `$0.01005` |
| 100 | `$0.10005` |
| 1,000 | `$1.00005` |

Only rows pushed are billed. A `dune` run with `maxResults: 105` pushed 105 rows and recorded 1 start event plus 105 result events. A `dune` run at default 4096 MB with `maxResults: 1` recorded 4 start events and 1 result event. Empty and failed runs recorded 1 start event and 0 result events.

Pass `maxTotalChargeUsd` in the synchronous endpoint URL query string, never in the JSON body:

```text
POST https://api.apify.com/v2/acts/benthepythondev~book-intelligence/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.00305&memory=512
```

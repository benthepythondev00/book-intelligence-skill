# Output fields and live samples

Every row is one item in the default Apify dataset. The three working modes return different schemas, so read the section for the mode you call.

## search mode: 26 fields

| Field | Type | Upstream path | Notes |
| --- | --- | --- | --- |
| `key` | string | `key` | Work key such as `/works/OL893414W` |
| `title` | string | `title` | Work title |
| `subtitle` | string or null | `subtitle` | `null` on all observed search rows because Open Library omitted the key |
| `authors` | array of strings | `author_name` | Author display names |
| `author_keys` | array of strings | `author_key` | Author OLIDs such as `OL79034A` |
| `first_publish_year` | integer or null | `first_publish_year` | First publication year |
| `edition_count` | integer | `edition_count` | Defaults to 0 when upstream omits it |
| `ebook_access` | string or null | `ebook_access` | Observed values include `borrowable`, `printdisabled` and `public` |
| `has_fulltext` | boolean | `has_fulltext` | Defaults to `false` when upstream omits it |
| `cover_id` | integer or null | `cover_i` | Cover identifier |
| `cover_url` | string or null | built from `cover_i` | `https://covers.openlibrary.org/b/id/{cover_id}-M.jpg`, or `null` without a cover |
| `isbn` | array of strings | `isbn` | First 5 values; `[]` on observed search rows because upstream omitted the key |
| `languages` | array of strings | `language` | Language codes such as `eng`, `ger`, `fre`; not truncated |
| `subjects` | array of strings | `subject` | First 10 values; `[]` on observed search rows because upstream omitted the key |
| `publishers` | array of strings | `publisher` | First 5 values; `[]` on observed search rows because upstream omitted the key |
| `publish_places` | array of strings | `publish_place` | First 5 values; `[]` on observed search rows because upstream omitted the key |
| `number_of_pages_median` | integer or null | `number_of_pages_median` | `null` on observed search rows because upstream omitted the key |
| `ratings_average` | number or null | `ratings_average` | `null` on observed search rows because upstream omitted the key |
| `ratings_count` | integer or null | `ratings_count` | `null` on observed search rows because upstream omitted the key |
| `want_to_read_count` | integer or null | `want_to_read_count` | `null` on observed search rows because upstream omitted the key |
| `currently_reading_count` | integer or null | `currently_reading_count` | `null` on observed search rows because upstream omitted the key |
| `already_read_count` | integer or null | `already_read_count` | `null` on observed search rows because upstream omitted the key |
| `ia_collection` | string or null | `ia_collection_s` | `null` on observed rows, including a `fields=*` probe for `Dune` |
| `lending_edition` | string or null | `lending_edition_s` | Lending edition OLID such as `OL10630547M` |
| `public_scan` | boolean | `public_scan_b` | Defaults to `false` when upstream omits it |
| `scraped_at` | string | added | UTC ISO 8601 timestamp with `+00:00`, written per row |

### Live search sample row

First row of the live `dune` search run on 2026-12-16 (run `IvIpMuihg04YmrST6`, input `{"mode":"search","query":"dune","maxResults":3}`, charged 1 start event plus 3 result events):

```json
{
  "key": "/works/OL893414W",
  "title": "Dune",
  "subtitle": null,
  "authors": ["Frank Herbert"],
  "author_keys": ["OL79034A"],
  "first_publish_year": 1965,
  "edition_count": 155,
  "ebook_access": "borrowable",
  "has_fulltext": true,
  "cover_id": 11481354,
  "cover_url": "https://covers.openlibrary.org/b/id/11481354-M.jpg",
  "isbn": [],
  "languages": ["heb", "rum", "tur", "fre", "spa", "ger", "ita", "dut", "gre", "eng", "por", "rus", "ukr", "pol"],
  "subjects": [],
  "publishers": [],
  "publish_places": [],
  "number_of_pages_median": null,
  "ratings_average": null,
  "ratings_count": null,
  "want_to_read_count": null,
  "currently_reading_count": null,
  "already_read_count": null,
  "ia_collection": null,
  "lending_edition": "OL10630547M",
  "public_scan": false,
  "scraped_at": "2026-12-16T20:02:10.875368+00:00"
}
```

### What a `fields=*` probe showed

The Actor does not send Open Library's `fields` parameter, so the default search response omits 12 of the 26 fields. A direct probe of `https://openlibrary.org/search.json?q=dune&limit=1&fields=*` on 2026-12-16 returned these values for the same `Dune` work:

| Field | Default search response (Actor rows) | `fields=*` probe |
| --- | --- | --- |
| `isbn` | `[]` | `["9780441005901", "9780450011849", ...]` |
| `subjects` (`subject`) | `[]` | `["Dune (Imaginary place)", "Fiction", ...]` |
| `publishers` (`publisher`) | `[]` | `["Brand: Books on Tape, Inc.", "Aleph", ...]` |
| `publish_places` (`publish_place`) | `[]` | `["NewYork", "Ciudad Autonoma de Buenos Aires, Argentina", ...]` |
| `number_of_pages_median` | `null` | `605` |
| `ratings_average` | `null` | `4.3234673` |
| `ratings_count` | `null` | `473` |
| `want_to_read_count` | `null` | `3706` |
| `currently_reading_count` | `null` | `274` |
| `already_read_count` | `null` | `766` |
| `subtitle` | `null` | `null` |
| `ia_collection` (`ia_collection_s`) | `null` | `null` |

## by_subject mode: 9 fields

| Field | Type | Upstream path | Notes |
| --- | --- | --- | --- |
| `key` | string | `works[].key` | Work key such as `/works/OL138052W` |
| `title` | string | `works[].title` | Work title |
| `authors` | array of strings | `works[].authors[].name` | Author names |
| `edition_count` | integer | `works[].edition_count` | Number of editions |
| `first_publish_year` | integer | `works[].first_publish_year` | First publication year |
| `cover_id` | integer or null | `works[].cover_id` | Cover identifier |
| `cover_url` | string or null | built from `cover_id` | `https://covers.openlibrary.org/b/id/{cover_id}-M.jpg` |
| `subject` | string | added | Echoes the `subject` input |
| `scraped_at` | string | added | UTC ISO 8601 timestamp with `+00:00` |

Live sample (run `V9BuE7pAvXTgFEaoJ`, input `{"mode":"by_subject","subject":"science_fiction","maxResults":3}`):

```json
{
  "key": "/works/OL138052W",
  "title": "Alice's Adventures in Wonderland",
  "authors": ["Lewis Carroll"],
  "edition_count": 3564,
  "first_publish_year": 1865,
  "cover_id": 10527843,
  "cover_url": "https://covers.openlibrary.org/b/id/10527843-M.jpg",
  "subject": "science_fiction",
  "scraped_at": "2026-12-16T20:02:29.655620+00:00"
}
```

A run with `maxResults: 60` returned 60 rows in run `9xqwMiQv0ZVMfKJ4b`. An unknown subject returned zero rows and SUCCEEDED in run `tn74qOrdUl3haJ35K`.

## authors mode: 9 fields

| Field | Type | Upstream path | Notes |
| --- | --- | --- | --- |
| `key` | string | `docs[].key` | Author OLID such as `OL19981A` |
| `name` | string | `docs[].name` | Author name |
| `alternate_names` | array of strings | `docs[].alternate_names` | Not truncated (59 entries on the first `stephen king` row) |
| `birth_date` | string or null | `docs[].birth_date` | Free-text date such as `21 September 1947` |
| `death_date` | string or null | `docs[].death_date` | Free-text date or `null` |
| `top_work` | string or null | `docs[].top_work` | Best-known work such as `Carrie` |
| `work_count` | integer or null | `docs[].work_count` | Works attributed to the author |
| `top_subjects` | array of strings | `docs[].top_subjects` | First 10 values |
| `scraped_at` | string | added | UTC ISO 8601 timestamp with `+00:00` |

Live sample (run `W6UAyobiRM1hLlcGb`, input `{"mode":"authors","author":"stephen king","maxResults":3}`):

```json
{
  "key": "OL19981A",
  "name": "Stephen King",
  "alternate_names": ["Stephen king", "Stephen KING", "..."],
  "birth_date": "21 September 1947",
  "death_date": null,
  "top_work": "Carrie",
  "work_count": 669,
  "top_subjects": ["Fiction", "Fiction, horror", "Maine", "Horror tales", "American Horror tales", "horror", "Horror", "fiction", "American literature", "Horror fiction"],
  "scraped_at": "2026-12-16T20:02:34.871337+00:00"
}
```

The ellipsis above stands for the 56 further strings present in `real-sample-author-output.json`, which holds the full live row. The three rows returned for `stephen king` were `Stephen King` (`OL19981A`), `Stephen King` (`OL7829294A`) and `Anthony Stephen King` (`OL529440A`). Empty author input (`{"mode":"authors","maxResults":2}`) returned 2 rows by falling back to `stephen king`.

## by_isbn error row and failure

- A valid ISBN fails the run with sync HTTP 400 `run-failed` and a log line `HTTP error: Redirect response '302 Found' for url 'https://openlibrary.org/isbn/9780451524935.json'` (run `eZOcA3FdKRClRYuhr`, 0 rows, 1 start event charged).
- An invalid ISBN succeeds with one error row (run `MolX4Hv0fLl8i72jm`, 1 result event charged):

```json
{
  "isbn": "0000000000",
  "error": "ISBN not found",
  "scraped_at": "2026-12-16T20:03:12.592082+00:00"
}
```

- A valid ISBN searched through `search` mode returned one work row: query `9780451524935`, `maxResults: 2`, run `bs2Y77geUEjngHhPp`, row `/works/OL1168083W`, title `1984`, first publish year 1949, edition count 736.

## Observed counts on 2026-12-16

| Input | Rows | Notes |
| --- | --- | --- |
| `{"mode":"search","query":"dune","maxResults":3}` | 3 | `Dune`, `Dune Messiah`, `Children of Dune` |
| `{"mode":"search","query":"dune","maxResults":105}` | 105 | Paginated over 2 upstream requests |
| `{"mode":"search","title":"dune","maxResults":2}` | 2 | `Dune`, `Dune Messiah` |
| `{"mode":"search","subject":"science_fiction","language":"eng","maxResults":3}` | 3 | Server-side filters applied |
| `{"mode":"search","query":"9780451524935","maxResults":2}` | 1 | ISBN resolved to a work |
| `{"mode":"search","maxResults":100}` (empty input) | 0 | SUCCEEDED |
| `{"mode":"by_subject","subject":"science_fiction","maxResults":3}` | 3 | `Alice's Adventures in Wonderland`, `Frankenstein`, `The Wonderful Wizard of Oz` |
| `{"mode":"by_subject","subject":"science_fiction","maxResults":60}` | 60 | Requested limit honoured |
| `{"mode":"by_subject","subject":"zzzznotasubjectxyz","maxResults":3}` | 0 | SUCCEEDED |
| `{"mode":"authors","author":"stephen king","maxResults":3}` | 3 | First row has 59 alternate names |
| `{"mode":"authors","maxResults":2}` | 2 | Default `stephen king` |
| `{"mode":"by_isbn","isbns":["0000000000"]}` | 1 | Error row |
| `{"mode":"by_isbn","isbns":["9780451524935"]}` | 0 | FAILED on 302 |

Nulls and quirks:

- `scraped_at` is a per-row UTC timestamp with a `+00:00` suffix.
- `search` mode truncates `isbn` to 5, `subjects` to 10, `publishers` to 5 and `publish_places` to 5.
- `by_subject` rows add a local `subject` field that echoes your input after lowercasing and space-to-underscore conversion.
- `authors` rows have no `bio`, `wikipedia`, `photo_ids` or `photo_url`, even though a helper in the Actor source defines them; only the 9 fields listed above are pushed.
- `key` formats: `/works/OL...W` in `search` and `by_subject`; `OL...A` in `authors`.

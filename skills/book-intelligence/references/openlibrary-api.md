# Open Library API notes

## Endpoints used by the Actor

```text
GET https://openlibrary.org/search.json?q={query}&title={title}&author={author}&subject={subject}&language={language}&limit={n}&offset={offset}
GET https://openlibrary.org/subjects/{subject}.json?limit={n}
GET https://openlibrary.org/search/authors.json?q={query}&limit={n}
GET https://openlibrary.org/isbn/{isbn}.json
```

No Open Library API key is required. The Actor sends `User-Agent: BookIntelligence/1.0` and `Accept: application/json`; it does not use a browser, proxy or login. Open Library asks API clients to identify their application with a User-Agent that carries a contact email and to cache responses.

## Search API (`search.json`)

The [Search API documentation](https://openlibrary.org/dev/docs/api/search) describes `q`, `fields`, `sort`, `lang`, `offset`, `limit`, `title`, `author`, `subject` and `language`. By default the endpoint returns works rather than editions.

Observed response shape for `https://openlibrary.org/search.json?q=dune&limit=3` on 2026-12-16:

```json
{
  "numFound": 48793,
  "start": 0,
  "numFoundExact": true,
  "docs": [
    {
      "key": "/works/OL893414W",
      "title": "Dune",
      "author_name": ["Frank Herbert"],
      "author_key": ["OL79034A"],
      "first_publish_year": 1965,
      "edition_count": 155,
      "ebook_access": "borrowable",
      "has_fulltext": true,
      "cover_i": 11481354,
      "language": ["heb", "rum", "tur", "fre", "spa", "ger", "ita", "dut", "gre", "eng", "por", "rus", "ukr", "pol"],
      "lending_edition_s": "OL10630547M",
      "public_scan_b": false
    }
  ]
}
```

The Python `docs[].keys()` observed for `q=dune&limit=1` were 21 keys: `author_key`, `author_name`, `cover_edition_key`, `cover_height`, `cover_i`, `cover_width`, `ebook_access`, `edition_count`, `first_publish_year`, `has_fulltext`, `ia`, `ia_collection`, `key`, `language`, `lending_edition_s`, `lending_identifier_s`, `public_scan_b`, `series_key`, `series_name`, `series_position`, `title`.

The Actor does not send a `fields` parameter, so it receives only that default subset. Consequently its `isbn`, `subjects`, `publishers`, `publish_places`, `number_of_pages_median`, `ratings_average`, `ratings_count`, `want_to_read_count`, `currently_reading_count`, `already_read_count`, `subtitle` and `ia_collection` fields are empty or null on observed search rows. The same request with `&fields=*` returned 114 keys and populated 10 of the 12 missing fields for `Dune`; `subtitle` and `ia_collection_s` remained null.

Search field mapping in `format_book_search_result`:

| Actor field | Upstream key | Transformation |
| --- | --- | --- |
| `key` | `key` | Copied as string |
| `title` | `title` | Copied |
| `subtitle` | `subtitle` | Copied; null when absent |
| `authors` | `author_name` | Default `[]` |
| `author_keys` | `author_key` | Default `[]` |
| `first_publish_year` | `first_publish_year` | Copied |
| `edition_count` | `edition_count` | Default `0` |
| `ebook_access` | `ebook_access` | Copied |
| `has_fulltext` | `has_fulltext` | Default `false` |
| `cover_id` | `cover_i` | Copied |
| `cover_url` | built from `cover_i` | `https://covers.openlibrary.org/b/id/{cover_i}-M.jpg` or `null` |
| `isbn` | `isbn` | First 5 values, default `[]` |
| `languages` | `language` | Default `[]` |
| `subjects` | `subject` | First 10 values, default `[]` |
| `publishers` | `publisher` | First 5 values, default `[]` |
| `publish_places` | `publish_place` | First 5 values, default `[]` |
| `number_of_pages_median` | `number_of_pages_median` | Copied |
| `ratings_average` | `ratings_average` | Copied |
| `ratings_count` | `ratings_count` | Copied |
| `want_to_read_count` | `want_to_read_count` | Copied |
| `currently_reading_count` | `currently_reading_count` | Copied |
| `already_read_count` | `already_read_count` | Copied |
| `ia_collection` | `ia_collection_s` | Copied |
| `lending_edition` | `lending_edition_s` | Copied |
| `public_scan` | `public_scan_b` | Default `false` |
| `scraped_at` | none | UTC ISO 8601 timestamp per row |

Upstream fields present in `fields=*` but not mapped by the Actor include `cover_edition_key`, `cover_height`, `cover_width`, `ia`, `lending_identifier_s`, `series_key`, `series_name`, `series_position` and the edition sub-object.

## Subject API (`subjects/{subject}.json`)

`https://openlibrary.org/subjects/science_fiction.json?limit=100` returned `works` with 100 items and `work_count: 21348` on 2026-12-16. An unknown subject such as `https://openlibrary.org/subjects/zzzznotasubjectxyz.json?limit=3` returned HTTP 200 with `works: []` and `work_count: 0`. The Actor lowercases the subject, replaces spaces with underscores, pushes `works[:maxResults]` and maps only `key`, `title`, `authors[].name`, `edition_count`, `first_publish_year`, `cover_id` plus a constructed `cover_url`, echoed `subject` and `scraped_at`.

## Authors API (`search/authors.json`)

`https://openlibrary.org/search/authors.json?q=stephen%20king&limit=100` returned `numFound: 92` and 92 docs on 2026-12-16. Each doc carries `key`, `name`, `alternate_names`, `birth_date`, `death_date`, `top_work`, `work_count` and `top_subjects`. The Actor maps those eight keys, truncates `top_subjects` to 10, leaves `alternate_names` untruncated and adds `scraped_at`. The profile fields `bio`, `wikipedia`, `photos` and a helper-built `photo_url` are not pushed by the `authors` mode.

## ISBN API (`isbn/{isbn}.json`)

Eight valid ISBNs tested on 2026-12-16 all answered HTTP 302 to a work edition:

| ISBN | Status | Redirect location |
| --- | --- | --- |
| `9780451524935` | 302 | `https://openlibrary.org/books/OL63235753M.json` |
| `9780140449136` | 302 | `https://openlibrary.org/books/OL23140636M.json` |
| `9780061120084` | 302 | `https://openlibrary.org/books/OL9242848M.json` |
| `9780743273565` | 302 | `https://openlibrary.org/books/OL23109860M.json` |
| `9780439023481` | 302 | `https://openlibrary.org/books/OL37079411M.json` |
| `9780547928227` | 302 | `https://openlibrary.org/books/OL33891995M.json` |
| `9780307474278` | 302 | `https://openlibrary.org/books/OL24091102M.json` |
| `9780062315007` | 302 | `https://openlibrary.org/books/OL50208756M.json` |

`0000000000` returned HTTP 404. Because the Actor's `httpx.AsyncClient` does not set `follow_redirects=True`, any valid ISBN aborts the `by_isbn` run with a `302 Found` `httpx.HTTPStatusError`. Searching the ISBN through `search.json?q=9780451524935` returned the work `1984` (`/works/OL1168083W`, first publish year 1949, edition count 736). For edition-level data, call the redirected `/books/{OL...}M.json` endpoint directly or use the [Books API](https://openlibrary.org/dev/docs/api/books).

## Other Open Library endpoints (not used by this Actor)

| Path | Purpose |
| --- | --- |
| `/works/{OL...}W.json` | Work record by OLID |
| `/books/{OL...}M.json` | Edition record by OLID |
| `/isbn/{isbn}.json` | ISBN redirect to an edition record |
| `/subjects/{subject}.json` | Subject listing |
| `/search/authors.json` | Author search |
| `/search.json?fields=*` | Search with all Solr fields |
| `/developers/dumps` | Bulk monthly and weekly data dumps |

Full API notes are at [openlibrary.org/developers/api](https://openlibrary.org/developers/api), [Search API](https://openlibrary.org/dev/docs/api/search), [Books API](https://openlibrary.org/dev/docs/api/books) and [Data dumps](https://openlibrary.org/data).

## Rights, attribution and usage guidelines

- Open Library is an initiative of the Internet Archive. The [Open Library licensing statement](https://openlibrary.org/developers/licensing) says the Internet Archive does not assert any new copyright or other proprietary rights over material in the Open Library database, and notes that existing rights issues may apply on some contributions and in some jurisdictions.
- The [API usage guidelines](https://openlibrary.org/developers/api#usage) say the APIs are not intended as a bulk data backend or high-traffic commercial infrastructure. They ask developers to make useful time-sensitive requests, cache responses, identify the application with a User-Agent plus contact email, avoid scraping HTML or distributing requests across IPs, and use the free monthly data dumps for bulk access. Violations may result in rate limiting or blocking.
- The Actor and this skill package are independent tools maintained by `benthepythondev`, not Internet Archive products. Attribute Open Library and the Internet Archive when you publish derived data, and verify consequential library or publishing decisions against the authoritative source.

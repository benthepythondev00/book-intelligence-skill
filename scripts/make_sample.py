#!/usr/bin/env python3
"""Rebuild or check the search sample row from the public Open Library search API."""
from __future__ import annotations

import argparse
import json
import pathlib
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "skills" / "book-intelligence" / "examples" / "real-sample-output.json"
ENDPOINT = "https://openlibrary.org/search.json"
CORE_FIELDS = (
    "key", "title", "subtitle", "authors", "author_keys", "first_publish_year",
    "edition_count", "ebook_access", "has_fulltext", "cover_id", "cover_url",
    "isbn", "languages", "subjects", "publishers", "publish_places",
    "number_of_pages_median", "ratings_average", "ratings_count",
    "want_to_read_count", "currently_reading_count", "already_read_count",
    "ia_collection", "lending_edition", "public_scan",
)


def map_row(doc: dict, scraped_at: str | None = None) -> dict:
    cover_id = doc.get("cover_i")
    return {
        "key": doc.get("key"),
        "title": doc.get("title"),
        "subtitle": doc.get("subtitle"),
        "authors": doc.get("author_name", []),
        "author_keys": doc.get("author_key", []),
        "first_publish_year": doc.get("first_publish_year"),
        "edition_count": doc.get("edition_count", 0),
        "ebook_access": doc.get("ebook_access"),
        "has_fulltext": doc.get("has_fulltext", False),
        "cover_id": cover_id,
        "cover_url": f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg" if cover_id else None,
        "isbn": (doc.get("isbn") or [])[:5],
        "languages": doc.get("language", []),
        "subjects": (doc.get("subject") or [])[:10],
        "publishers": (doc.get("publisher") or [])[:5],
        "publish_places": (doc.get("publish_place") or [])[:5],
        "number_of_pages_median": doc.get("number_of_pages_median"),
        "ratings_average": doc.get("ratings_average"),
        "ratings_count": doc.get("ratings_count"),
        "want_to_read_count": doc.get("want_to_read_count"),
        "currently_reading_count": doc.get("currently_reading_count"),
        "already_read_count": doc.get("already_read_count"),
        "ia_collection": doc.get("ia_collection_s"),
        "lending_edition": doc.get("lending_edition_s"),
        "public_scan": doc.get("public_scan_b", False),
        "scraped_at": scraped_at or datetime.now(timezone.utc).isoformat(),
    }


def fetch_doc(query: str = "dune") -> dict:
    url = ENDPOINT + "?" + urllib.parse.urlencode({"q": query, "limit": 1})
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "BookIntelligence/1.0", "Accept": "application/json", "X-IE-Probe": "1"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    docs = data.get("docs") or []
    if not docs:
        raise RuntimeError(f"Open Library returned no docs for {query!r}")
    return docs[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default="dune")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    row = map_row(fetch_doc(args.query))
    if args.check:
        current = json.loads(SAMPLE.read_text(encoding="utf-8"))
        for field in CORE_FIELDS:
            if current.get(field) != row.get(field):
                print(f"drift in {field}: sample={current.get(field)!r} live={row.get(field)!r}")
                return 1
        print(
            f"ok: live Open Library {args.query} first row matches sample "
            f"({row['key']}, {row['title']})"
        )
        return 0
    if args.write:
        row["scraped_at"] = datetime.now(timezone.utc).isoformat()
        SAMPLE.write_text(json.dumps(row, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {SAMPLE}")
        return 0
    print(json.dumps(row, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

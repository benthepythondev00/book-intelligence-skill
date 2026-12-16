#!/usr/bin/env python3
"""Run the Open Library Book Intelligence Apify Actor from the CLI.

Standard library only. Prints dataset rows as JSON. Use --dry-run to see the
exact request and charge cap without making a paid call. Local filters
(--contains, --year-min, --year-max, --sort) only inspect the rows returned by
the Actor; they do not fetch more rows.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR = "benthepythondev~book-intelligence"
API_BASE = "https://api.apify.com/v2"
PRICE_PER_RESULT_USD = 0.001
START_PRICE_USD = 0.00005
MAX_RESULTS_LIMIT = 1000
MEMORY_MB = 512
MODES = ("search", "by_subject", "authors")
SORT_MODES = ("none", "title", "year", "rating")
SEARCH_KEYS = ("query", "title", "author", "subject", "language")


def build_payload(args: argparse.Namespace) -> dict:
    mode = (getattr(args, "mode", None) or "search").strip()
    if mode == "by_isbn":
        raise ValueError(
            "--mode by_isbn is not supported: valid ISBN lookups fail in the Actor because "
            "Open Library answers 302 and the Actor does not follow redirects; use "
            "--mode search --query <isbn> instead"
        )
    if mode not in MODES:
        raise ValueError("--mode must be one of search, by_subject or authors")
    if not 1 <= args.max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(f"--max-results must be between 1 and {MAX_RESULTS_LIMIT}")

    payload: dict = {"mode": mode, "maxResults": args.max_results}
    if mode == "search":
        provided = {key: getattr(args, key, None) for key in SEARCH_KEYS}
        for key, value in provided.items():
            if value is not None and not str(value).strip():
                raise ValueError(f"--{key} must be non-empty when supplied")
        values = {key: str(value).strip() for key, value in provided.items() if value is not None}
        if not any(key in values for key in ("query", "title", "author", "subject")):
            if all(value is None for value in provided.values()):
                values = {"query": "dune"}
            elif "language" in values:
                raise ValueError(
                    "search mode with only --language returns zero rows from Open Library; "
                    "also pass --query, --title, --author or --subject"
                )
            else:
                raise ValueError(
                    "search mode needs a non-empty --query, --title, --author or --subject"
                )
        payload.update(values)
    elif mode == "by_subject":
        subject = args.subject
        if subject is None:
            subject = "science_fiction"
        subject = str(subject).strip()
        if not subject:
            raise ValueError("--subject must be non-empty in by_subject mode")
        payload["subject"] = subject
    else:
        author = args.author if args.author is not None else args.query
        if author is None:
            author = "stephen king"
        author = str(author).strip()
        if not author:
            raise ValueError("--author must be non-empty in authors mode")
        payload["author"] = author
    return payload


def estimate_cost(payload: dict) -> float:
    return round(payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD, 5)


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    return estimate_cost(payload)


def local_filters(
    rows: list,
    contains: str = "",
    year_min: int | None = None,
    year_max: int | None = None,
    sort: str = "none",
) -> list:
    if sort not in SORT_MODES:
        raise ValueError(f"--sort must be one of {', '.join(SORT_MODES)}")
    needle = (contains or "").strip().lower()
    kept = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if needle:
            label = row.get("title") or row.get("name") or ""
            if needle not in str(label).lower():
                continue
        year = row.get("first_publish_year")
        valid_year = isinstance(year, int) and not isinstance(year, bool)
        if year_min is not None:
            if not valid_year or year < year_min:
                continue
        if year_max is not None:
            if not valid_year or year > year_max:
                continue
        kept.append(row)

    if sort == "none":
        return kept
    if sort == "title":
        return sorted(kept, key=_title_key)
    if sort == "year":
        return sorted(kept, key=_year_key)
    return sorted(kept, key=_rating_key)


def _title_key(row: dict) -> str:
    return str(row.get("title") or row.get("name") or "").lower()


def _year_key(row: dict) -> tuple:
    year = row.get("first_publish_year")
    if isinstance(year, int) and not isinstance(year, bool):
        return (0, year, _title_key(row))
    return (1, 0, _title_key(row))


def _rating_key(row: dict) -> tuple:
    rating = row.get("ratings_average")
    if isinstance(rating, (int, float)) and not isinstance(rating, bool):
        return (0, -float(rating), _title_key(row))
    return (1, 0.0, _title_key(row))


def request_url(cap: float, timeout: int) -> str:
    query = urllib.parse.urlencode({
        "timeout": timeout,
        "maxTotalChargeUsd": cap,
        "memory": MEMORY_MB,
    })
    return f"{API_BASE}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"


def run_request(payload: dict, cap: float, timeout: int, token: str,
                base: str = API_BASE) -> list:
    query = urllib.parse.urlencode({
        "timeout": timeout,
        "maxTotalChargeUsd": cap,
        "memory": MEMORY_MB,
    })
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "book-intelligence-skill/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the Open Library Book Intelligence Apify Actor and print JSON rows.",
        epilog=(
            "Cost: $0.001 per row saved plus a $0.00005 Actor Start event on the Apify Free "
            "plan at 512 MB. The worst-case cap is maxResults * $0.001 + $0.00005. Three modes "
            "work: search (default), by_subject and authors. Valid ISBN lookups fail in the "
            "Actor's by_isbn mode because Open Library answers 302 and the Actor does not follow "
            "redirects; use search with --query <isbn>. Search mode returns empty arrays or null "
            "for isbn, subjects, publishers, publish_places, page counts, ratings, reader counts "
            "and ia_collection because Open Library omits those fields from its default search "
            "response. Empty search input returns zero rows and still bills the start event."
        ),
    )
    p.add_argument("--mode", choices=MODES + ("by_isbn",), default="search",
                   help="Actor mode: search (default), by_subject or authors.")
    p.add_argument("--query", default=None,
                   help="Search text (title, author, subject keyword or ISBN). Default dune.")
    p.add_argument("--title", default=None,
                   help="Search mode: filter by book title.")
    p.add_argument("--author", default=None,
                   help="Search mode: filter by author name. Authors mode: author query.")
    p.add_argument("--subject", default=None,
                   help="Search mode: subject filter. by_subject mode: subject slug (default science_fiction).")
    p.add_argument("--language", default=None,
                   help="Search mode: language code filter such as eng, spa, fra or deu.")
    p.add_argument("--max-results", type=int, default=3,
                   help="Maximum rows to fetch, 1 to 1000 (default 3).")
    p.add_argument("--contains", default="",
                   help="Local filter: keep rows whose title or name contains this text.")
    p.add_argument("--year-min", type=int,
                   help="Local filter: keep rows with first_publish_year at or above this year.")
    p.add_argument("--year-max", type=int,
                   help="Local filter: keep rows with first_publish_year at or below this year.")
    p.add_argument("--sort", choices=SORT_MODES, default="none",
                   help="Local sort of returned rows: none, title, year or rating.")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap. Default is maxResults * $0.001 + $0.00005.")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--token", default=None,
                   help="Apify API token. Defaults to the APIFY_TOKEN environment variable.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request body and cost cap without calling Apify.")
    p.add_argument("--output", default=None,
                   help="Write the returned JSON rows to this file.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        estimate = estimate_cost(payload)
        cap = cost_cap(payload, args.max_charge_usd)
        if args.sort not in SORT_MODES:
            raise ValueError(f"--sort must be one of {', '.join(SORT_MODES)}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        result = {
            "dry_run": True,
            "method": "POST",
            "url": request_url(cap, args.timeout),
            "headers": {"Authorization": "Bearer <APIFY_TOKEN>", "Content-Type": "application/json"},
            "body": payload,
            "max_total_charge_usd": cap,
            "estimated_cost_usd": estimate,
            "memory_mb": MEMORY_MB,
            "local_filters": {
                "contains": (args.contains or "").strip(),
                "year_min": args.year_min,
                "year_max": args.year_max,
                "sort": args.sort,
            },
            "note": (
                "Local filters run after the paid Actor call and do not add cost. "
                "Search mode returns empty arrays or null for isbn, subjects, publishers, "
                "publish_places, number_of_pages_median, ratings, reader counts and "
                "ia_collection because Open Library omits those fields from its default search "
                "response. Valid ISBN lookups fail in by_isbn mode; use search with "
                "--query <isbn>. Empty search input returns zero rows. The cap is worst-case; "
                "billing counts rows pushed. The 1000 row cap truncates larger searches."
            ),
        }
        print(json.dumps(result, indent=2))
        return 0

    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        rows = run_request(payload, cap, args.timeout, token)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rows = local_filters(
        rows,
        contains=args.contains,
        year_min=args.year_min,
        year_max=args.year_max,
        sort=args.sort,
    )
    text = json.dumps(rows, indent=2, ensure_ascii=False)
    if args.output:
        pathlib.Path(args.output).write_text(text, encoding="utf-8")
        print(json.dumps({"rows": len(rows), "output": args.output, "max_total_charge_usd": cap}))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

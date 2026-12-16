"""Offline tests for the Open Library Book Intelligence agent skill package."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "book-intelligence"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_book_intelligence.py"
ACTOR_URL = "https://apify.com/benthepythondev/book-intelligence"
EXAMPLES = SKILL_DIR / "examples"
SEARCH_SAMPLE = EXAMPLES / "real-sample-output.json"
SUBJECT_SAMPLE = EXAMPLES / "real-sample-subject-output.json"
AUTHOR_SAMPLE = EXAMPLES / "real-sample-author-output.json"
SEARCH_FIELDS = {
    "key", "title", "subtitle", "authors", "author_keys", "first_publish_year",
    "edition_count", "ebook_access", "has_fulltext", "cover_id", "cover_url",
    "isbn", "languages", "subjects", "publishers", "publish_places",
    "number_of_pages_median", "ratings_average", "ratings_count",
    "want_to_read_count", "currently_reading_count", "already_read_count",
    "ia_collection", "lending_edition", "public_scan", "scraped_at",
}
SUBJECT_FIELDS = {
    "key", "title", "authors", "edition_count", "first_publish_year",
    "cover_id", "cover_url", "subject", "scraped_at",
}
AUTHOR_FIELDS = {
    "key", "name", "alternate_names", "birth_date", "death_date",
    "top_work", "work_count", "top_subjects", "scraped_at",
}

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import query_book_intelligence as q  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
import generate_snapshot  # noqa: E402
import make_sample  # noqa: E402


ROWS = [
    {
        "key": "/works/OL893414W", "title": "Dune", "authors": ["Frank Herbert"],
        "first_publish_year": 1965, "edition_count": 155, "ratings_average": 4.3,
    },
    {
        "key": "/works/OL893461W", "title": "Dune Messiah", "authors": ["Frank Herbert"],
        "first_publish_year": 1969, "edition_count": 60, "ratings_average": None,
    },
    {
        "key": "/works/OL893516W", "title": "Children of Dune", "authors": ["Frank Herbert"],
        "first_publish_year": 1976, "edition_count": 70, "ratings_average": 4.1,
    },
    {
        "key": "OL19981A", "name": "Stephen King", "alternate_names": [],
        "top_work": "Carrie", "work_count": 669, "top_subjects": [],
    },
]


def run_cli(*args: str, env: dict | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT, text=True, capture_output=True, env=env,
    )


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "book-intelligence")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        self.assertNotIn(": ", desc, "unquoted colon-space breaks YAML frontmatter")
        for word in ("Open Library", "book", "ISBN", "Apify", "author"):
            self.assertIn(word.lower(), desc.lower())

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        for needle in (
            "references/actor-inputs.md",
            "references/output-fields.md",
            "references/openlibrary-api.md",
            "examples/real-sample-output.json",
        ):
            self.assertIn(needle, self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD, ROOT / "README.md", ROOT / "llms.txt",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "openlibrary-api.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            lowered = text.lower()
            for bad in ("github.io", "stripe.com", "gumroad", "rapidapi", "paypal", "api.market", "whop.com"):
                self.assertNotIn(bad, lowered, f"prohibited term {bad} in {path.name}")

    def test_attribution_and_cost(self):
        for needle in (
            ACTOR_URL, "0.001", "0.00005", "0.00305", "0.01005", "0.10005", "1.00005",
            "maxTotalChargeUsd", "48793", "1,000", "Internet Archive",
            "by_isbn", "by_subject", "authors",
        ):
            self.assertIn(needle, self.text)

    def test_limits_documented(self):
        for needle in (
            "9780451524935", "302", "0000000000", "ISBN not found", "invalid-input",
            "fields=*", "science_fiction", "stephen king", "105", "60",
            "zero rows", "empty", "OL1168083W",
        ):
            self.assertIn(needle, self.text)

    def test_readme_and_llms(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for needle in (
            "npx skills add benthepythondev00/book-intelligence-skill",
            ACTOR_URL,
            "https://mcp.apify.com/?tools=benthepythondev/book-intelligence",
            "Internet Archive", "MIT", "fields=*", "by_isbn",
        ):
            self.assertIn(needle, readme)
        for needle in (
            "npx skills add", ACTOR_URL, "0.00305", "48,793", "59",
            "maxTotalChargeUsd", "fields=*", "302", "Internet Archive",
        ):
            self.assertIn(needle, llms)

    def test_references_cover_sources(self):
        inputs = (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8")
        api = (SKILL_DIR / "references" / "openlibrary-api.md").read_text(encoding="utf-8")
        outputs = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        for needle in ("maxResults", "invalid-input", "run-failed", "maxTotalChargeUsd", "512",
                       "by_isbn", "302", "science_fiction"):
            self.assertIn(needle, inputs)
        for needle in ("openlibrary.org/search.json", "subjects/", "search/authors.json",
                       "isbn/{isbn}.json", "fields=*", "302", "licensing", "usage",
                       "Internet Archive", "48793"):
            self.assertIn(needle, api)
        for needle in ("OL893414W", "OL138052W", "OL19981A", "scraped_at", "OL1168083W"):
            self.assertIn(needle, outputs)

    def test_no_placeholders(self):
        for path in SKILL_DIR.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for bad in ("TODO", "TBD", "FIXME", "lorem ipsum"):
                self.assertNotIn(bad, text, f"{bad} in {path.name}")
        self.assertNotIn("example.com", self.text)


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            mode="search", query=None, title=None, author=None, subject=None,
            language=None, max_results=3, contains="", year_min=None, year_max=None,
            sort="none", max_charge_usd=None, timeout=300, token=None,
            dry_run=True, output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_payload_defaults_and_search_filters(self):
        self.assertEqual(
            q.build_payload(self.args()),
            {"mode": "search", "query": "dune", "maxResults": 3},
        )
        self.assertEqual(
            q.build_payload(self.args(query="  dune  ", max_results=1000)),
            {"mode": "search", "query": "dune", "maxResults": 1000},
        )
        self.assertEqual(
            q.build_payload(self.args(title="dune", language="eng", max_results=5)),
            {"mode": "search", "title": "dune", "language": "eng", "maxResults": 5},
        )
        self.assertEqual(
            q.build_payload(self.args(query="dune", title="dune", author="Frank Herbert",
                                      subject="science_fiction", language="eng", max_results=7)),
            {"mode": "search", "query": "dune", "title": "dune", "author": "Frank Herbert",
             "subject": "science_fiction", "language": "eng", "maxResults": 7},
        )
        for bad in (
            self.args(query=""),
            self.args(query="   "),
            self.args(language="eng"),
            self.args(max_results=0),
            self.args(max_results=1001),
        ):
            with self.assertRaises(ValueError):
                q.build_payload(bad)

    def test_subject_and_author_modes(self):
        self.assertEqual(
            q.build_payload(self.args(mode="by_subject")),
            {"mode": "by_subject", "subject": "science_fiction", "maxResults": 3},
        )
        self.assertEqual(
            q.build_payload(self.args(mode="by_subject", subject="mystery", max_results=60)),
            {"mode": "by_subject", "subject": "mystery", "maxResults": 60},
        )
        self.assertEqual(
            q.build_payload(self.args(mode="authors")),
            {"mode": "authors", "author": "stephen king", "maxResults": 3},
        )
        self.assertEqual(
            q.build_payload(self.args(mode="authors", author="tolkien", query="ignored")),
            {"mode": "authors", "author": "tolkien", "maxResults": 3},
        )
        self.assertEqual(
            q.build_payload(self.args(mode="authors", query="tolkien")),
            {"mode": "authors", "author": "tolkien", "maxResults": 3},
        )
        for bad in (
            self.args(mode="by_subject", subject=""),
            self.args(mode="authors", author=""),
            self.args(mode="by_isbn"),
            self.args(mode="bogus"),
        ):
            with self.assertRaises(ValueError):
                q.build_payload(bad)

    def test_isbn_mode_message(self):
        with self.assertRaises(ValueError) as ctx:
            q.build_payload(self.args(mode="by_isbn"))
        msg = str(ctx.exception)
        self.assertIn("302", msg)
        self.assertIn("search", msg)

    def test_cost_table_and_cap(self):
        for n, expected in ((3, 0.00305), (10, 0.01005), (100, 0.10005), (1000, 1.00005)):
            payload = {"mode": "search", "query": "dune", "maxResults": n}
            self.assertAlmostEqual(q.estimate_cost(payload), expected)
            self.assertAlmostEqual(q.cost_cap(payload, None), expected)
        payload = {"mode": "search", "query": "dune", "maxResults": 3}
        self.assertAlmostEqual(q.cost_cap(payload, 0.5), 0.5)
        with self.assertRaises(ValueError):
            q.cost_cap(payload, 0)
        with self.assertRaises(ValueError):
            q.cost_cap(payload, -1)

    def test_request_url_params(self):
        url = q.request_url(0.00305, 300)
        self.assertIn("run-sync-get-dataset-items", url)
        self.assertIn("timeout=300", url)
        self.assertIn("maxTotalChargeUsd=0.00305", url)
        self.assertIn("memory=512", url)
        self.assertIn("benthepythondev~book-intelligence", url)

    def test_local_filters_and_sort(self):
        self.assertEqual([r["key"] for r in q.local_filters(ROWS, contains="messiah")], ["/works/OL893461W"])
        self.assertEqual([r["key"] for r in q.local_filters(ROWS, contains="STEPHEN")], ["OL19981A"])
        self.assertEqual(
            [r["key"] for r in q.local_filters(ROWS, year_min=1969)],
            ["/works/OL893461W", "/works/OL893516W"],
        )
        self.assertEqual(
            [r["key"] for r in q.local_filters(ROWS, year_min=1960, year_max=1970)],
            ["/works/OL893414W", "/works/OL893461W"],
        )
        self.assertEqual(
            [r["key"] for r in q.local_filters(ROWS, sort="title")],
            ["/works/OL893516W", "/works/OL893414W", "/works/OL893461W", "OL19981A"],
        )
        self.assertEqual(
            [r["key"] for r in q.local_filters(ROWS, sort="year")],
            ["/works/OL893414W", "/works/OL893461W", "/works/OL893516W", "OL19981A"],
        )
        self.assertEqual(
            [r["key"] for r in q.local_filters(ROWS, sort="rating")],
            ["/works/OL893414W", "/works/OL893516W", "/works/OL893461W", "OL19981A"],
        )
        with self.assertRaises(ValueError):
            q.local_filters(ROWS, sort="bogus")
        self.assertEqual(q.local_filters(ROWS + [None, "x"]), ROWS)

    def test_dry_run_cli_default(self):
        proc = run_cli("--dry-run")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"mode": "search", "query": "dune", "maxResults": 3})
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.00305)
        self.assertAlmostEqual(out["estimated_cost_usd"], 0.00305)
        self.assertEqual(out["memory_mb"], 512)
        self.assertIn("memory=512", out["url"])
        self.assertIn("maxTotalChargeUsd=0.00305", out["url"])

    def test_dry_run_cli_custom(self):
        proc = run_cli(
            "--mode", "search", "--query", "dune", "--max-results", "5",
            "--title", "Dune", "--author", "Frank Herbert", "--subject", "science_fiction",
            "--language", "eng", "--contains", "DUNE", "--year-min", "1900",
            "--year-max", "2000", "--sort", "title", "--dry-run",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {
            "mode": "search", "query": "dune", "title": "Dune", "author": "Frank Herbert",
            "subject": "science_fiction", "language": "eng", "maxResults": 5,
        })
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.00505)
        lf = out["local_filters"]
        self.assertEqual(lf["contains"], "DUNE")
        self.assertEqual(lf["year_min"], 1900)
        self.assertEqual(lf["year_max"], 2000)
        self.assertEqual(lf["sort"], "title")

        proc = run_cli("--mode", "by_subject", "--dry-run")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"mode": "by_subject", "subject": "science_fiction", "maxResults": 3})

        proc = run_cli("--mode", "authors", "--dry-run")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"mode": "authors", "author": "stephen king", "maxResults": 3})

    def test_dry_run_cli_rejections(self):
        proc = run_cli("--query", "", "--dry-run")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("non-empty", proc.stderr)
        proc = run_cli("--language", "eng", "--dry-run")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("only --language", proc.stderr)
        proc = run_cli("--mode", "by_isbn", "--dry-run")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("302", proc.stderr)
        proc = run_cli("--max-results", "0", "--dry-run")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("between 1 and 1000", proc.stderr)
        proc = run_cli("--max-results", "1001", "--dry-run")
        self.assertEqual(proc.returncode, 2)
        proc = run_cli("--mode", "bogus", "--dry-run")
        self.assertEqual(proc.returncode, 2)
        proc = run_cli("--sort", "bogus", "--dry-run")
        self.assertEqual(proc.returncode, 2)

    def test_missing_token_live_mode(self):
        env = dict(os.environ)
        env.pop("APIFY_TOKEN", None)
        proc = run_cli("--query", "dune", "--max-results", "3", env=env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("set APIFY_TOKEN or pass --token", proc.stderr)


class SnapshotAndSampleTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/book-intelligence")
        self.assertEqual(snap["actor_id"], "OSsa1S3URuVUxJln4")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(
            snap["mcp_url"],
            "https://mcp.apify.com/?tools=benthepythondev/book-intelligence",
        )
        events = {event["event"]: event for event in snap["pricing_events"]}
        self.assertEqual(events["apify-actor-start"]["prices_usd"]["FREE"], 5e-05)
        self.assertEqual(events["apify-default-dataset-item"]["prices_usd"]["FREE"], 0.001)
        self.assertEqual(events["apify-default-dataset-item"]["prices_usd"]["GOLD"], 0.0008)

    def test_snapshot_helpers(self):
        self.assertEqual(
            generate_snapshot.event_prices({
                "eventTieredPricingUsd": {"FREE": {"tieredEventPriceUsd": 0.001}},
            }),
            {"FREE": 0.001},
        )
        self.assertEqual(
            generate_snapshot.event_prices({"eventPriceUsd": 0.003}),
            {"ALL": 0.003},
        )
        latest = generate_snapshot.latest_pricing({
            "pricingInfos": [
                {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-07-16T00:00:00Z", "tag": "old"},
                {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-08-02T00:00:00Z", "tag": "new"},
                {"pricingModel": "FREE", "startedAt": "2026-09-01T00:00:00Z"},
            ],
        })
        self.assertEqual(latest["tag"], "new")

    def test_sample_contracts(self):
        sample = json.loads(SEARCH_SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(set(sample), SEARCH_FIELDS)
        self.assertEqual(sample["key"], "/works/OL893414W")
        self.assertEqual(sample["title"], "Dune")
        self.assertEqual(sample["isbn"], [])
        self.assertEqual(sample["subjects"], [])
        self.assertEqual(sample["publishers"], [])
        self.assertIsNone(sample["subtitle"])
        self.assertIsNone(sample["ratings_average"])
        self.assertIsNone(sample["want_to_read_count"])
        self.assertIsNone(sample["ia_collection"])
        self.assertTrue(sample["scraped_at"].endswith("+00:00"))

        subject = json.loads(SUBJECT_SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(set(subject), SUBJECT_FIELDS)
        self.assertEqual(subject["key"], "/works/OL138052W")
        self.assertEqual(subject["subject"], "science_fiction")

        author = json.loads(AUTHOR_SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(set(author), AUTHOR_FIELDS)
        self.assertEqual(author["key"], "OL19981A")
        self.assertEqual(author["name"], "Stephen King")
        self.assertEqual(len(author["top_subjects"]), 10)
        self.assertGreater(len(author["alternate_names"]), 50)
        self.assertTrue(author["scraped_at"].endswith("+00:00"))

    def test_sample_mapping(self):
        sample = json.loads(SEARCH_SAMPLE.read_text(encoding="utf-8"))
        upstream = {
            "key": sample["key"],
            "title": sample["title"],
            "author_name": sample["authors"],
            "author_key": sample["author_keys"],
            "first_publish_year": sample["first_publish_year"],
            "edition_count": sample["edition_count"],
            "ebook_access": sample["ebook_access"],
            "has_fulltext": sample["has_fulltext"],
            "cover_i": sample["cover_id"],
            "language": sample["languages"],
            "lending_edition_s": sample["lending_edition"],
            "public_scan_b": sample["public_scan"],
        }
        mapped = make_sample.map_row(upstream, scraped_at=sample["scraped_at"])
        self.assertEqual(mapped, sample)

    def test_example_inputs(self):
        default = json.loads((EXAMPLES / "input-default.json").read_text(encoding="utf-8"))
        subject = json.loads((EXAMPLES / "input-subject.json").read_text(encoding="utf-8"))
        author = json.loads((EXAMPLES / "input-authors.json").read_text(encoding="utf-8"))
        isbn = json.loads((EXAMPLES / "input-isbn-search.json").read_text(encoding="utf-8"))
        self.assertEqual(default, {"mode": "search", "query": "dune", "maxResults": 3})
        self.assertEqual(subject, {"mode": "by_subject", "subject": "science_fiction", "maxResults": 3})
        self.assertEqual(author, {"mode": "authors", "author": "stephen king", "maxResults": 3})
        self.assertEqual(isbn, {"mode": "search", "query": "9780451524935", "maxResults": 2})
        allowed = {"mode", "query", "title", "author", "subject", "language", "isbns", "maxResults"}
        for example in (default, subject, author, isbn):
            self.assertTrue(set(example) <= allowed)
            self.assertTrue(1 <= example["maxResults"] <= 1000)
            self.assertIn(example["mode"], {"search", "by_subject", "authors"})

    def test_no_prohibited_links_in_bundle(self):
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for bad in (
                "github.io", "stripe.com", "gumroad.com", "rapidapi.com",
                "paypal.com", "api.market", "whop.com",
            ):
                self.assertNotIn(bad, text, f"prohibited link {bad!r} in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Build the endpoint catalogue of this repository (endpoints/README.md and endpoints/endpoints.json).

Two sources:

  --openapi FILE   The public Piloterr API reference (OpenAPI 3), e.g. the one the docs and the
                   MCP server publish. This is what the committed catalogue is built from.
  --live           GET https://dataflow.piloterr.com/v1/endpoints with $PILOTERR_API_KEY: every
                   endpoint *your* workspace can run in Dataflow right now (free, no credits).
                   Some workspaces see endpoints that are not public: review before committing.

    python3 scripts/build-endpoints.py --openapi piloterr.json
    PILOTERR_API_KEY=... python3 scripts/build-endpoints.py --live

Standard library only. The key is read from the environment and never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "endpoints"
DATAFLOW_API = "https://dataflow.piloterr.com"

# Path segments that are not data sources a Dataflow project runs over.
SKIP_SITES = {"usage", "stats", "feedback", "jobs", "company"}

# Site (first path segment after /v2/) -> category. Unknown sites land in "Other".
CATEGORIES: dict[str, list[str]] = {
    "Search engines and SERP": [
        "google", "bing", "brave", "duckduckgo", "yahoo",
    ],
    "Companies and firmographics": [
        "crunchbase", "pitchbook", "owler", "northdata", "europages", "thomasnet", "g2",
        "trustpilot", "wellfound", "similarweb", "producthunt", "franchisedirect", "pagesjaunes",
        "yellowpages", "yelp", "datasets", "glassdoor", "welcometothejungle", "shopify",
    ],
    "People and social": [
        "linkedin", "instagram", "x", "pinterest", "github", "kick", "patreon", "weibo",
        "fiverr", "upwork", "ratemyprofessors", "npi",
    ],
    "Emails and domains": ["email", "domain"],
    "Websites (crawl, render, unlock)": ["website"],
    "Jobs": ["indeed", "clearedjobs", "greenhouse", "seek"],
    "Ads and marketing intelligence": [
        "googleadstransparency", "linkedinadlibrary", "tiktoktopads",
    ],
    "E-commerce and retail": [
        "aboutyou", "action", "aldi", "alibaba", "aliexpress", "allegro", "amazon", "argos",
        "auchan", "bestbuy", "bhphotovideo", "bitiba", "bol", "boulanger", "bricodepot",
        "bricorama", "carrefour", "castorama", "cdiscount", "chewy", "coolblue", "costco",
        "cultura", "darty", "decathlon", "digikey", "ebay", "elcorteingles", "eleclerc",
        "fashionphile", "fnac", "fressnapf", "grainger", "idealo", "ikea", "inet",
        "intermarche", "intersport", "kroger", "lenovo", "leroymerlin", "lidl", "manomano",
        "mediamarkt", "micromania", "morele", "mrbricolage", "newegg", "oscaro", "autodoc",
        "petsmart", "picard", "pointp", "proshop", "rappi", "reichelt", "reverb", "rexel",
        "rsonline", "sephora", "shophouzz", "snapeda", "starbucks", "stockx", "target",
        "thalia", "vestiairecollective", "vinted", "walmart", "zazzle", "zooplus", "zoro",
        "untappd", "goodreads",
    ],
    "Real estate": [
        "apartments", "argenprop", "centris", "domaincomau", "fotocasa", "funda", "homestra",
        "idealista", "immobilienscout24", "immoscout24ch", "immowelt", "imoveisweb",
        "jamesedition", "lamudi", "loopnet", "realestatecomau", "realtor", "redfin",
        "rightmove", "seloger", "vivareal", "zapimoveis", "zillow", "zonaprop", "zoopla",
    ],
    "Classifieds, vehicles and auctions": [
        "leboncoin", "kijiji", "olx", "autoscout24", "autotrader", "mobile", "mascus",
        "copart", "ovoko", "tradeaplane",
    ],
    "Travel, events and food": [
        "expedia", "autoeurope", "eventbrite", "stubhub", "ticketmaster", "thefork",
    ],
    "Research, news and public data": [
        "arxiv", "doaj", "huggingface", "prnewswire", "ted", "usaspending", "gsaelibrary",
        "tdlr",
    ],
    "Logistics": ["maersk", "oceanio"],
    "Lookup tables (finders)": ["finder"],
}
SITE_CATEGORY = {site: cat for cat, sites in CATEGORIES.items() for site in sites}

COST_RE = re.compile(r"\*\*Credit cost:\*\*\s*([0-9][0-9,]*)\s*credits?\s*per\s*(call|result|row|GB)", re.I)


def from_openapi(path: Path) -> list[dict]:
    spec = json.loads(path.read_text())
    items: list[dict] = []
    for api_path, ops in spec.get("paths", {}).items():
        op = ops.get("get") or next((o for o in ops.values() if isinstance(o, dict)), None)
        if not op or not api_path.startswith("/v2/"):
            continue
        cost = billing = None
        m = COST_RE.search(op.get("description", ""))
        if m:
            cost = int(m.group(1).replace(",", ""))
            billing = {"call": "per_call", "result": "per_row", "row": "per_row", "gb": "per_gb"}[m.group(2).lower()]
        elif api_path.startswith("/v2/finder/"):
            cost, billing = 0, "per_call"  # lookup tables are free
        params = [
            {"name": p["name"], "required": bool(p.get("required"))}
            for p in op.get("parameters", [])
            if isinstance(p, dict) and p.get("in") == "query"
        ]
        items.append({
            "name": op.get("summary") or api_path,
            "path": api_path,
            "credit_cost": cost,
            "billing_mode": billing,
            "params": params,
        })
    return items


def from_live() -> list[dict]:
    key = os.environ.get("PILOTERR_API_KEY")
    if not key:
        sys.exit("Set PILOTERR_API_KEY (a key with Dataflow access 'Read' or higher).")
    req = urllib.request.Request(f"{DATAFLOW_API}/v1/endpoints", headers={"x-api-key": key})
    with urllib.request.urlopen(req, timeout=60) as res:
        body = json.load(res)
    return [
        {"id": e.get("id"), "name": e["name"], "path": e["path"], "credit_cost": e.get("credit_cost"),
         "billing_mode": e.get("billing_mode"), "params": e.get("params", [])}
        for e in body.get("items", [])
    ]


def site_of(path: str) -> str:
    parts = path.split("/")
    return parts[2] if len(parts) > 2 else path


def build(items: list[dict], source: str) -> None:
    items = [e for e in items if site_of(e["path"]) not in SKIP_SITES]
    items.sort(key=lambda e: e["path"])
    for e in items:
        e["site"] = site_of(e["path"])
        e["category"] = SITE_CATEGORY.get(e["site"], "Other")
        e["search_input"] = e["path"].endswith("/search")

    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "endpoints.json").write_text(json.dumps({"source": source, "count": len(items), "items": items}, indent=2, ensure_ascii=False) + "\n")

    by_cat: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for e in items:
        by_cat[e["category"]][e["site"]].append(e)
    order = list(CATEGORIES) + ["Other"]

    def cost(e: dict) -> str:
        if e.get("credit_cost") is None:
            return "?"
        unit = {"per_row": " / result", "per_gb": " / GB"}.get(e.get("billing_mode") or "", "")
        return f"{e['credit_cost']}{unit}"

    lines = [
        "# Endpoints you can run in Dataflow",
        "",
        "<!-- Generated by scripts/build-endpoints.py. Do not edit by hand. -->",
        "",
        f"{len(items)} endpoints of the Piloterr API, from {source}, grouped by what they cover.",
        "A Dataflow project calls **one** of them once per row of its input.",
        "",
        "- **Live list**: `GET https://dataflow.piloterr.com/v1/endpoints` (or the MCP tool `dataflow_list_endpoints`)",
        "  is the source of truth: it gives each endpoint's `id` (what `endpoint_id` takes), its parameters and its",
        "  current `credit_cost`. Pass `?search=amazon product` to filter. It is free.",
        "- **Credits**: a row costs the endpoint's `credit_cost`, billed exactly like the same API call. A `404`",
        "  (nothing found) is billed as the API bills it, free on some endpoints. `?` means the reference gives no",
        "  price: check the live list.",
        "- 🔎 marks a search endpoint: it can also be a project's **input** (`{\"type\": \"search\"}`), its results",
        "  becoming the rows a second endpoint of the same site reads (search → product, search → property…).",
        "",
        "## Categories",
        "",
    ]
    for cat in order:
        if cat in by_cat:
            n = sum(len(v) for v in by_cat[cat].values())
            anchor = re.sub(r"[^a-z0-9 -]", "", cat.lower()).replace(" ", "-")
            lines.append(f"- [{cat}](#{anchor}) — {len(by_cat[cat])} sites, {n} endpoints")
    lines.append("")
    for cat in order:
        if cat not in by_cat:
            continue
        lines += [f"## {cat}", "", "| Site | Endpoint | Path | Credits / row | Required |", "|---|---|---|---|---|"]
        for site in sorted(by_cat[cat]):
            for e in by_cat[cat][site]:
                req = ", ".join(f"`{p['name']}`" for p in e.get("params", []) if p.get("required")) or "—"
                flag = " 🔎" if e["search_input"] else ""
                lines.append(f"| {site} | {e['name']}{flag} | `{e['path']}` | {cost(e)} | {req} |")
        lines.append("")
    (OUT_DIR / "README.md").write_text("\n".join(lines))
    print(f"Wrote {len(items)} endpoints to {OUT_DIR.relative_to(ROOT)}/ (README.md, endpoints.json)")
    other = sorted({e['site'] for e in items if e['category'] == 'Other'})
    if other:
        print("Sites without a category (add them to CATEGORIES):", ", ".join(other))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--openapi", type=Path, help="Path to the public Piloterr OpenAPI document")
    src.add_argument("--live", action="store_true", help="Read GET /v1/endpoints with $PILOTERR_API_KEY")
    args = ap.parse_args()
    if args.live:
        build(from_live(), "the live Dataflow API (GET /v1/endpoints)")
    else:
        build(from_openapi(args.openapi), "the public Piloterr API reference")


if __name__ == "__main__":
    main()

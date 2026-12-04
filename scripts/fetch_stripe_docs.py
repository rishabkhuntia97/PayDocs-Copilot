"""Phase 1 ingestion: download a small, hand-picked set of Stripe docs as Markdown.

Stripe serves any docs page as plain Markdown if you append .md to its URL. Some
pages are only a menu of variants (e.g. ?ui=full-page); for those the first variant
is downloaded instead. Files are saved under data/stripe_docs/, each with a header
recording the source URL, fetch date and title. Safe to re-run: existing files are
skipped.
"""
import datetime
import os
import pathlib
import re
import time

import requests
from dotenv import load_dotenv

load_dotenv()

BASE = "https://docs.stripe.com"
# Identify yourself to Stripe: set PAYDOCS_CONTACT in .env (e.g. your email).
HEADERS = {"User-Agent": f"paydocs-copilot/0.1 ({os.environ.get('PAYDOCS_CONTACT', 'contact-not-set')})"}
DELAY_SECONDS = 1.0
OUT_DIR = pathlib.Path("data/stripe_docs")

# The Phase 1 corpus, grouped by topic. Paths are relative to BASE, without .md.
# Keep this list fixed during Phase 1 so eval scores stay comparable.
PAGES = {
    "webhooks": [
        "webhooks",
        "webhooks/quickstart",
        "events/manage-webhook-endpoints",
    ],
    "payment-intents": [
        "payments/payment-intents",
        "payments/payment-intents/verifying-status",
        "payments/payment-intents/asynchronous-capture",
        "payments/accept-a-payment",
    ],
    "refunds": [
        "refunds",
        "api/refunds",
    ],
    "disputes": [
        "disputes",
        "disputes/how-disputes-work",
        "disputes/responding",
        "disputes/categories",
        "disputes/prevention/best-practices",
    ],
    "idempotency": [
        "api/idempotent_requests",
    ],
    "errors": [
        "error-handling",
        "error-codes",
        "api/errors",
    ],
    "testing": [
        "testing",
        "testing-use-cases",
    ],
    "checkout": [
        "payments/checkout",
        "payments/checkout/how-checkout-works",
        "checkout/quickstart",
        "checkout/fulfillment",
    ],
}

LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
TITLE_RE = re.compile(r"^# (.+)$", re.MULTILINE)
VARIANT_MARKER = "This article has multiple variants"


def first_variant_url(page_text):
    """If the page is a variants menu, return the first variant's URL, else None."""
    if VARIANT_MARKER not in page_text:
        return None
    match = LINK_RE.search(page_text)
    return match.group(2) if match else None


def slug_for(path):
    return path.strip("/").replace("/", "__") + ".md"


def fetch(url):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    time.sleep(DELAY_SECONDS)                         # be polite
    return resp


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    saved = skipped = failed = 0
    for topic, paths in PAGES.items():
        for path in paths:
            target = OUT_DIR / slug_for(path)
            if target.exists():
                skipped += 1
                continue                              # already downloaded: safe to re-run
            url = f"{BASE}/{path}.md"
            resp = fetch(url)
            if resp.status_code == 200 and (variant := first_variant_url(resp.text)):
                url = variant                         # menu page: use the first variant
                resp = fetch(url)
            if resp.status_code != 200:
                print(f"[{topic}] FAILED {url} ({resp.status_code})")
                failed += 1
                continue
            title_match = TITLE_RE.search(resp.text)
            title = title_match.group(1).strip() if title_match else path
            header = f"<!-- source: {url} | topic: {topic} | fetched: {today} | title: {title} -->\n\n"
            target.write_text(header + resp.text, encoding="utf-8")
            print(f"[{topic}] saved {target.name} ({len(resp.text)} chars)")
            saved += 1
    print(f"\nSaved {saved}, already present {skipped}, failed {failed}")


if __name__ == "__main__":
    main()

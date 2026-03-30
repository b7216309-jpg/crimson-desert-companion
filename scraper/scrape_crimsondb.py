"""
CrimsonDB.gg Scraper — Crimson Desert Game Database
=====================================================
Usage:
    python scrape_crimsondb.py              # scrape everything
    python scrape_crimsondb.py weapons      # scrape only weapons
    python scrape_crimsondb.py weapons armor bosses   # multiple
"""

import httpx
import time
import json
import sys
import hashlib
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from pathlib import Path

# ─── CONFIG ──────────────────────────────────────────────────────────────────

BASE_URL = "https://crimsondb.gg"
OUTPUT_DIR = Path(r"C:\Users\Aezaror\Desktop\Crimson desert\CrimsonDB_Scraped")
DELAY = 0.5
MAX_PAGINATION = 50

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.google.com/",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "cross-site",
    "Sec-Fetch-User": "?1",
}

# Confirmed CrimsonDB.gg endpoints (from user)
CATEGORIES = {
    "weapons":        "/weapons",
    "armor":          "/armor",
    "shields":        "/shields",
    "accessories":    "/accessories",
    "bosses":         "/bosses",
    "pets":           "/pets",
    "mounts":         "/mounts",
    "shops":          "/shops",
    "skill-kliff":    "/skill-tree/kliff",
    "skill-damiane":  "/skill-tree/damiane",
    "skill-oongka":   "/skill-tree/oongka",
    "quests":         "/quests",
    "faction-quests": "/faction-quests",
    "abyss-gears":    "/abyss-gears",
    # From sitemap discovery
    "ammunition":     "/ammunition",
    "consumables":    "/consumables",
    "materials":      "/materials",
    "miscellaneous":  "/miscellaneous",
    "mount-gear":     "/mount-gear",
    "tools":          "/tools",
    "char-kliff":     "/characters/kliff",
    "char-damiane":   "/characters/damiane",
    "char-oongka":    "/characters/oongka",
    "items":          "/items",
}


# ─── HTTP ────────────────────────────────────────────────────────────────────

def create_client():
    return httpx.Client(
        headers=HEADERS,
        follow_redirects=True,
        timeout=30.0,
        http2=True,
    )


def fetch(client, url, retries=3):
    for attempt in range(retries):
        try:
            time.sleep(DELAY)
            print(f"  [GET] {url}")
            resp = client.get(url)
            print(f"  [{resp.status_code}] {len(resp.text)} chars")
            if resp.status_code == 200:
                return resp
            if resp.status_code == 403 and attempt == 0:
                print("  ⚠ 403 — refreshing session...")
                client.get(BASE_URL)
                time.sleep(2)
                continue
            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", 30))
                print(f"  ⚠ 429 — waiting {wait}s...")
                time.sleep(wait)
                continue
            print(f"  ⚠ HTTP {resp.status_code}, retry {attempt+1}/{retries}")
            time.sleep(3)
        except Exception as e:
            print(f"  ✗ Error: {e}")
            time.sleep(5)
    return None


# ─── PARSERS ─────────────────────────────────────────────────────────────────

def html_hash(text):
    """Hash page body to detect duplicate pagination pages."""
    soup = BeautifulSoup(text, "html.parser")
    body = soup.find("body") or soup
    return hashlib.md5(body.get_text().encode()).hexdigest()


def parse_tables(html):
    soup = BeautifulSoup(html, "html.parser")
    results = []
    for table in soup.find_all("table"):
        headers = [th.get_text(strip=True) for th in table.find_all("th")]
        rows = []
        for tr in table.find_all("tr"):
            cells = tr.find_all("td")
            if not cells:
                continue
            row = {}
            for i, cell in enumerate(cells):
                key = headers[i] if i < len(headers) else f"col_{i}"
                link = cell.find("a")
                row[key] = cell.get_text(strip=True)
                if link and link.get("href"):
                    row[f"{key}_link"] = urljoin(BASE_URL, link["href"])
            rows.append(row)
        if rows:
            results.append({"headers": headers, "rows": rows})
    return results


def parse_cards(html):
    soup = BeautifulSoup(html, "html.parser")
    items = []
    keywords = ["card", "item", "entry", "row", "result", "list"]
    for card in soup.find_all(["div", "article", "li", "a"],
                               class_=lambda c: c and any(k in str(c).lower() for k in keywords)):
        item = {}
        # Try multiple name selectors
        for selector in [
            card.find(["h2", "h3", "h4", "h5"], class_=lambda c: c and "name" in str(c).lower()),
            card.find(["h2", "h3", "h4", "h5"], class_=lambda c: c and "title" in str(c).lower()),
            card.find(["span", "p"], class_=lambda c: c and "name" in str(c).lower()),
            card.find(["h2", "h3", "h4", "h5"]),
        ]:
            if selector:
                item["name"] = selector.get_text(strip=True)
                break

        # Get link from the card itself or child <a>
        if card.name == "a" and card.get("href"):
            item["link"] = urljoin(BASE_URL, card["href"])
        else:
            a = card.find("a", href=True)
            if a:
                item["link"] = urljoin(BASE_URL, a["href"])

        # Grab all text content as stats
        for el in card.find_all(["span", "div", "p", "td"],
                                 class_=lambda c: c and any(
                                     k in str(c).lower()
                                     for k in ["stat", "value", "detail", "info",
                                               "desc", "type", "rarity", "level"])):
            text = el.get_text(strip=True)
            if text and text != item.get("name"):
                cls = " ".join(el.get("class", []))
                item[cls or f"info_{len(item)}"] = text

        if item.get("name"):
            items.append(item)
    return items


def get_all_links(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    for a in soup.find_all("a", href=True):
        full = urljoin(base_url, a["href"])
        if urlparse(full).netloc == urlparse(base_url).netloc:
            links.add(full)
    return links


def get_clean_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["script", "style", "nav", "footer", "header", "svg"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def find_json(html):
    soup = BeautifulSoup(html, "html.parser")
    blobs = []

    # Next.js
    tag = soup.find("script", id="__NEXT_DATA__")
    if tag and tag.string:
        try:
            blobs.append(("__NEXT_DATA__", json.loads(tag.string)))
        except (json.JSONDecodeError, TypeError):
            pass

    # Nuxt
    for script in soup.find_all("script"):
        text = script.string or ""
        for marker in ["__NUXT__=", "__NUXT_DATA__=", "window.__data__="]:
            if marker in text:
                try:
                    raw = text.split(marker, 1)[1].strip().rstrip(";")
                    blobs.append(("nuxt", json.loads(raw)))
                except (json.JSONDecodeError, IndexError):
                    pass

    # JSON-LD
    for script in soup.find_all("script", type="application/ld+json"):
        if script.string:
            try:
                blobs.append(("json-ld", json.loads(script.string)))
            except (json.JSONDecodeError, TypeError):
                pass

    # Large inline JSON
    for script in soup.find_all("script"):
        text = (script.string or "").strip()
        if len(text) > 1000 and (text.startswith("{") or text.startswith("[")):
            try:
                blobs.append(("inline", json.loads(text)))
            except (json.JSONDecodeError, TypeError):
                pass

    return blobs


# ─── SCRAPE ONE CATEGORY ────────────────────────────────────────────────────

def scrape_category(client, name, path):
    print(f"\n{'='*60}")
    print(f"📦 {name.upper()}")
    print(f"{'='*60}")

    url = f"{BASE_URL}{path}"
    resp = fetch(client, url)
    if not resp:
        print(f"  ✗ Failed to load {url}")
        return None

    html = resp.text
    page1_hash = html_hash(html)

    data = {
        "category": name,
        "url": url,
        "tables": parse_tables(html),
        "cards": parse_cards(html),
        "json": find_json(html),
        "links": get_all_links(html, url),
        "detail_pages": [],
        "text": get_clean_text(html),
    }

    t_rows = sum(len(t["rows"]) for t in data["tables"])
    print(f"  ✓ {len(data['tables'])} tables ({t_rows} rows), "
          f"{len(data['cards'])} cards, {len(data['json'])} JSON blobs, "
          f"{len(data['links'])} links")

    # ── Pagination ──
    seen_hashes = {page1_hash}
    for page_num in range(2, MAX_PAGINATION + 1):
        tried_any = False
        for param in [f"?page={page_num}", f"?p={page_num}",
                      f"?offset={(page_num-1)*50}", f"?offset={(page_num-1)*100}"]:
            page_url = url + param
            page_resp = fetch(client, page_url)
            if not page_resp:
                continue

            h = html_hash(page_resp.text)
            if h in seen_hashes:
                print(f"  ⏹ Page {page_num} is duplicate, stopping pagination")
                tried_any = True
                break

            seen_hashes.add(h)
            p_tables = parse_tables(page_resp.text)
            p_cards = parse_cards(page_resp.text)
            p_json = find_json(page_resp.text)
            new_rows = sum(len(t["rows"]) for t in p_tables)

            if new_rows == 0 and len(p_cards) == 0:
                print(f"  ⏹ Page {page_num} empty, stopping pagination")
                tried_any = True
                break

            data["tables"].extend(p_tables)
            data["cards"].extend(p_cards)
            data["json"].extend(p_json)
            data["links"].update(get_all_links(page_resp.text, page_url))
            print(f"  ✓ Page {page_num}: +{new_rows} rows, +{len(p_cards)} cards")
            tried_any = True
            break  # found working param, go to next page number

        if not tried_any:
            break

    # ── API probing ──
    for api_url in [f"{url}.json", f"{url}?format=json",
                    f"{BASE_URL}/api/{name}", f"{BASE_URL}/api/v1/{name}",
                    f"{BASE_URL}/api/{name}?limit=9999"]:
        api_resp = fetch(client, api_url)
        if api_resp:
            try:
                data["json"].append(("api", api_resp.json()))
                print(f"  ✓ API hit: {api_url}")
            except (json.JSONDecodeError, TypeError):
                pass

    # ── Detail pages — scrape ALL linked subpages ──
    path_base = path.strip("/").split("/")[0]  # e.g. "weapons" from "/weapons"
    detail_links = sorted({
        lnk for lnk in data["links"]
        if path_base in lnk.lower() and lnk != url and lnk.rstrip("/") != url.rstrip("/")
    })

    if detail_links:
        print(f"\n  → Scraping {len(detail_links)} detail pages...")
        for idx, detail_url in enumerate(detail_links):
            print(f"  [{idx+1}/{len(detail_links)}] {detail_url}")
            d_resp = fetch(client, detail_url)
            if not d_resp:
                continue

            d_tables = parse_tables(d_resp.text)
            d_cards = parse_cards(d_resp.text)
            d_json = find_json(d_resp.text)
            d_text = get_clean_text(d_resp.text)

            data["tables"].extend(d_tables)
            data["cards"].extend(d_cards)
            data["json"].extend(d_json)
            data["detail_pages"].append({
                "url": detail_url,
                "tables": len(d_tables),
                "cards": len(d_cards),
                "text": d_text[:8000],
            })

    total_rows = sum(len(t["rows"]) for t in data["tables"])
    total_cards = len(data["cards"])
    total_details = len(data["detail_pages"])
    print(f"\n  📊 TOTAL: {total_rows} table rows, {total_cards} cards, "
          f"{total_details} detail pages, {len(data['json'])} JSON blobs")

    return data


# ─── MARKDOWN EXPORT ─────────────────────────────────────────────────────────

def to_markdown(data):
    if not data:
        return "# No data found\n"

    lines = [
        f"# CrimsonDB.gg — {data['category'].replace('-', ' ').title()}",
        f"",
        f"> Source: {data['url']}",
        f"> Scraped: {time.strftime('%Y-%m-%d %H:%M')}",
        f"",
    ]

    # Tables
    if data["tables"]:
        lines.append(f"## Tables ({len(data['tables'])} found, "
                     f"{sum(len(t['rows']) for t in data['tables'])} total rows)")
        lines.append("")
        for i, table in enumerate(data["tables"]):
            lines.append(f"### Table {i+1}")
            hdrs = table["headers"]
            if hdrs:
                lines.append("| " + " | ".join(hdrs) + " |")
                lines.append("| " + " | ".join(["---"] * len(hdrs)) + " |")
                for row in table["rows"]:
                    cells = [str(row.get(h, "")).replace("|", "\\|") for h in hdrs]
                    lines.append("| " + " | ".join(cells) + " |")
            else:
                for row in table["rows"]:
                    vals = [str(v).replace("|", "\\|") for k, v in row.items() if not k.endswith("_link")]
                    if vals:
                        if i == 0 and not any(l.startswith("|---") for l in lines[-5:]):
                            lines.append("| " + " | ".join(f"Col {j}" for j in range(len(vals))) + " |")
                            lines.append("| " + " | ".join(["---"] * len(vals)) + " |")
                        lines.append("| " + " | ".join(vals) + " |")
            lines.append("")

    # Cards
    if data["cards"]:
        lines.append(f"## Items ({len(data['cards'])} found)")
        lines.append("")
        for item in data["cards"]:
            name = item.get("name", "Unknown")
            link = item.get("link", "")
            lines.append(f"### {name}")
            if link:
                lines.append(f"- **Link:** {link}")
            for k, v in item.items():
                if k not in ("name", "link") and v:
                    lines.append(f"- **{k}:** {v}")
            lines.append("")

    # JSON
    if data["json"]:
        lines.append(f"## Embedded Data ({len(data['json'])} JSON blobs)")
        lines.append("")
        for source, blob in data["json"]:
            lines.append(f"### Source: {source}")
            lines.append("```json")
            j = json.dumps(blob, indent=2, ensure_ascii=False, default=str)
            if len(j) > 80000:
                lines.append(j[:80000])
                lines.append(f"... (truncated, {len(j)} total chars)")
            else:
                lines.append(j)
            lines.append("```")
            lines.append("")

    # Detail pages
    if data["detail_pages"]:
        lines.append(f"## Detail Pages ({len(data['detail_pages'])} scraped)")
        lines.append("")
        for dp in data["detail_pages"]:
            lines.append(f"### {dp['url']}")
            lines.append(f"Tables: {dp['tables']}, Cards: {dp['cards']}")
            lines.append("```")
            lines.append(dp["text"][:5000])
            lines.append("```")
            lines.append("")

    # Fallback: raw text
    if not data["tables"] and not data["cards"] and not data["json"] and not data["detail_pages"]:
        lines.append("## Raw Page Text")
        lines.append("")
        lines.append(data.get("text", "")[:30000])
        lines.append("")

    # Links
    if data["links"]:
        sorted_links = sorted(data["links"])
        lines.append(f"## All Internal Links ({len(sorted_links)})")
        lines.append("")
        for link in sorted_links:
            lines.append(f"- {link}")
        lines.append("")

    return "\n".join(lines)


# ─── MAIN ────────────────────────────────────────────────────────────────────

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    requested = sys.argv[1:] if len(sys.argv) > 1 else list(CATEGORIES.keys())
    client = create_client()

    # Establish session
    print("🌐 Establishing session...")
    homepage = fetch(client, BASE_URL)
    if homepage:
        print(f"  ✓ Session OK ({len(homepage.text)} chars)")
        # Save homepage JSON if any
        blobs = find_json(homepage.text)
        if blobs:
            hp_path = OUTPUT_DIR / "_homepage_data.json"
            with open(hp_path, "w", encoding="utf-8") as f:
                json.dump([{"source": s, "data": d} for s, d in blobs],
                          f, indent=2, ensure_ascii=False, default=str)
            print(f"  → Saved {len(blobs)} JSON blobs from homepage")

        # Save sitemap
        links = get_all_links(homepage.text, BASE_URL)
        sitemap_path = OUTPUT_DIR / "_sitemap.txt"
        with open(sitemap_path, "w", encoding="utf-8") as f:
            for link in sorted(links):
                f.write(link + "\n")
        print(f"  → {len(links)} links saved to _sitemap.txt")
    else:
        print("  ✗ Could not load homepage — continuing anyway")

    # Scrape categories
    summary = []
    for cat in requested:
        if cat not in CATEGORIES:
            print(f"\n⚠ Unknown: '{cat}'. Available: {', '.join(CATEGORIES.keys())}")
            continue

        data = scrape_category(client, cat, CATEGORIES[cat])
        if not data:
            summary.append(f"  ✗ {cat}: FAILED")
            continue

        # Save markdown
        md = to_markdown(data)
        md_path = OUTPUT_DIR / f"{cat}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md)

        # Save JSON
        if data["json"]:
            json_path = OUTPUT_DIR / f"{cat}_data.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump([{"source": s, "data": d} for s, d in data["json"]],
                          f, indent=2, ensure_ascii=False, default=str)

        rows = sum(len(t["rows"]) for t in data["tables"])
        cards = len(data["cards"])
        details = len(data["detail_pages"])
        summary.append(f"  ✓ {cat}: {rows} rows, {cards} cards, {details} details → {md_path.name}")

    # Summary
    print(f"\n{'='*60}")
    print(f"✓ SCRAPE COMPLETE")
    print(f"{'='*60}")
    for line in summary:
        print(line)
    print(f"\nOutput: {OUTPUT_DIR}")
    print(f"Files: {len(list(OUTPUT_DIR.glob('*')))}")

    client.close()


if __name__ == "__main__":
    main()

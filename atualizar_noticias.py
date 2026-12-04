#!/usr/bin/env python3
"""Atualiza notícias gamer públicas a partir de feeds RSS/Atom."""
from __future__ import annotations
import html, json, re, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET
BASE = Path(__file__).parent
OUTPUT = BASE / "noticias.json"
FEEDS = (("IGN", "https://feeds.feedburner.com/ign/all"), ("PC Gamer", "https://www.pcgamer.com/rss/"), ("Eurogamer", "https://www.eurogamer.net/feed"), ("The Verge", "https://www.theverge.com/rss/index.xml"))
HEADERS = {"User-Agent": "NotGamesKiko/1.0", "Accept": "application/rss+xml, application/atom+xml, application/xml"}
def local(tag): return tag.rsplit("}", 1)[-1].lower()
def text_for(node, names):
    for child in node.iter():
        if local(child.tag) in names and child.text and child.text.strip():
            return html.unescape(re.sub(r"<[^>]+>", " ", child.text)).strip()
    return ""
def fetch_feed(source, url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=15) as response: root = ET.fromstring(response.read(2000000))
    entries = [node for node in root.iter() if local(node.tag) in {"item", "entry"}]
    rows = []
    for entry in entries[:20]:
        title = text_for(entry, {"title"})
        link = ""
        for child in entry:
            if local(child.tag) == "link":
                link = child.attrib.get("href") or (child.text or "").strip()
                if link: break
        if not link: link = text_for(entry, {"guid", "id"})
        if title and link.startswith("https://"):
            rows.append({"titulo": title[:220], "resumo": text_for(entry, {"description", "summary", "content"})[:420], "link": link, "fonte": source, "publicado": text_for(entry, {"pubdate", "published", "updated", "date"})})
    return rows
def main():
    rows = {}
    for source, url in FEEDS:
        try:
            for item in fetch_feed(source, url): rows.setdefault(item["link"], item)
        except (urllib.error.URLError, TimeoutError, OSError, ET.ParseError, ValueError) as error: print(f"Aviso: {source} indisponível: {error}")
    payload = {"atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "noticias": list(rows.values())[:48]}
    if not payload["noticias"] and OUTPUT.exists():
        try: payload["noticias"] = json.loads(OUTPUT.read_text(encoding="utf-8")).get("noticias", [])
        except (OSError, json.JSONDecodeError, AttributeError): pass
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Notícias salvas: {len(payload['noticias'])}")
if __name__ == "__main__": main()
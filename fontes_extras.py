"""Fontes complementares de jogos grátis para o NotGames Kiko.

Feeds públicos: itch.io (RSS oficial) e feeds comunitários de ofertas
para Epic Games, Steam e GOG. Falhas isoladas não interrompem o GamerPower.
"""
from __future__ import annotations

import hashlib
import json
import html
import re
import urllib.error
import urllib.parse
import urllib.request
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

HEADERS = {
    "User-Agent": "NotGamesKiko/1.0 (+https://github.com/AlexReis01/jogos-gratis)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
}
FEEDS = (
    # Jogos permanentemente grátis ficam identificados e separados no site.
    ("itch.io", "PC, itch.io", "https://itch.io/games/newest/free.xml", True),
    ("Epic Games", "PC, Epic Games Store", "https://feed.eikowagenknecht.com/lootscraper_epic_game.xml", False),
    ("Free Games Finders", "PC, Free Games Finders", "https://steamcommunity.com/groups/freegamesfinders/rss/", False),
    ("GOG", "PC, GOG", "https://freegogpcgames.com/feed/", False),
)

# Jogos gratuitos 18+ verificados em páginas públicas do itch.io.
# Lista separada do RSS geral porque jogos NSFW podem não aparecer na descoberta comum.
ADULT_GAMES = (
    {
        "id": "itch-adult-kum3d", "titulo": "KUM3D",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://nacar3dx.itch.io/kum3d", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "Mundo social 3D gratuito para adultos (18+), jogável no navegador.",
        "fonte_url": "https://itch.io",
    },
    {
        "id": "itch-adult-milk-homestead", "titulo": "Milk Homestead — Demo",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://fleshforgestudio.itch.io/milk-homestead", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "Demo gratuita de uma visual novel adulta (18+).",
        "fonte_url": "https://itch.io",
    },
    {
        "id": "itch-adult-overwhored", "titulo": "Overwhored",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://outbreakgames.itch.io/overwhored", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "RPG adulto gratuito para Windows.",
        "fonte_url": "https://itch.io",
    },
    {
        "id": "itch-adult-h-goddess-anomaly", "titulo": "H-Goddess Anomaly — Demo",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://bayolume.itch.io/h-goddess-anomaly", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "Demo gratuita com classificação e tags adultas/NSFW.",
        "fonte_url": "https://itch.io",
    },
    {
        "id": "itch-adult-forgotten-realm", "titulo": "The Forgotten Realm — Chapter 1",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://adevoir.itch.io/the-forgotten-realm", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "Capítulo 1 gratuito; página indica Adults Only / NSFW 18+.",
        "fonte_url": "https://itch.io",
    },
    {
        "id": "itch-adult-dont-fear-jester", "titulo": "Don't Fear the Jester",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://ohnoanotherbutton.itch.io/dont-fear-the-jester", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "Jogo de cartas gratuito com conteúdo fetichista/NSFW.",
        "fonte_url": "https://itch.io",
    },
    {
        "id": "itch-adult-tickling-iris", "titulo": "Tickling Iris",
        "valor": "", "plataformas": "PC, itch.io", "fim": "", "imagem": "",
        "link": "https://shinlalala.itch.io/tickling-iris", "publicado": "", "tipo": "Game",
        "fonte": "itch.io", "gratuito_permanente": True, "genero": "Adultos",
        "descricao": "Jogo de animação gratuito marcado pelo criador como NSFW.",
        "fonte_url": "https://itch.io",
    },
)



def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def _child_text(element: ET.Element, names: set[str]) -> str:
    for child in element.iter():
        if _local_name(child.tag) in names and child.text and child.text.strip():
            return child.text.strip()
    return ""


def _find_image(element: ET.Element, description: str) -> str:
    for child in element.iter():
        name = _local_name(child.tag)
        value = child.attrib.get("url") or child.attrib.get("href")
        if value and name in {"thumbnail", "content", "enclosure"}:
            media_type = child.attrib.get("type", "")
            if name != "enclosure" or media_type.startswith("image/") or not media_type:
                if value.startswith("https://"):
                    return value
    match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', html.unescape(description), re.I)
    if match:
        value = html.unescape(match.group(1).strip())
        if value.startswith("https://"):
            return value
    return ""


def _extract_meta_image(page_html: str, page_url: str) -> str:
    """Extrai a imagem Open Graph/Twitter de uma página de oferta."""
    for tag in re.findall(r"<meta\b[^>]*>", page_html, flags=re.I):
        attrs = {
            key.lower(): html.unescape(value)
            for key, _, value in re.findall(
                r"""([\w:-]+)\s*=\s*(['"])(.*?)\2""", tag, flags=re.I
            )
        }
        marker = (attrs.get("property") or attrs.get("name") or "").lower()
        if marker in {"og:image", "og:image:url", "twitter:image", "twitter:image:src"}:
            candidate = urllib.parse.urljoin(page_url, attrs.get("content", "").strip())
            parsed = urllib.parse.urlparse(candidate)
            if parsed.scheme == "https" and parsed.netloc:
                return candidate
    return ""


def _fetch_page_image(page_url: str) -> str:
    """Busca a capa na página do jogo, com limite de tempo e tamanho."""
    request = urllib.request.Request(page_url, headers=HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            page_html = response.read(1_000_000).decode("utf-8", errors="replace")
        return _extract_meta_image(page_html, page_url)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return ""


def _published_date(element: ET.Element) -> datetime | None:
    raw = _child_text(element, {"pubdate", "published", "updated", "date"})
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            value = parsedate_to_datetime(raw)
        except (TypeError, ValueError, OverflowError):
            return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def parse_feed(xml_text: str, source: str, platforms: str, permanent_free: bool = False,
               now: datetime | None = None) -> list[dict]:
    """Converte RSS/Atom em ofertas no formato usado pelo catálogo."""
    now = now or datetime.now(timezone.utc)
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    entries = [node for node in root.iter() if _local_name(node.tag) in {"item", "entry"}]
    offers = []
    for entry in entries:
        title = _child_text(entry, {"title"})
        link = ""
        for child in entry:
            if _local_name(child.tag) == "link":
                link = child.attrib.get("href") or (child.text or "").strip()
                if link:
                    break
        if not link:
            link = _child_text(entry, {"guid", "id"})
        link = html.unescape(link.strip())
        parsed = urllib.parse.urlparse(link)
        if not title or parsed.scheme != "https" or not parsed.netloc:
            continue
        published = _published_date(entry)
        # Feeds comunitários de promoções podem manter itens antigos; não
        # reapresentamos posts sem prazo publicados há mais de 30 dias.
        if not permanent_free and published and published < now - timedelta(days=30):
            continue
        description = " ".join((child.text or "") for child in entry.iter()
                               if _local_name(child.tag) in {"description", "encoded", "summary", "content"})
        clean_title = html.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        item_platforms = platforms
        if source == "Free Games Finders":
            hint = (clean_title + " " + description).casefold()
            if "epic games" in hint or "epic store" in hint:
                item_platforms = "PC, Epic Games Store"
            elif "gog" in hint:
                item_platforms = "PC, GOG"
            elif "steam" in hint or "fanatical" in hint:
                item_platforms = "PC, Steam"
        image = _find_image(entry, description)
        identifier = hashlib.sha256(link.encode("utf-8")).hexdigest()[:16]
        offers.append({
            "id": f"{source.lower().replace(' ', '-')}-{identifier}",
            "titulo": clean_title,
            "valor": "",
            "plataformas": item_platforms,
            "fim": "",
            "imagem": image,
            "link": link,
            "publicado": published.isoformat(timespec="seconds") if published else "",
            "tipo": "Game",
            "fonte": source,
            "gratuito_permanente": bool(permanent_free),
            "fonte_url": urllib.parse.urlunparse((parsed.scheme, parsed.netloc, "", "", "", "")),
        })
    return offers



def _populate_missing_images(offers: list[dict]) -> list[dict]:
    """Preenche capas ausentes consultando a imagem Open Graph da página do jogo."""
    for offer in offers:
        if not offer.get("imagem") and offer.get("link"):
            offer["imagem"] = _fetch_page_image(offer["link"])
    return offers


def parse_itch_adult_listing(page_html: str) -> list[dict]:
    """Converte cartões do catálogo gratuito NSFW do itch.io em jogos adultos."""
    from html.parser import HTMLParser

    class Parser(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.depth = 0
            self.card = None
            self.cards = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            classes = set((attrs.get("class") or "").split())
            if self.card is None:
                if tag == "div" and "game_cell" in classes:
                    self.card = {"depth": 1, "title": "", "link": "", "image": "", "text": [], "anchor": False}
                    self.depth = 1
                return
            if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
                self.depth += 1
            if tag == "a":
                href = html.unescape(attrs.get("href") or "")
                parsed = urllib.parse.urlparse(urllib.parse.urljoin("https://itch.io", href))
                host = (parsed.hostname or "").lower()
                if not self.card["link"] and host.endswith(".itch.io") and parsed.scheme == "https":
                    self.card["link"] = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", "", ""))
                    self.card["anchor"] = True
            elif tag == "img" and not self.card["image"]:
                candidate = (attrs.get("data-lazy_src") or attrs.get("data-src") or attrs.get("src") or "").strip()
                if candidate.startswith("//"):
                    candidate = "https:" + candidate
                elif candidate.startswith("/"):
                    candidate = urllib.parse.urljoin("https://itch.io", candidate)
                if candidate.startswith("https://"):
                    self.card["image"] = candidate

        def handle_data(self, data):
            if self.card is None:
                return
            value = " ".join(data.split())
            if value:
                self.card["text"].append(value)
                ignored_labels = {"gif", "video", "demo", "add to collection", "play in browser", "download now", "download", "more information", "view all", "follow"}
                if self.card["anchor"] and not self.card["title"] and value.casefold() not in ignored_labels:
                    self.card["title"] = value

        def handle_endtag(self, tag):
            if self.card is None:
                return
            if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
                self.depth -= 1
            if self.depth <= 0:
                card = self.card
                title = card["title"].strip()
                link = card["link"]
                if title and link:
                    description = " ".join(dict.fromkeys(
                        part for part in card["text"] if part and part != title
                    ))
                    identifier = hashlib.sha256(link.encode("utf-8")).hexdigest()[:16]
                    self.cards.append({
                        "id": f"itch-adult-{identifier}",
                        "titulo": title,
                        "valor": "",
                        "plataformas": "PC, itch.io",
                        "fim": "",
                        "imagem": card["image"],
                        "link": link,
                        "publicado": "",
                        "tipo": "Game",
                        "fonte": "itch.io",
                        "gratuito_permanente": True,
                        "genero": "Adultos",
                        "descricao": description[:500] or "Jogo gratuito marcado como NSFW pelo itch.io.",
                        "tags": ["NSFW", "Adultos"],
                        "fonte_url": "https://itch.io/games/free/tag-nsfw",
                    })
                self.card = None
                self.depth = 0

    parser = Parser()
    parser.feed(page_html)
    unique = {}
    for offer in parser.cards:
        unique[offer["link"]] = offer
    return list(unique.values())


def fetch_itch_adult_games(max_pages: int = 8) -> list[dict]:
    """Descobre jogos gratuitos NSFW além da lista curada, com paginação limitada."""
    discovered = {}
    for page in range(1, max(1, min(int(max_pages), 10)) + 1):
        query = urllib.parse.urlencode({"sort": "date", "page": page})
        url = "https://itch.io/games/free/tag-nsfw?" + query
        request = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                page_html = response.read(2_500_000).decode("utf-8", errors="replace")
            rows = parse_itch_adult_listing(page_html)
            if not rows:
                print(f"itch.io NSFW: página {page} sem cartões; encerrando paginação.")
                break
            for offer in rows:
                discovered[offer["link"]] = offer
            print(f"itch.io NSFW: página {page}, {len(rows)} jogo(s) encontrados.")
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            print(f"AVISO: descoberta itch.io NSFW indisponível na página {page} ({error}).")
            break
    return list(discovered.values())



def parse_steam_search_results(payload: dict) -> list[str]:
    """Extrai IDs de jogos da resposta JSON da busca da loja Steam."""
    if not isinstance(payload, dict):
        return []
    fragment = payload.get("results_html") or payload.get("results") or ""
    if isinstance(fragment, list):
        return list(dict.fromkeys(str(item.get("id")) for item in fragment
                                  if isinstance(item, dict) and str(item.get("id", "")).isdigit()))
    if not isinstance(fragment, str):
        return []
    ids = re.findall(r'data-ds-appid="(\d+)"', fragment)
    if not ids:
        ids = re.findall(r'data-ds-itemkey="App_(\d+)"', fragment)
    return list(dict.fromkeys(ids))


def parse_steam_adult_appdetails(appid: str, payload: dict) -> dict | None:
    """Aceita apenas jogos grátis com descritores sexuais adultos oficiais da Steam."""
    if not isinstance(payload, dict):
        return None
    result = payload.get(str(appid), {})
    if not isinstance(result, dict) or not result.get("success"):
        return None
    data = result.get("data") or {}
    if data.get("type") != "game" or data.get("is_free") is not True:
        return None
    descriptors = (data.get("content_descriptors") or {}).get("ids") or []
    if not any(int(value) in {3, 4} for value in descriptors if str(value).isdigit()):
        return None
    title = (data.get("name") or "").strip()
    if not title:
        return None
    identifier = hashlib.sha256(f"steam:{appid}".encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"steam-adult-{identifier}",
        "titulo": title,
        "valor": "",
        "plataformas": "PC, Steam",
        "fim": "",
        "imagem": data.get("header_image") or "",
        "link": f"https://store.steampowered.com/app/{appid}/",
        "publicado": "",
        "tipo": "Game",
        "fonte": "Steam",
        "gratuito_permanente": True,
        "genero": "Adultos",
        "descricao": (data.get("short_description") or
                      "Jogo gratuito com classificação sexual para adultos confirmada pela Steam.")[:500],
        "screenshots": [
            {"url": shot.get("path_full")}
            for shot in (data.get("screenshots") or [])
            if isinstance(shot, dict) and str(shot.get("path_full", "")).startswith("https://")
        ][:12],
        "desenvolvedores": data.get("developers") or [],
        "publicadoras": data.get("publishers") or [],
        "lancamento": (data.get("release_date") or {}).get("date", ""),
        "idiomas": re.sub(r"<[^>]+>", " ", data.get("supported_languages") or "").strip()[:300],
        "categorias": [
            item.get("description", "") for item in (data.get("categories") or [])
            if isinstance(item, dict) and item.get("description")
        ][:12],
        "tags": ["Adultos", "18+", "Steam"],
        "fonte_url": f"https://store.steampowered.com/app/{appid}/",
    }


def fetch_steam_adult_games(max_pages_per_descriptor: int = 3, max_games: int = 60) -> list[dict]:
    """Descobre jogos Steam grátis com descritores 18+ (3/4), confirmando cada app."""
    found = {}
    checked = set()
    for descriptor in (3, 4):
        for page in range(max(1, min(int(max_pages_per_descriptor), 3))):
            params = urllib.parse.urlencode({
                "query": "",
                "start": page * 50,
                "count": 50,
                "dynamic_data": "",
                "sort_by": "_ASC",
                "filter": "free",
                "category1": 998,
                "descids[]": descriptor,
                "infinite": 1,
                "cc": "br",
                "l": "brazilian",
                "json": 1,
            })
            url = "https://store.steampowered.com/search/results/?" + params
            request = urllib.request.Request(url, headers=HEADERS)
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    payload = json.loads(response.read(2_500_000).decode("utf-8", errors="replace"))
                appids = parse_steam_search_results(payload)
                if not appids:
                    break
                for appid in appids:
                    if appid in checked:
                        continue
                    checked.add(appid)
                    details_url = (
                        "https://store.steampowered.com/api/appdetails?"
                        + urllib.parse.urlencode({"appids": appid, "cc": "br", "l": "brazilian"})
                    )
                    details_request = urllib.request.Request(details_url, headers=HEADERS)
                    try:
                        with urllib.request.urlopen(details_request, timeout=15) as response:
                            details = json.loads(response.read(1_500_000).decode("utf-8", errors="replace"))
                        offer = parse_steam_adult_appdetails(appid, details)
                        if offer:
                            found[offer["link"]] = offer
                    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as error:
                        print(f"AVISO: detalhes Steam indisponíveis para app {appid} ({error}).")
                    if len(found) >= max(1, min(int(max_games), 60)):
                        break
                    time.sleep(0.15)
                print(f"Steam Adultos: descritor {descriptor}, página {page + 1}, "
                      f"{len(appids)} app(s) avaliados.")
                if len(found) >= max(1, min(int(max_games), 60)):
                    break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as error:
                print(f"AVISO: busca Steam Adultos indisponível (descritor {descriptor}, página {page + 1}): {error}.")
                break
        if len(found) >= max(1, min(int(max_games), 60)):
            break
    print(f"Steam Adultos: {len(found)} jogo(s) grátis confirmados pelos descritores 3/4.")
    return list(found.values())


def fetch_extra_offers() -> list[dict]:
    """Consulta feeds complementares; uma fonte fora do ar não derruba as demais."""
    all_offers: list[dict] = _populate_missing_images([dict(offer) for offer in ADULT_GAMES])
    discovered_adults = fetch_itch_adult_games()
    known_adult_links = {offer["link"].rstrip("/") for offer in all_offers}
    added_adults = 0
    for offer in discovered_adults:
        if offer["link"].rstrip("/") not in known_adult_links:
            all_offers.append(offer)
            known_adult_links.add(offer["link"].rstrip("/"))
            added_adults += 1
    steam_adults = fetch_steam_adult_games()
    added_steam_adults = 0
    for offer in steam_adults:
        if offer["link"].rstrip("/") not in known_adult_links:
            all_offers.append(offer)
            known_adult_links.add(offer["link"].rstrip("/"))
            added_steam_adults += 1
    adult_with_images = sum(bool(offer["imagem"]) for offer in all_offers)
    print(
        f"Fonte itch.io Adultos: {len(all_offers)} jogo(s) no total "
        f"({len(ADULT_GAMES)} curados + {added_adults} itch.io + {added_steam_adults} Steam), "
        f"{adult_with_images} com capa."
    )
    for source, platforms, url, permanent_free in FEEDS:
        request = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                xml_text = response.read().decode("utf-8", errors="replace")
            offers = parse_feed(xml_text, source, platforms, permanent_free)
            # Alguns feeds omitem a capa. Nesse caso, tenta obter og:image na
            # própria página da oferta; falhas individuais não descartam o jogo.
            for offer in offers:
                if not offer["imagem"]:
                    offer["imagem"] = _fetch_page_image(offer["link"])
            with_images = sum(bool(offer["imagem"]) for offer in offers)
            print(f"Fonte {source}: {len(offers)} oferta(s), {with_images} com capa.")
            all_offers.extend(offers)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            print(f"AVISO: fonte {source} indisponível ({error}); seguindo com as outras.")
    return all_offers

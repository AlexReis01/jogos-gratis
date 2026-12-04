"""Fontes complementares de jogos grátis para o NotGames Kiko.

Feeds públicos: itch.io (RSS oficial) e feeds comunitários de ofertas
para Epic Games, Steam e GOG. Falhas isoladas não interrompem o GamerPower.
"""
from __future__ import annotations

import hashlib
import html
import re
import urllib.error
import urllib.parse
import urllib.request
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


def fetch_extra_offers() -> list[dict]:
    """Consulta feeds complementares; uma fonte fora do ar não derruba as demais."""
    all_offers: list[dict] = _populate_missing_images([dict(offer) for offer in ADULT_GAMES])
    adult_with_images = sum(bool(offer["imagem"]) for offer in all_offers)
    print(f"Fonte itch.io Adultos: {len(ADULT_GAMES)} jogo(s), {adult_with_images} com capa.")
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

#!/usr/bin/env python3
"""Atualiza o catálogo NotGames Kiko e envia alertas sem apagar dados válidos.

Fonte: GamerPower API (https://www.gamerpower.com/api-read).
A API exige atribuição com link para GamerPower.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fontes_extras import fetch_extra_offers, _populate_missing_images

BASE = Path(__file__).parent
CONFIG_FILE = BASE / "config.json"
SEEN_FILE = BASE / "vistos.json"
DATA_FILE = BASE / "data.json"
API = "https://www.gamerpower.com/api/filter"
NTFY = "https://ntfy.sh"
MAX_VISTOS = 1500
USER_AGENT = "NotGamesKiko/1.0 (+https://github.com/AlexReis01/jogos-gratis)"


class FeedError(RuntimeError):
    """A fonte respondeu com dados inválidos; o último catálogo deve ser preservado."""


def request_json(url: str, payload: dict[str, Any] | None = None) -> Any:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    request = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        # GamerPower usa 201 para indicar que não há resultados para um filtro.
        if error.code == 201 and payload is None:
            return []
        raise
    if not raw.strip():
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise FeedError("A API retornou conteúdo que não é JSON válido.") from error


def parse_datetime(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text or text.lower() in {"n/a", "na", "none", "null", "tba"}:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None
    if parsed.tzinfo is None:
        # GamerPower publica datas em UTC.
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def valid_https_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    try:
        parsed = urllib.parse.urlparse(value)
    except ValueError:
        return None
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    if parsed.username or parsed.password:
        return None
    if parsed.hostname.lower() not in {"gamerpower.com", "www.gamerpower.com"}:
        return None
    if parsed.path.rstrip("/").lower() in {"", "/open/n-a", "/open/na", "/open/none", "/n-a", "/na", "/none"}:
        return None
    return value


def extract_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        if payload.get("status") == 0:
            return []
        rows = payload.get("giveaways", payload.get("data", payload.get("results")))
        if rows is None:
            raise FeedError("A resposta da GamerPower não contém a lista de ofertas esperada.")
    else:
        raise FeedError("Formato inesperado recebido da GamerPower.")
    if not isinstance(rows, list):
        raise FeedError("A lista de ofertas recebida não é válida.")
    if any(not isinstance(row, dict) for row in rows):
        raise FeedError("A API retornou uma oferta em formato inválido.")
    return rows


def normalize_offer(raw: dict[str, Any], now: datetime | None = None) -> dict[str, Any] | None:
    now = now or datetime.now(timezone.utc)
    title = str(raw.get("title") or raw.get("titulo") or "").strip()
    offer_id = str(raw.get("id") or "").strip()
    if not title or not offer_id:
        return None

    status = str(raw.get("status") or "active").strip().lower()
    if status not in {"active", "live", "1", "true"}:
        return None

    end_raw = raw.get("end_date") or raw.get("fim")
    end = parse_datetime(end_raw)
    if end and end <= now:
        return None

    # A API pode devolver um redirect quebrado (ex.: /open/n-a).
    # Nesse caso, só usamos a página de detalhes válida da própria GamerPower.
    link = valid_https_url(raw.get("open_giveaway_url") or raw.get("link"))
    if not link:
        link = valid_https_url(raw.get("gamerpower_url") or raw.get("url"))
    if not link:
        return None

    image = raw.get("thumbnail") or raw.get("image") or raw.get("imagem")
    image_url = valid_https_url(image)
    platforms = str(raw.get("platforms") or raw.get("plataformas") or "").strip()
    kind = str(raw.get("type") or raw.get("tipo") or "Game").strip()
    worth = str(raw.get("worth") or raw.get("valor") or "").strip()

    return {
        "id": offer_id,
        "titulo": title,
        "valor": worth if worth and worth.lower() != "n/a" else "",
        "plataformas": platforms,
        "fim": end.isoformat(timespec="seconds").replace("+00:00", "Z") if end else "",
        "imagem": image_url or "",
        "link": link,
        "publicado": str(raw.get("published_date") or raw.get("publicado") or "").strip(),
        "tipo": kind,
        "fonte": "GamerPower",
        "fonte_url": "https://www.gamerpower.com",
    }


def fetch_offers(config: dict[str, Any]) -> list[dict[str, Any]]:
    platforms = config.get("plataformas", ["steam", "epic-games-store", "gog"])
    kinds = config.get("tipos", ["game", "loot", "beta"])
    if not isinstance(platforms, list) or not platforms:
        raise FeedError("Configure ao menos uma plataforma em config.json.")
    if not isinstance(kinds, list) or not kinds:
        raise FeedError("Configure ao menos um tipo em config.json.")

    # A rota /filter exige listas separadas por ponto: steam.gog.epic-games-store
    # e game.loot.beta. Espaços produzem filtro inválido e catálogo vazio.
    params = {
        "platform": ".".join(str(value).strip() for value in platforms),
        "type": ".".join(str(value).strip() for value in kinds),
    }
    url = f"{API}?{urllib.parse.urlencode(params)}"
    rows = extract_rows(request_json(url))
    now = datetime.now(timezone.utc)
    normalized: dict[str, dict[str, Any]] = {}
    for row in rows:
        offer = normalize_offer(row, now)
        if offer:
            normalized[offer["id"]] = offer
    return sorted(
        normalized.values(),
        key=lambda offer: (offer.get("publicado") or "", offer["titulo"].casefold()),
        reverse=True,
    )


def enrich_catalog_images(offers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tenta obter a capa de toda oferta do catálogo que ainda não tenha imagem."""
    missing_before = sum(not offer.get("imagem") for offer in offers)
    enriched = _populate_missing_images(offers)
    recovered = missing_before - sum(not offer.get("imagem") for offer in enriched)
    print(f"Capas: {recovered}/{missing_before} imagens recuperadas; ofertas sem capa restantes: {missing_before - recovered}.")
    return enriched



def add_first_seen_dates(offers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Registra quando cada jogo entrou no catálogo sem alterar sua data em execuções futuras."""
    previous_by_key: dict[str, dict[str, Any]] = {}
    if DATA_FILE.exists():
        try:
            previous = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            previous_offers = previous.get("jogos", []) if isinstance(previous, dict) else []
            for item in previous_offers:
                if not isinstance(item, dict):
                    continue
                for key in (item.get("id"), item.get("link")):
                    if key:
                        previous_by_key[str(key)] = item
        except (OSError, json.JSONDecodeError):
            pass

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for offer in offers:
        previous = previous_by_key.get(str(offer.get("id") or "")) or previous_by_key.get(str(offer.get("link") or ""))
        first_seen = (previous or {}).get("data_adicionado") or (previous or {}).get("publicado") or offer.get("data_adicionado")
        offer["data_adicionado"] = first_seen or now
    return offers


def merge_preserved_permanent_offers(offers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mantém jogos marcados como permanentemente grátis entre atualizações do feed."""
    if not DATA_FILE.exists():
        return offers
    try:
        previous = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return offers
    previous_offers = previous.get("jogos") if isinstance(previous, dict) else None
    if not isinstance(previous_offers, list):
        return offers

    merged: dict[str, dict[str, Any]] = {}
    for offer in offers:
        if isinstance(offer, dict) and offer.get("id") is not None:
            merged[str(offer["id"])] = offer

    preserved = 0
    for offer in previous_offers:
        if not isinstance(offer, dict) or offer.get("gratuito_permanente") is not True:
            continue
        offer_id = offer.get("id")
        if offer_id is None:
            continue
        key = str(offer_id)
        if key not in merged:
            merged[key] = offer
            preserved += 1

    if preserved:
        print(f"Catálogo protegido: {preserved} jogo(s) permanentemente grátis preservado(s) fora do feed.")
    return list(merged.values())


def guard_empty_catalog(offers: list[dict[str, Any]]) -> None:
    """Preserva o último catálogo quando a fonte retorna zero ofertas inesperadamente."""
    if offers or not DATA_FILE.exists():
        return
    try:
        previous = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    if isinstance(previous, dict) and isinstance(previous.get("jogos"), list) and previous["jogos"]:
        raise FeedError("A fonte retornou zero ofertas; o catálogo anterior foi preservado.")


def save_site(offers: list[dict[str, Any]]) -> None:
    old: dict[str, Any] = {}
    if DATA_FILE.exists():
        try:
            old = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            old = {}
    # Este campo representa a última verificação bem-sucedida, mesmo quando
    # nenhuma oferta mudou. Assim o horário visível no site continua atualizado.
    updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    DATA_FILE.write_text(
        json.dumps({"atualizado": updated_at, "jogos": offers}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_seen() -> list[str]:
    if not SEEN_FILE.exists():
        return []
    try:
        data = json.loads(SEEN_FILE.read_text(encoding="utf-8"))
        return [str(value) for value in data] if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def send_notification(topic: str, title: str, message: str, click_url: str | None = None) -> None:
    payload: dict[str, Any] = {
        "topic": topic,
        "title": title,
        "message": message,
        "tags": ["video_game"],
    }
    if click_url:
        payload["click"] = click_url
    request_json(NTFY, payload)


def run() -> None:
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    topic = os.environ.get("NTFY_TOPIC") or config.get("ntfy_topic")
    if topic == "TROQUE-POR-UM-NOME-SECRETO":
        topic = None
    if "--teste" in sys.argv:
        if not topic or topic == "TROQUE-POR-UM-NOME-SECRETO":
            raise SystemExit("Configure o segredo NTFY_TOPIC para testar notificações.")
        send_notification(topic, "Teste NotGames Kiko", "As notificações estão funcionando!")
        print("Notificação de teste enviada.")
        return

    # Falha na fonte interrompe a execução antes de tocar em data.json/vistos.json.
    # Isso impede que um erro temporário apague o catálogo ou marque tudo como visto.
    offers = fetch_offers(config)
    # Mantém o GamerPower e complementa com feeds de Epic, Steam, GOG e itch.io.
    extra_offers = fetch_extra_offers()
    known = {(offer.get("titulo", "").casefold(), offer.get("plataformas", "").casefold()) for offer in offers}
    for offer in extra_offers:
        key = (offer.get("titulo", "").casefold(), offer.get("plataformas", "").casefold())
        if key not in known:
            offers.append(offer)
            known.add(key)
    # Preserva jogos permanentemente grátis já publicados, mesmo quando o RSS
    # do itch.io deixa de incluí-los temporariamente ou limita a quantidade de itens.
    offers = merge_preserved_permanent_offers(offers)
    # Garante uma tentativa de capa para toda oferta que chegar ao catálogo,
    # inclusive as vindas da GamerPower, não apenas dos feeds complementares.
    offers = enrich_catalog_images(offers)
    offers = add_first_seen_dates(offers)
    offers.sort(key=lambda offer: (offer.get("publicado") or offer.get("data_adicionado") or "", offer.get("titulo", "").casefold()), reverse=True)
    guard_empty_catalog(offers)
    seen = load_seen()
    first_run = not SEEN_FILE.exists()
    silent_first_run = first_run and config.get("primeira_execucao_silenciosa", True)
    # Na primeira execução com fontes extras, importa o catálogo sem disparar
    # dezenas de alertas antigos de uma só vez. Novas ofertas futuras serão avisadas.
    extra_marker = "__fontes_extras_inicializadas__"
    if extra_marker not in seen:
        seen.extend(offer["id"] for offer in offers if offer.get("fonte") != "GamerPower")
        seen.append(extra_marker)
    seen_ids = set(seen)
    new_offers = [offer for offer in offers if offer["id"] not in seen_ids]

    save_site(offers)
    # Marca cada ID apenas depois do envio confirmado. Se ntfy falhar no meio
    # do lote, os alertas já enviados não se repetem na próxima execução.
    for offer in reversed(new_offers):
        if topic and not silent_first_run:
            end_label = offer.get("fim") or "prazo não informado"
            message = (
                f'{offer.get("plataformas") or "Plataforma não informada"}\n'
                f'Valor original: {offer.get("valor") or "não informado"}\n'
                f'Prazo: {end_label}\nFonte: GamerPower'
            )
            try:
                send_notification(topic, f'Grátis: {offer["titulo"]}', message, offer["link"])
                print("Avisado:", offer["titulo"])
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                # Falha no provedor de notificações nunca deve impedir a publicação
                # do catálogo. O ID fica pendente para uma tentativa posterior.
                print(f"AVISO: notificação não enviada ({error}); catálogo será publicado.")
                continue
        seen.append(offer["id"])
        seen = list(dict.fromkeys(seen))[-MAX_VISTOS:]
        SEEN_FILE.write_text(
            json.dumps(seen, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if not new_offers:
        SEEN_FILE.write_text(
            json.dumps(list(dict.fromkeys(seen))[-MAX_VISTOS:], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"{len(offers)} oferta(s) válidas; {len(new_offers)} novidade(s).")


if __name__ == "__main__":
    try:
        run()
    except (FeedError, urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        sys.exit(1)

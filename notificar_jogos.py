#!/usr/bin/env python3
"""Busca jogos grátis nas plataformas escolhidas, atualiza o site (data.json)
e avisa no iPhone via ntfy quando aparece algo novo.

Fonte dos dados: GamerPower (https://www.gamerpower.com) - API gratuita.
Uso:  python notificar_jogos.py            -> atualiza o site e notifica novidades
      python notificar_jogos.py --teste    -> envia uma notificação de teste
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent
CONFIG_FILE = BASE / "config.json"
SEEN_FILE = BASE / "vistos.json"
DATA_FILE = BASE / "data.json"
API = "https://www.gamerpower.com/api/filter"
NTFY = "https://ntfy.sh"
MAX_VISTOS = 500


def http_json(url, data=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers={"Content-Type": "application/json", "User-Agent": "jogos-gratis-notificador"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code in (201, 404):  # a API usa isso para "nada encontrado"
            return []
        raise
    return json.loads(body) if body.strip() else []


def buscar_promocoes(plataformas, tipos):
    params = {"platform": ".".join(plataformas), "type": ".".join(tipos), "sort-by": "date"}
    dados = http_json(f"{API}?{urllib.parse.urlencode(params)}")
    # Quando não há resultados a API devolve um objeto com "status": 0
    lista = dados if isinstance(dados, list) else []
    return [g for g in lista if g.get("status", "Active") == "Active"]


def link_de(g):
    return g.get("open_giveaway_url") or g.get("open_giveaway") or g.get("gamerpower_url")


def salvar_site(jogos):
    """Grava data.json; só muda a data de atualização se o conteúdo mudou."""
    itens = [
        {
            "id": g.get("id"),
            "titulo": g.get("title"),
            "valor": g.get("worth"),
            "plataformas": g.get("platforms"),
            "fim": g.get("end_date"),
            "imagem": g.get("thumbnail") or g.get("image"),
            "link": link_de(g),
            "publicado": g.get("published_date"),
            "tipo": g.get("type"),
        }
        for g in jogos
    ]
    atual = {"atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "jogos": itens}
    if DATA_FILE.exists():
        antigo = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if antigo.get("jogos") == itens:
            atual["atualizado"] = antigo.get("atualizado", atual["atualizado"])
    DATA_FILE.write_text(json.dumps(atual, ensure_ascii=False, indent=1), encoding="utf-8")


def carregar_vistos():
    if SEEN_FILE.exists():
        return json.loads(SEEN_FILE.read_text(encoding="utf-8"))
    return []


def enviar(topico, titulo, mensagem, link=None):
    payload = {"topic": topico, "title": titulo, "message": mensagem, "tags": ["video_game"]}
    if link:
        payload["click"] = link
    http_json(NTFY, payload)


def main():
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    topico = os.environ.get("NTFY_TOPIC") or config.get("ntfy_topic")
    if not topico or topico == "TROQUE-POR-UM-NOME-SECRETO":
        sys.exit("Defina o tópico do ntfy no config.json ou na variável NTFY_TOPIC.")

    if "--teste" in sys.argv:
        enviar(topico, "Teste", "As notificações de jogos grátis estão funcionando!")
        print("Notificação de teste enviada.")
        return

    plataformas = config.get("plataformas", ["steam", "epic-games-store", "gog"])
    tipos = config.get("tipos", ["game"])
    primeira_vez = not SEEN_FILE.exists()
    silenciosa = primeira_vez and config.get("primeira_execucao_silenciosa", True)
    vistos = carregar_vistos()

    jogos = buscar_promocoes(plataformas, tipos)
    salvar_site(jogos)

    novos = [g for g in jogos if g.get("id") not in vistos]
    for g in reversed(novos):  # do mais antigo para o mais novo
        if not silenciosa:
            msg = (
                f"{g.get('platforms', '')}\nValia {g.get('worth', 'N/A')}. "
                f"Termina: {g.get('end_date', 'N/A')}\nFonte: GamerPower"
            )
            enviar(topico, f"Grátis: {g.get('title', 'Jogo')}", msg, link_de(g))
            print("Notificado:", g.get("title"))
        vistos.append(g["id"])

    SEEN_FILE.write_text(json.dumps(vistos[-MAX_VISTOS:]), encoding="utf-8")
    print(f"{len(jogos)} jogo(s) no site, {len(novos)} novidade(s)" + (" (1ª execução, sem avisos)." if silenciosa else "."))


if __name__ == "__main__":
    main()

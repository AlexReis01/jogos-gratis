import unittest
import json
from unittest.mock import patch
import urllib.parse
from datetime import datetime, timezone

from notificar_jogos import extract_rows, normalize_offer, parse_datetime, valid_https_url, fetch_offers, guard_empty_catalog, FeedError, enrich_catalog_images, merge_preserved_permanent_offers, add_first_seen_dates


NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


class OfferValidationTests(unittest.TestCase):
    def sample(self, **changes):
        item = {
            "id": 123,
            "title": "Jogo de teste",
            "status": "Active",
            "end_date": "2026-12-10 23:59:00",
            "open_giveaway_url": "https://www.gamerpower.com/open/jogo-de-teste",
            "gamerpower_url": "https://www.gamerpower.com/jogo-de-teste",
            "platforms": "PC, Steam",
            "type": "Game",
        }
        item.update(changes)
        return item

    @patch("notificar_jogos._populate_missing_images")
    def test_catalog_enrichment_attempts_images_for_missing_offers(self, fetch_images):
        offers = [{"id": "x", "imagem": "", "link": "https://www.gamerpower.com/game"}]
        fetch_images.return_value = [{**offers[0], "imagem": "https://cdn.example/cover.jpg"}]
        result = enrich_catalog_images(offers)
        fetch_images.assert_called_once_with(offers)
        self.assertEqual(result[0]["imagem"], "https://cdn.example/cover.jpg")

    def test_valid_offer_is_normalized(self):
        result = normalize_offer(self.sample(), NOW)
        self.assertEqual(result["id"], "123")
        self.assertEqual(result["titulo"], "Jogo de teste")
        self.assertTrue(result["link"].startswith("https://"))

    def test_expired_offer_is_rejected(self):
        result = normalize_offer(self.sample(end_date="2026-12-01 23:59:00"), NOW)
        self.assertIsNone(result)

    def test_broken_redirect_falls_back_to_offer_page(self):
        result = normalize_offer(self.sample(open_giveaway_url="https://www.gamerpower.com/open/n-a"), NOW)
        self.assertEqual(result["link"], "https://www.gamerpower.com/jogo-de-teste")

    def test_plain_na_link_falls_back_to_offer_page(self):
        result = normalize_offer(self.sample(open_giveaway_url="https://www.gamerpower.com/n-a"), NOW)
        self.assertEqual(result["link"], "https://www.gamerpower.com/jogo-de-teste")

    def test_invalid_external_or_http_link_is_rejected(self):
        self.assertIsNone(normalize_offer(self.sample(open_giveaway_url="http://gamerpower.com/open/test", gamerpower_url=None), NOW))
        self.assertIsNone(normalize_offer(self.sample(open_giveaway_url="https://malware.example/claim", gamerpower_url=None), NOW))

    def test_missing_id_or_title_is_rejected(self):
        self.assertIsNone(normalize_offer(self.sample(id=None), NOW))
        self.assertIsNone(normalize_offer(self.sample(title=" "), NOW))

    def test_non_active_offer_is_rejected(self):
        self.assertIsNone(normalize_offer(self.sample(status="Ended"), NOW))

    def test_datetime_handles_naive_utc_and_z(self):
        self.assertEqual(parse_datetime("2026-12-02 12:00:00"), NOW)
        self.assertEqual(parse_datetime("2026-12-02T12:00:00Z"), NOW)
        self.assertIsNone(parse_datetime("N/A"))

    def test_extract_rows_accepts_documented_shapes(self):
        self.assertEqual(extract_rows([{"id": 1}]), [{"id": 1}])
        self.assertEqual(extract_rows({"giveaways": [{"id": 2}]}), [{"id": 2}])
        self.assertEqual(extract_rows({"status": 0}), [])

    def test_extract_rows_rejects_unknown_payload(self):
        with self.assertRaises(FeedError):
            extract_rows({"unexpected": True})

    @patch("notificar_jogos.request_json", return_value=[])
    def test_filter_uses_dot_separated_platforms_and_types(self, request):
        config = {
            "plataformas": ["steam", "epic-games-store", "gog", "ubisoft"],
            "tipos": ["game", "loot"],
        }
        self.assertEqual(fetch_offers(config), [])
        called_url = request.call_args.args[0]
        params = urllib.parse.parse_qs(urllib.parse.urlparse(called_url).query)
        self.assertEqual(params["platform"], ["steam.epic-games-store.gog.ubisoft"])
        self.assertEqual(params["type"], ["game.loot"])

    @patch("notificar_jogos.DATA_FILE")
    def test_permanent_free_games_are_preserved_when_missing_from_feed(self, data_file):
        permanent = {
            "id": "itch-old-game", "titulo": "Jogo permanente antigo",
            "gratuito_permanente": True, "fim": "", "plataformas": "PC, itch.io",
        }
        temporary = {"id": "temporary-old", "titulo": "Oferta temporária", "fim": "2026-12-05"}
        data_file.exists.return_value = True
        data_file.read_text.return_value = json.dumps({"jogos": [permanent, temporary]})

        incoming = [{"id": "new-game", "titulo": "Jogo novo"}]
        result = merge_preserved_permanent_offers(incoming)

        self.assertEqual({item["id"] for item in result}, {"itch-old-game", "new-game"})
        self.assertNotIn("temporary-old", {item["id"] for item in result})

    @patch("notificar_jogos.DATA_FILE")
    def test_first_seen_date_is_stable_and_added_for_new_games(self, data_file):
        data_file.exists.return_value = True
        data_file.read_text.return_value = json.dumps({"jogos": [
            {"id": "old", "data_adicionado": "2026-12-01T10:00:00+00:00"},
            {"id": "published", "publicado": "2026-11-30T10:00:00+00:00"},
        ]})
        incoming = [{"id": "old"}, {"id": "published"}, {"id": "new"}]
        with patch("notificar_jogos.datetime") as clock:
            clock.now.return_value = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
            clock.now.return_value.isoformat.return_value = "2026-12-06T12:00:00+00:00"
            result = add_first_seen_dates(incoming)
        self.assertEqual(result[0]["data_adicionado"], "2026-12-01T10:00:00+00:00")
        self.assertEqual(result[1]["data_adicionado"], "2026-11-30T10:00:00+00:00")
        self.assertTrue(result[2]["data_adicionado"])

    @patch("notificar_jogos.DATA_FILE")
    def test_current_feed_version_wins_for_existing_permanent_game(self, data_file):
        old = {"id": "itch-game", "titulo": "Nome antigo", "gratuito_permanente": True}
        data_file.exists.return_value = True
        data_file.read_text.return_value = json.dumps({"jogos": [old]})

        incoming = [{"id": "itch-game", "titulo": "Nome atualizado", "gratuito_permanente": True}]
        result = merge_preserved_permanent_offers(incoming)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["titulo"], "Nome atualizado")

    @patch("notificar_jogos.DATA_FILE")
    def test_empty_feed_preserves_previous_catalog(self, data_file):
        data_file.exists.return_value = True
        data_file.read_text.return_value = json.dumps({"jogos": [{"id": "123"}]})
        with self.assertRaisesRegex(FeedError, "catálogo anterior foi preservado"):
            guard_empty_catalog([])

    @patch("notificar_jogos.DATA_FILE")
    def test_empty_feed_is_allowed_when_no_previous_catalog_exists(self, data_file):
        data_file.exists.return_value = False
        guard_empty_catalog([])

    def test_only_gamerpower_https_links_are_accepted(self):
        self.assertIsNotNone(valid_https_url("https://www.gamerpower.com/open/test"))
        self.assertIsNone(valid_https_url("https://example.com/open/test"))


if __name__ == "__main__":
    unittest.main()

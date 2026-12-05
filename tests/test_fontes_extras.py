import unittest
from datetime import datetime, timezone

from fontes_extras import (
    ADULT_GAMES, FEEDS, parse_feed, _extract_meta_image,
    parse_itch_adult_listing, parse_steam_search_results,
    parse_steam_adult_appdetails,
)

class ExtraFeedTests(unittest.TestCase):
    def test_itch_io_feed_is_imported_as_permanently_free(self):
        itch = next(feed for feed in FEEDS if feed[0] == "itch.io")
        self.assertEqual(itch[1], "PC, itch.io")
        self.assertTrue(itch[3])

    def test_adult_games_are_curated_as_permanent_adult_offers(self):
        self.assertGreaterEqual(len(ADULT_GAMES), 5)
        self.assertTrue(all(game["genero"] == "Adultos" for game in ADULT_GAMES))
        self.assertTrue(all(game["gratuito_permanente"] is True for game in ADULT_GAMES))
        self.assertTrue(all(game["link"].startswith("https://") for game in ADULT_GAMES))
        self.assertEqual(len({game["id"] for game in ADULT_GAMES}), len(ADULT_GAMES))

    def test_populate_missing_images_fetches_itch_game_covers(self):
        from unittest.mock import patch
        from fontes_extras import _populate_missing_images

        offers = [
            {"link": "https://creator.itch.io/game", "imagem": ""},
            {"link": "https://creator.itch.io/other", "imagem": "https://cdn.example/existing.jpg"},
        ]
        with patch("fontes_extras._fetch_page_image", return_value="https://cdn.example/cover.jpg") as fetch:
            result = _populate_missing_images(offers)
        self.assertEqual(result[0]["imagem"], "https://cdn.example/cover.jpg")
        self.assertEqual(result[1]["imagem"], "https://cdn.example/existing.jpg")
        fetch.assert_called_once_with("https://creator.itch.io/game")

    def test_rss_item_is_normalized_with_image_and_source(self):
        feed = """<?xml version="1.0"?>
        <rss version="2.0"><channel><item>
          <title>Jogo grátis de teste</title>
          <link>https://store.example/game</link>
          <guid>https://store.example/game</guid>
          <pubDate>Wed, 02 Dec 2026 12:00:00 GMT</pubDate>
          <description><![CDATA[<img src="https://cdn.example/cover.jpg" />]]></description>
        </item></channel></rss>"""
        now = datetime(2026, 12, 2, 13, 0, tzinfo=timezone.utc)
        result = parse_feed(feed, "Teste", "PC, Steam", now=now)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["titulo"], "Jogo grátis de teste")
        self.assertEqual(result[0]["imagem"], "https://cdn.example/cover.jpg")
        self.assertEqual(result[0]["fonte"], "Teste")

    def test_discovers_free_nsfw_itch_games_from_listing_cards(self):
        page = """<html><div class="game_cell">
          <a href="https://creator.itch.io/adult-game"><img data-lazy_src="//img.itch.zone/aW1nLzEyMy5qcGc=/cover.jpg"></a>
          <a href="https://creator.itch.io/adult-game"><div class="title">Adult Game 18+</div></a>
          <div class="game_text">A free adult visual novel.</div>
        </div><div class="game_cell">
          <a href="https://another.itch.io/second"><img src="https://img.example/second.jpg"></a>
          <a href="https://another.itch.io/second">Second NSFW Game</a>
        </div></html>"""
        rows = parse_itch_adult_listing(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "Adult Game 18+")
        self.assertEqual(rows[0]["imagem"], "https://img.itch.zone/aW1nLzEyMy5qcGc=/cover.jpg")
        self.assertEqual(rows[0]["genero"], "Adultos")
        self.assertTrue(rows[0]["gratuito_permanente"])
        self.assertEqual(rows[1]["link"], "https://another.itch.io/second")

    def test_extracts_steam_app_ids_from_store_search_html(self):
        payload = {"results_html": """
          <a class="search_result_row" data-ds-appid="12345"></a>
          <a class="search_result_row" data-ds-appid="67890"></a>
          <a class="search_result_row" data-ds-appid="12345"></a>
        """}
        self.assertEqual(parse_steam_search_results(payload), ["12345", "67890"])

    def test_only_steam_games_with_adult_sexual_descriptors_are_included(self):
        valid = {"123": {"success": True, "data": {
            "type": "game", "is_free": True, "name": "Adult Steam Game",
            "header_image": "https://cdn.example/header.jpg",
            "content_descriptors": {"ids": [3]},
            "short_description": "Adult content.",
            "screenshots": [
                {"path_full": "https://cdn.example/shot-1.jpg"},
                {"path_full": "https://cdn.example/shot-2.jpg"}
            ],
            "developers": ["Studio Teste"],
            "publishers": ["Editora Teste"],
            "release_date": {"date": "2026"}
        }}}
        result = parse_steam_adult_appdetails("123", valid)
        self.assertEqual(result["titulo"], "Adult Steam Game")
        self.assertEqual(result["genero"], "Adultos")
        self.assertTrue(result["gratuito_permanente"])
        self.assertEqual(result["plataformas"], "PC, Steam")
        self.assertEqual(result["imagem"], "https://cdn.example/header.jpg")
        self.assertEqual(result["screenshots"], [{"url": "https://cdn.example/shot-1.jpg"}, {"url": "https://cdn.example/shot-2.jpg"}])
        self.assertEqual(result["desenvolvedores"], ["Studio Teste"])
        self.assertEqual(result["publicadoras"], ["Editora Teste"])
        self.assertEqual(result["lancamento"], "2026")
        self.assertIsNone(parse_steam_adult_appdetails("123", {
            "123": {"success": True, "data": {
                "type": "game", "is_free": True, "name": "Violent Game",
                "content_descriptors": {"ids": [2, 5]}
            }}
        }))
        self.assertIsNone(parse_steam_adult_appdetails("123", {
            "123": {"success": True, "data": {
                "type": "game", "is_free": False, "name": "Paid Adult Game",
                "content_descriptors": {"ids": [3]}
            }}
        }))

    def test_itch_listing_ignores_collection_button_as_game_title(self):
        page = """
        <div class="game_cell">
          <a href="https://exampleadult.itch.io/real-game">
            <span>Add to collection</span>
            <div class="game_title">Real Adult Game</div>
          </a>
          <img src="https://img.example/cover.jpg">
        </div>
        """
        result = parse_itch_adult_listing(page)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["titulo"], "Real Adult Game")

    def test_extracts_open_graph_cover_from_offer_page(self):
        page = '<html><head><meta property="og:image" content="/covers/game.jpg"></head></html>'
        self.assertEqual(
            _extract_meta_image(page, "https://store.example/game"),
            "https://store.example/covers/game.jpg",
        )

    def test_old_community_posts_are_ignored(self):
        feed = """<rss><channel><item>
          <title>Oferta antiga</title>
          <link>https://store.example/old</link>
          <pubDate>Wed, 01 Oct 2026 12:00:00 GMT</pubDate>
        </item></channel></rss>"""
        now = datetime(2026, 12, 2, 13, 0, tzinfo=timezone.utc)
        self.assertEqual(parse_feed(feed, "Teste", "PC, Steam", now=now), [])

    def test_permanent_free_feed_keeps_older_entries(self):
        feed = """<rss><channel><item>
          <title>Jogo sempre grátis</title>
          <link>https://itch.io/game</link>
          <pubDate>Wed, 01 Oct 2026 12:00:00 GMT</pubDate>
        </item></channel></rss>"""
        now = datetime(2026, 12, 2, 13, 0, tzinfo=timezone.utc)
        result = parse_feed(feed, "itch.io", "PC, itch.io", permanent_free=True, now=now)
        self.assertEqual(len(result), 1)

    def test_permanent_free_feed_marks_offer_as_permanent(self):
        feed = """<rss><channel><item>
          <title>Jogo sempre grátis</title>
          <link>https://itch.io/game</link>
        </item></channel></rss>"""
        result = parse_feed(feed, "itch.io", "PC, itch.io", permanent_free=True)
        self.assertEqual(len(result), 1)
        self.assertIs(result[0]["gratuito_permanente"], True)


if __name__ == "__main__":
    unittest.main()

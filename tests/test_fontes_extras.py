import unittest
from datetime import datetime, timezone

from fontes_extras import ADULT_GAMES, FEEDS, parse_feed, _extract_meta_image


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

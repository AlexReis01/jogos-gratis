import unittest
import atualizar_noticias

class NewsFeedTests(unittest.TestCase):
    def test_parse_rss_entry_and_image(self):
        xml = b'<rss xmlns:media="http://search.yahoo.com/mrss/"><channel><item><title>Game launch date announced</title><link>https://example.com/news</link><description>New video game release</description><media:thumbnail url="https://example.com/cover.jpg" /></item></channel></rss>'
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, limit): return xml
        original = atualizar_noticias.urllib.request.urlopen
        atualizar_noticias.urllib.request.urlopen = lambda *args, **kwargs: Response()
        try:
            rows = atualizar_noticias.fetch_feed('Fonte', 'https://example.com/feed')
        finally:
            atualizar_noticias.urllib.request.urlopen = original
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Game launch date announced')
        self.assertEqual(rows[0]['link'], 'https://example.com/news')
        self.assertEqual(rows[0]['imagem'], 'https://example.com/cover.jpg')

    def test_filters_non_gaming_stories(self):
        xml = b'<rss><channel><item><title>Actor reveals new filming technique</title><link>https://example.com/movie</link><description>Behind the scenes on a new television series</description></item></channel></rss>'
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, limit): return xml
        original = atualizar_noticias.urllib.request.urlopen
        atualizar_noticias.urllib.request.urlopen = lambda *args, **kwargs: Response()
        try:
            rows = atualizar_noticias.fetch_feed('Fonte', 'https://example.com/feed')
        finally:
            atualizar_noticias.urllib.request.urlopen = original
        self.assertEqual(rows, [])

    def test_translates_news_title_and_summary_to_portuguese(self):
        import json
        translated_payload = [[["Título traduzido ", "Original"], ["NOTGAMES_SEPARADOR_7291", "marker"], [" Resumo traduzido", "Original"]], None, "en"]
        json_bytes = json.dumps(translated_payload).encode("utf-8")
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, limit): return json_bytes
        original = atualizar_noticias.urllib.request.urlopen
        atualizar_noticias.urllib.request.urlopen = lambda *args, **kwargs: Response()
        try: result = atualizar_noticias.translate_news_item({"titulo": "Translated title", "resumo": "Translated summary", "link": "https://example.com"})
        finally: atualizar_noticias.urllib.request.urlopen = original
        self.assertEqual(result["titulo"], "Título traduzido")
        self.assertEqual(result["resumo"], "Resumo traduzido")
        self.assertEqual(result["idioma"], "pt-BR")
        self.assertEqual(result["titulo_original"], "Translated title")

    def test_keeps_original_news_when_translation_fails(self):
        original = atualizar_noticias.urllib.request.urlopen
        atualizar_noticias.urllib.request.urlopen = lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError("timeout"))
        item = {"titulo": "Original title", "resumo": "Original summary"}
        try: result = atualizar_noticias.translate_news_item(item)
        finally: atualizar_noticias.urllib.request.urlopen = original
        self.assertEqual(result, item)

if __name__ == '__main__': unittest.main()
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

if __name__ == '__main__': unittest.main()
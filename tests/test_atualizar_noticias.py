import unittest
import atualizar_noticias

class NewsFeedTests(unittest.TestCase):
    def test_parse_rss_entry(self):
        xml = b'<rss><channel><item><title>Noticia Gamer</title><link>https://example.com/news</link><description>Resumo</description></item></channel></rss>'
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
        self.assertEqual(rows[0]['titulo'], 'Noticia Gamer')
        self.assertEqual(rows[0]['link'], 'https://example.com/news')

if __name__ == '__main__': unittest.main()
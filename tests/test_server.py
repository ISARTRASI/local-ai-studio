import json
import unittest
from pathlib import Path
from threading import Thread
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from sys import path
path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import Handler

class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv=ThreadingHTTPServer(('127.0.0.1',0), Handler)
        Thread(target=cls.srv.serve_forever,daemon=True).start()
        cls.url='http://127.0.0.1:'+str(cls.srv.server_port)
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()
    def test_page(self):
        with urlopen(self.url) as r:self.assertIn(b'NEON CORE',r.read())
    def test_unknown(self):
        with self.assertRaises(HTTPError) as ctx:urlopen(self.url+'/not-found')
        self.assertEqual(ctx.exception.code,404)
    def test_invalid_chat(self):
        req=Request(self.url+'/api/chat',b'{"model":"unknown","messages":[]}',{'Content-Type':'application/json'},method='POST')
        with self.assertRaises(HTTPError) as ctx:urlopen(req)
        self.assertEqual(ctx.exception.code,400)
    def test_non_object_chat_json(self):
        for payload in ([], [1], None, True, 42, 3.14, 'text'):
            with self.subTest(payload=payload):
                req = Request(self.url+'/api/chat', json.dumps(payload).encode('utf-8'),
                              {'Content-Type': 'application/json'}, method='POST')
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(req, timeout=5)
                with ctx.exception as response:
                    self.assertEqual(response.code, 400)
                    self.assertEqual(response.headers.get_content_type(), 'application/json')
                    self.assertEqual(json.load(response), {'error': 'JSON должен быть объектом'})

if __name__=='__main__':unittest.main()

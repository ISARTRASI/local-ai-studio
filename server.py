"""Local-only UI gateway to Ollama, using Python standard library."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
HOST = '127.0.0.1'
PORT = int(os.environ.get('STUDIO_PORT', '8765'))
OLLAMA = 'http://127.0.0.1:11434'
ALLOWED_MODELS = {'qwen3:4b', 'qwen2.5-coder:7b', 'qwen2.5-coder:7b-base'}

class Handler(BaseHTTPRequestHandler):
    def send_data(self, code, body, content_type='application/json; charset=utf-8'):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/':
            return self.send_data(200, (ROOT/'web'/'index.html').read_bytes(), 'text/html; charset=utf-8')
        if self.path == '/api/status':
            try:
                with urlopen(OLLAMA + '/api/tags', timeout=3) as resp:
                    models = json.load(resp)
                return self.send_data(200, {'online': True, 'models': [x['name'] for x in models.get('models', [])]})
            except (URLError, TimeoutError, ValueError):
                return self.send_data(200, {'online': False, 'models': []})
        return self.send_data(404, {'error':'Not found'})

    def do_POST(self):
        if self.path != '/api/chat':
            return self.send_data(404, {'error': 'Not found'})
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 128_000:
                return self.send_data(413, {'error': 'Недопустимый размер запроса'})
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                return self.send_data(400, {'error': 'JSON должен быть объектом'})
            model = payload.get('model')
            messages = payload.get('messages')
            if model not in ALLOWED_MODELS or not isinstance(messages,list) or not 1 <= len(messages) <= 40:
                return self.send_data(400, {'error':'Некорректная модель или история'})
            if not all(isinstance(m,dict) and m.get('role') in ('user','assistant') and isinstance(m.get('content'),str) and len(m['content']) <= 12000 for m in messages):
                return self.send_data(400, {'error':'Некорректные сообщения'})
            body = json.dumps({'model':model, 'messages':messages, 'stream':False, 'options': {'num_ctx':4096}}).encode()
            request = Request(OLLAMA+'/api/chat', body, {'Content-Type':'application/json'}, method='POST')
            with urlopen(request,timeout=240) as response:
                answer = json.load(response)
            return self.send_data(200, {'reply': answer.get('message',{}).get('content','')})
        except (ValueError, KeyError, TypeError):
            return self.send_data(400, {'error':'Некорректный JSON'})
        except HTTPError as e:
            return self.send_data(502, {'error':f'Ollama HTTP {e.code}: проверь загрузку модели'})
        except (URLError, TimeoutError):
            return self.send_data(503, {'error':'Ollama недоступна. Запусти Ollama.'})

if __name__ == '__main__':
    print(f'Local AI Studio: http://{HOST}:{PORT}')
    ThreadingHTTPServer((HOST,PORT), Handler).serve_forever()

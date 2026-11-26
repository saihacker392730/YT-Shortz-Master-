"""Budgeted npm registry proxy. Refuses unknown sizes; no post-install scripts."""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from budget import fetch

class Proxy(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if not self.path.startswith('/') or '..' in self.path: raise ValueError('Invalid registry path')
            data=fetch('https://registry.npmjs.org'+self.path,purpose='npm setup')
            if '/-/' not in self.path:
                obj=json.loads(data)
                data=json.dumps(obj).replace('https://registry.npmjs.org','http://127.0.0.1:8790').encode()
            self.send_response(200); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
        except Exception as e:
            self.send_error(502,str(e))
    def log_message(self,*a): pass

if __name__=='__main__': ThreadingHTTPServer(('127.0.0.1',8790),Proxy).serve_forever()

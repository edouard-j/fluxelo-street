"""Discovery 22 - serveur statique Python du fallback officiel : loopback force, port libre garanti (Windows), MIME explicites, pas de listing, pas de cache."""
import argparse, functools, http.server, mimetypes, sys, threading, webbrowser
from pathlib import Path

HOST = "127.0.0.1"  # jamais 0.0.0.0 : AGENTS.md section 2 (aucun service expose au reseau)
for t, e in [("text/javascript", ".js"), ("text/javascript", ".mjs"), ("application/json", ".json"), ("image/svg+xml", ".svg"), ("font/woff2", ".woff2")]:
    mimetypes.add_type(t, e)

class Handler(http.server.SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(404, "Not found")
        return None
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def log_message(self, fmt, *args):
        pass

class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # sous Windows, SO_REUSEADDR laisserait deux processus partager un port : on veut une erreur -> port suivant

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="dist"); ap.add_argument("--port", type=int, default=8765); ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    if not (root / "index.html").is_file():
        sys.exit(f"index.html introuvable dans {root} : construire dist/ d'abord")
    handler = functools.partial(Handler, directory=str(root))
    srv = None
    for port in range(a.port, a.port + 21):
        try:
            srv = Server((HOST, port), handler); break
        except OSError:
            continue
    if srv is None:
        sys.exit(f"aucun port libre entre {a.port} et {a.port + 20} (rien n'a ete arrete : change de port ou libere-le toi-meme)")
    url = f"http://{HOST}:{port}/"
    print(f"STREET : {root} sert sur {url} (Ctrl+C pour arreter)", flush=True)
    if not a.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()

if __name__ == "__main__":
    main()

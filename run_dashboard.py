import http.server
import socketserver
import webbrowser
from pathlib import Path


PORT = 8050
BASE_DIR = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)


def main():
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as server:
        url = f"http://127.0.0.1:{PORT}/dashboard.html"
        print(f"Dashboard running at {url}")
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    main()

"""Dependency-free local web server for PriceWise."""

from __future__ import annotations

import json
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from pricing import calculate

ROOT = Path(__file__).resolve().parent
PRODUCTS = json.loads((ROOT / "products.json").read_text(encoding="utf-8"))


def product_warnings(product: dict) -> list[str]:
    warnings = []
    if product["transactions"] <= 10:
        warnings.append("Low transaction count; the historical median may be unstable.")
    if product["latest"] < "2011-06-01":
        warnings.append("Last recorded transaction was before June 2011; this product may be discontinued or outdated.")
    if product["min"] > 0 and product["max"] / product["min"] >= 5:
        warnings.append("Historical prices vary by at least 5×; the summary may combine different selling contexts.")
    return warnings


class PriceWiseHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/products":
            self._send_json({
                "count": len(PRODUCTS),
                "source": "User-supplied product_catalog summary",
                "products": [dict(p, warnings=product_warnings(p)) for p in PRODUCTS],
            })
            return
        if route == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/calculate":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 100_000:
                raise ValueError("Request body is empty or too large.")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Request must be a JSON object.")
            result = calculate(payload)
        except (ValueError, json.JSONDecodeError) as error:
            self._send_json({"error": str(error)}, status=400)
            return
        self._send_json(result)

    def _send_json(self, body: dict, status: int = 200):
        raw = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        print("[%s] %s" % (self.log_date_time_string(), format % args))


def main():
    parser = argparse.ArgumentParser(description="Run the PriceWise local web app.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    address = (args.host, args.port)
    server = ThreadingHTTPServer(address, PriceWiseHandler)
    print(f"PriceWise is running at http://{args.host}:{server.server_address[1]} — press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPriceWise stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

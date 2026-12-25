import json
import socket
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from algotrace.algorithms import CATALOG
from algotrace.server import make_server


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def fetch(self, path, payload=None, headers=None, raw=None):
        data = json.dumps(payload).encode() if payload is not None else raw
        sent = {"Content-Type": "application/json"} if data is not None else {}
        sent.update(headers or {})
        request = Request(self.base + path, data=data, headers=sent)
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.read(), response.headers

    def test_static_files_and_catalog(self):
        for path, content_type in (("/", "text/html"), ("/app.js", "text/javascript"), ("/learning.mjs", "text/javascript"), ("/style.css", "text/css")):
            status, body, headers = self.fetch(path)
            self.assertEqual(status, 200)
            self.assertIn(content_type, headers["Content-Type"])
            self.assertGreater(len(body), 100)
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        from algotrace.algorithms import CATALOG

        status, body, _ = self.fetch("/api/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)), len(CATALOG))

    def test_run_and_compare_end_to_end(self):
        from algotrace.algorithms import CATALOG

        status, body, _ = self.fetch("/api/run", {"algorithm": "merge", "values": [7, 1, -2]})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["result"], [-2, 1, 7])
        status, body, _ = self.fetch("/api/compare", {"values": [7, 1, -2]})
        self.assertEqual(status, 200)
        expected_sorts = sum(1 for spec in CATALOG.values() if spec.category == "sort" and spec.view == "array")
        self.assertEqual(len(json.loads(body)["results"]), expected_sorts)

    def test_every_algorithm_through_http(self):
        for name, spec in CATALOG.items():
            target = 2 if spec.category == "search" else spec.parameter_default if spec.parameter else None
            with self.subTest(algorithm=name):
                status, body, _ = self.fetch("/api/run", {"algorithm": name, "values": [1, 2, 2, 3, 5], "target": target})
                self.assertEqual(status, 200, body)
                payload = json.loads(body)
                self.assertEqual(payload["events"][-1]["kind"], "complete")
                self.assertEqual(payload["algorithm"], name)

    def test_parameter_validation_and_skipped_sort_through_http(self):
        from algotrace.algorithms import CATALOG

        status, body, _ = self.fetch("/api/run", {"algorithm": "sliding_window", "values": [1, 2], "target": 3})
        self.assertEqual(status, 400)
        self.assertIn("Window size", json.loads(body)["error"])
        status, body, _ = self.fetch("/api/compare", {"values": [-1000000, 1000000]})
        self.assertEqual(status, 200)
        expected_skipped = {key for key in ("counting", "pigeonhole") if key in CATALOG}
        self.assertEqual({row["algorithm"] for row in json.loads(body)["results"] if "skipped" in row}, expected_skipped)

    def test_bad_requests(self):
        cases = [({"algorithm": "binary", "values": [3, 1], "target": 1}, "ascending"),
                 ({"algorithm": "bubble", "values": [True]}, "integer"),
                 ({"algorithm": "linear", "values": []}, "target")]
        for payload, message in cases:
            status, body, _ = self.fetch("/api/run", payload)
            self.assertEqual(status, 400)
            self.assertIn(message.lower(), json.loads(body)["error"].lower())
        for raw in (b"{bad json", b"[]", b"\xff", b'{"values":' + b'[' * 1500):
            status, _, _ = self.fetch("/api/run", raw=raw)
            self.assertEqual(status, 400)

    def test_limits_origin_and_host(self):
        from algotrace.algorithms import MAX_BODY

        status, _, _ = self.fetch("/api/run", raw=b" " * (MAX_BODY + 1))
        self.assertEqual(status, 413)
        status, _, _ = self.fetch("/api/run", {}, {"Content-Type": "text/plain"})
        self.assertEqual(status, 415)
        status, _, _ = self.fetch("/api/run", {}, {"Origin": "https://example.com"})
        self.assertEqual(status, 403)
        status, _, _ = self.fetch("/", headers={"Host": "untrusted.example"})
        self.assertEqual(status, 403)

    def test_security_headers_and_head_requests(self):
        for path in ("/", "/api/catalog"):
            request = Request(self.base + path, method="HEAD")
            with urlopen(request, timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"")
                self.assertGreater(int(response.headers["Content-Length"]), 100)
                self.assertEqual(response.headers["X-Frame-Options"], "DENY")
                self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
                self.assertEqual(response.headers["Cross-Origin-Resource-Policy"], "same-origin")
                self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
                self.assertIn("geolocation=()", response.headers["Permissions-Policy"])

    def test_post_hardening_rejects_invalid_headers_constants_and_truncated_body(self):
        status, _, _ = self.fetch("/api/run", {"algorithm": "bubble", "values": [1]}, {"Transfer-Encoding": "chunked"})
        self.assertEqual(status, 501)
        status, _, _ = self.fetch("/api/run", raw=b'{"algorithm":"bubble","values":[NaN]}')
        self.assertEqual(status, 400)
        status, _, _ = self.fetch("/api/run", {"algorithm": "bubble", "values": [1]}, {"Origin": ""})
        self.assertEqual(status, 403)
        status, _, _ = self.fetch("/api/run", {"algorithm": "bubble", "values": [1]}, {"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(status, 403)

        host = f"127.0.0.1:{self.server.server_port}"
        with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=5) as sock:
            raw_req = (
                f"POST /api/run HTTP/1.1\r\n"
                f"Host: {host}\r\n"
                f"Content-Type: application/json\r\n"
                f"Content-Length: notanumber\r\n\r\n"
            ).encode()
            sock.sendall(raw_req)
            resp = sock.recv(4096)
            self.assertIn(b"400", resp.splitlines()[0])

        with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=5) as sock:
            raw_req = (
                f"POST /api/run HTTP/1.1\r\n"
                f"Host: {host}\r\n"
                f"Content-Type: application/json\r\n"
                f"Content-Length: 50\r\n\r\n"
                f'{{"a":1}}'
            ).encode()
            sock.sendall(raw_req)
            sock.shutdown(socket.SHUT_WR)
            resp = sock.recv(4096)
            self.assertIn(b"400", resp.splitlines()[0])

    def test_static_allowlist(self):
        for path in ("/README.md", "/../README.md", "/algotrace/server.py", "/missing"):
            self.assertEqual(self.fetch(path)[0], 404)
        self.assertEqual(self.fetch("/api/missing", {})[0], 404)


class CommandLineTests(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "algotrace", *args],
            check=False,
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_version_flag(self):
        from algotrace import __version__

        result = self.invoke("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(__version__, result.stdout)

    def test_search_cli(self):
        result = self.invoke("run", "binary", "--values", "1,3,5", "--target", "3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"], 1)

    def test_compare_and_empty_cli(self):
        from algotrace.algorithms import CATALOG

        result = self.invoke("run", "bubble", "--values", "", "--compare")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected_sorts = sum(1 for spec in CATALOG.values() if spec.category == "sort" and spec.view == "array")
        self.assertEqual(len(json.loads(result.stdout)), expected_sorts)

    def test_invalid_cli(self):
        result = self.invoke("run", "binary", "--values", "4,2", "--target", "2")
        self.assertEqual(result.returncode, 2)
        self.assertIn("ascending", result.stderr)

    def test_listing_cli_and_array_parameter(self):
        from algotrace.algorithms import CATALOG

        result = self.invoke("list", "--category", "search")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected_searches = sum(1 for spec in CATALOG.values() if spec.category == "search")
        self.assertEqual(len(result.stdout.strip().splitlines()), expected_searches)
        self.assertIn("fibonacci_search", result.stdout)
        result = self.invoke("run", "sliding_window", "--values", "1,2,3,4", "--target", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"], {"sum": 7, "start": 2, "end": 3})
        result = self.invoke("list", "--category", "ai")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected_ai = sum(1 for spec in CATALOG.values() if spec.category == "ai")
        self.assertEqual(len(result.stdout.strip().splitlines()), expected_ai)
        self.assertIn("a_star", result.stdout)
        result = self.invoke("run", "a_star", "--grid", "weighted")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"]["cost"], 11)


if __name__ == "__main__":
    unittest.main()

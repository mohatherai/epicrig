"""Fast tests of the protection layer on a tiny app: no model, no database.
Run: python -I tests/test_security.py
"""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from starlette.applications import Starlette  # noqa: E402
from starlette.responses import PlainTextResponse  # noqa: E402
from starlette.routing import Route  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

from backend.security import BodyLimit, RateLimit, SecurityHeaders, SlowLog, inline_script_hashes  # noqa: E402


async def echo(request):
    return PlainTextResponse(str(len(await request.body())))


def app():
    return Starlette(routes=[Route("/api/x", echo, methods=["GET", "POST"]), Route("/page", echo)])


class Protection(unittest.TestCase):
    def test_body_limit(self):
        client = TestClient(BodyLimit(app(), 100))
        self.assertEqual(client.post("/api/x", content=b"a" * 100).text, "100")          # the body still arrives whole
        self.assertEqual(client.post("/api/x", content=b"a" * 101).status_code, 413)
        chunks = (b"a" * 60 for _ in range(3))                                          # no Content-Length at all
        self.assertEqual(client.post("/api/x", content=chunks).status_code, 413)

    def test_slow_log(self):
        lines = []
        log = SimpleNamespace(warning=lambda text, *values: lines.append(text % values))
        TestClient(SlowLog(app(), 0.000001, log)).get("/api/x?gpu=secret")
        self.assertEqual(len(lines), 1)
        self.assertNotIn("secret", lines[0])                                            # never what the visitor asked
        TestClient(SlowLog(app(), 60_000, log)).get("/api/x")
        TestClient(SlowLog(app(), 0.000001, log)).get("/page")
        self.assertEqual(len(lines), 1)

    def test_rate_limit(self):
        now = [0.0]
        client = TestClient(RateLimit(app(), 2, clock=lambda: now[0]))
        self.assertEqual([client.get("/api/x").status_code for _ in range(3)], [200, 200, 429])
        refused = client.get("/api/x")
        self.assertEqual(refused.json()["error"]["code"], "rate_limited")
        self.assertTrue(1 <= int(refused.headers["Retry-After"]) <= 61)
        self.assertEqual(client.get("/page").status_code, 200)                           # pages are not counted
        now[0] = 60.0
        self.assertEqual(client.get("/api/x").status_code, 200)                          # a new minute
        off = TestClient(RateLimit(app(), 0))
        self.assertEqual({off.get("/api/x").status_code for _ in range(20)}, {200})

    def test_headers_follow_the_page(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "index.html"
            page.write_bytes(b'<script type="importmap">{"a":1}</script><script type="module" src="x.js"></script>')
            client = TestClient(SecurityHeaders(app(), Path(folder), production=True))
            first = client.get("/page").headers
            self.assertIn(inline_script_hashes(page.read_bytes())[0], first["content-security-policy"])
            self.assertEqual(len(inline_script_hashes(page.read_bytes())), 1)            # a script with src needs no hash
            self.assertIn("strict-transport-security", first)
            page.write_bytes(b'<script type="importmap">{"a":22}</script>')
            self.assertNotEqual(first["content-security-policy"], client.get("/page").headers["content-security-policy"])


if __name__ == "__main__":
    unittest.main()

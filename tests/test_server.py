import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from badge_shelf import server

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        shutil.copytree(EXAMPLES, root / "proj")
        cls.config_path = root / "proj" / "demo.json"
        cls.out = root / "proj" / "out"
        cls.httpd, cls.state = server.make_server(cls.config_path, cls.out, port=0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmp.cleanup()

    def request(self, method, path, body=None, host=None, token=True, ctype="application/json"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        if token:
            headers["X-Badge-Shelf-Token"] = self.state.token
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = ctype
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        payload = resp.read()
        conn.close()
        return resp.status, resp.getheader("Content-Type") or "", payload

    def config(self):
        status, _, body = self.request("GET", "/api/config")
        self.assertEqual(status, 200)
        return json.loads(body)["config"]

    def test_index_has_token_and_csp(self):
        status, ctype, body = self.request("GET", "/", token=False)
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(self.state.token.encode(), body)
        self.assertNotIn(b"__BADGE_SHELF_TOKEN__", body)
        for path in ("/app.js", "/style.css", "/icon.svg"):
            self.assertEqual(self.request("GET", path, token=False)[0], 200, path)

    def test_only_own_files_are_served(self):
        for path in ("/../demo.json", "/demo.json", "/%2e%2e/pyproject.toml", "/web/app.js", "/server.py",
                     "/icons/pixel-forge.svg"):
            self.assertEqual(self.request("GET", path, token=False)[0], 404, path)

    def test_bad_host_is_rejected(self):
        self.assertEqual(self.request("GET", "/", host="evil.example", token=False)[0], 403)
        self.assertEqual(self.request("GET", "/api/config", host=f"evil.example:{self.port}")[0], 403)

    def test_api_needs_token(self):
        self.assertEqual(self.request("GET", "/api/config", token=False)[0], 403)
        self.assertEqual(self.request("POST", "/api/save", {"config": {}}, token=False)[0], 403)

    def test_post_needs_json(self):
        self.assertEqual(self.request("POST", "/api/preview", {"config": {}}, ctype="text/plain")[0], 415)

    def test_preview(self):
        cfg = self.config()
        status, _, body = self.request("POST", "/api/preview", {"config": cfg})
        self.assertEqual(status, 200)
        r = json.loads(body)
        self.assertIn("pixel-forge", r["badges"])
        self.assertTrue(r["banner"].startswith("<svg"))
        self.assertIn("badge-shelf:start", r["snippet"])

    def test_invalid_config_is_rejected(self):
        cfg = self.config()
        cfg["asset_dir"] = "../../escape"
        self.assertEqual(self.request("POST", "/api/build", {"config": cfg})[0], 400)
        cfg = self.config()
        cfg["groups"][0]["badges"][0]["icon"] = "../../../secret.png"
        self.assertEqual(self.request("POST", "/api/preview", {"config": cfg})[0], 400)

    def test_save_build_and_zip(self):
        cfg = self.config()
        cfg["groups"][0]["badges"][0]["message"] = "edited in the ui"
        status, _, body = self.request("POST", "/api/build", {"config": cfg})
        self.assertEqual(status, 200)
        files = json.loads(body)["files"]
        self.assertIn("assets/badges/pixel-forge.svg", files)
        svg = (self.out / "assets" / "badges" / "pixel-forge.svg").read_text(encoding="utf-8")
        self.assertIn("EDITED IN THE UI", svg)
        saved = json.loads(self.config_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["groups"][0]["badges"][0]["message"], "edited in the ui")
        status, ctype, body = self.request("POST", "/api/zip", {"config": cfg})
        self.assertEqual(status, 200)
        self.assertEqual(ctype, "application/zip")
        self.assertTrue(body.startswith(b"PK"))


if __name__ == "__main__":
    unittest.main()

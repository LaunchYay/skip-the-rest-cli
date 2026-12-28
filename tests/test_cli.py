import contextlib
import http.server
import io
import json
import threading
import unittest
from urllib.parse import parse_qs, urlparse

from skip_the_rest import cli

ANSWERS = {
    "/api/cost": (200, {"name": "Some Tool", "for": "8 people", "page": "https://example.com/t",
                        "costs": {"says": "$40 a month", "seen_at": [{"page": "https://example.com/p", "seen": "2027-01-02"}]},
                        "sum": [{"says": "8 people at $5"}], "with_more_or_less": []}),
    "/api/find": (200, {"says": "Of 3 tools 1 fits.", "for": "4 people, for $30 a month at most",
                        "first": [{"name": "Bad\x1b[31mName", "costs": {"says": "free", "plan": "Free"}}]}),
    "/api/tool": (404, {"error": "We don't have that one. submit takes one that is missing, by the address of its site."}),
    "/api/changed": (429, {}),
    "/api/kinds": (500, "broken"),
}


class Fake(http.server.BaseHTTPRequestHandler):
    seen = []

    def do_GET(self):
        u = urlparse(self.path)
        Fake.seen.append((u.path, parse_qs(u.query)))
        code, body = ANSWERS[u.path]
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *a):
        pass


class Commands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cli.SITE = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_it(self, *argv):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = cli.main(list(argv))
        return code, o.getvalue(), e.getvalue()

    def test_cost_names_the_source(self):
        code, o, _ = self.run_it("cost", "Some", "Tool", "-n", "8")
        self.assertEqual(code, 0)
        self.assertIn("$40 a month", o)
        self.assertIn("https://example.com/p, seen 2027-01-02", o)
        self.assertEqual(Fake.seen[-1], ("/api/cost", {"tool": ["some-tool"], "people": ["8"]}))

    def test_json_is_whole(self):
        _, o, _ = self.run_it("cost", "some-tool", "--json")
        self.assertEqual(json.loads(o), ANSWERS["/api/cost"][1])

    def test_control_characters_never_reach_the_terminal(self):
        _, o, _ = self.run_it("find", "a", "thing")
        self.assertNotIn("\x1b", o)
        self.assertIn("free for 4 people, plan: Free", o)

    def test_errors_go_to_stderr(self):
        for argv, words in ((("tool", "x"), "don't have"), (("changed",), "Too many"), (("kinds",), "500")):
            code, o, e = self.run_it(*argv)
            self.assertEqual((code, o), (1, ""))
            self.assertIn(words, e)

    def test_no_word_of_a_command_that_is_not_there(self):
        _, _, e = self.run_it("tool", "x")
        self.assertNotIn("submit", e)
        self.assertIn("/for-makers", e)

    def test_no_changes(self):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            cli.say_changed({"since": "2027-01-01", "changes": []})
        self.assertEqual(o.getvalue(), "No changes on record from 2027-01-01 on.\n")

    def test_no_connection(self):
        site, cli.SITE = cli.SITE, "http://127.0.0.1:9"
        try:
            code, _, e = self.run_it("kinds")
        finally:
            cli.SITE = site
        self.assertEqual(code, 1)
        self.assertIn("Couldn't reach", e)


if __name__ == "__main__":
    unittest.main()

"""fastapi is sandbox me install nahi hota, isliye main.py ko AST se jaanchte hain (code chalaye bina)."""
import ast, re, unittest

SRC = open("main.py", encoding="utf-8").read()
TREE = ast.parse(SRC)
PUBLIC_ADMIN = {"/admin/login", "/admin/logout"}

def routes():
    for n in ast.walk(TREE):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in n.decorator_list:
                if isinstance(d, ast.Call) and getattr(d.func, "attr", "") in ("get", "post", "api_route") and d.args:
                    yield d.args[0].value, n

class W(unittest.TestCase):
    def test_every_admin_route_requires_auth(self):
        found = 0
        for path, fn in routes():
            if path.startswith("/admin/") and path not in PUBLIC_ADMIN:
                found += 1
                calls = [c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]
                self.assertIn("require_admin", calls, path)
        self.assertEqual(found, 7)   # stats, block, settings, feedback, analytics, push/send, push/stats ...

    def test_login_route_present_and_limited(self):
        fn = dict(routes())["/admin/login"]
        names = {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        self.assertTrue({"_login_ip", "_login_all", "totp_counter", "same", "issue_token"} <= names)

    def test_docs_disabled_and_no_plain_compare(self):
        self.assertIn("FastAPI(docs_url=None, redoc_url=None, openapi_url=None)", SRC)
        self.assertNotIn("ADMIN_PASSWORD.encode()", SRC)
        self.assertNotRegex(SRC, r"allow_origins=\[\"\*\"\]")   # ab env se aata hai

    def test_non_admin_routes_untouched(self):
        have = {p for p, _ in routes()}
        for p in ["/chat", "/chat/stream", "/image", "/stt", "/tts", "/intent", "/study", "/visit", "/feedback", "/push/subscribe", "/research/stream", "/health"]:
            self.assertIn(p, have)

class A(unittest.TestCase):
    H = open("admin.html", encoding="utf-8").read()
    def test_admin_html_hardening(self):
        h = self.H
        self.assertIn("Content-Security-Policy", h)
        self.assertNotIn("sessionStorage.setItem('jv_admin', KEY); } catch (err) {}\n    await load", h)
        self.assertIn("/admin/login", h)
        self.assertNotRegex(h, r"innerHTML\s*=")
        self.assertNotIn("get('api') || 'https", h)   # ?api= se phishing wala purana code gaya

if __name__ == "__main__":
    unittest.main(verbosity=1)

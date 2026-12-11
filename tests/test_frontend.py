import unittest
from app import create_app
from app.extensions import db
from config import Config


class FrontendTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SECRET_KEY = "frontend-test-secret-key-with-at-least-32-characters"
    JWT_SECRET_KEY = "frontend-test-secret-key-with-at-least-32-characters"
    AUTO_SEED = False


class FrontendTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(FrontendTestConfig)
        self.app.app_context().push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()

    def test_frontend_routes_render(self):
        for path in ("/", "/login", "/dashboard", "/pipeline", "/architecture", "/compare", "/analytics", "/users", "/contributors"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"<!doctype html>", response.data.lower())

    def test_static_assets_are_available(self):
        self.assertEqual(self.client.get("/static/css/app.css").status_code, 200)
        self.assertEqual(self.client.get("/static/js/app.js").status_code, 200)
        self.assertIn(b"pipeline", self.client.get("/static/js/app.js").data)

    def test_member_navigation_excludes_admin_pages(self):
        app_html = self.client.get("/").data
        app_js = self.client.get("/static/js/app.js").data
        for page in ("users", "pipeline", "architecture", "compare", "contributors"):
            with self.subTest(page=page):
                self.assertIn(f'data-page="{page}" class="admin-only" hidden'.encode(), app_html)
        self.assertIn(b'user?.role !== "admin"', app_js)
        self.assertIn(b'const adminPages = ["users", "pipeline", "contributors"]', app_js)

    def test_login_links_to_public_project_pages(self):
        login_html = self.client.get("/login").data
        for path, label in ((b"/architecture", b"System Architecture"), (b"/compare", b"AI Slop vs. Engineered")):
            with self.subTest(path=path):
                self.assertIn(b'href="' + path + b'"', login_html)
                self.assertIn(label, login_html)
        app_js = self.client.get("/static/js/app.js").data
        self.assertIn(b'const publicPages = ["/architecture", "/compare"]', app_js)
        self.assertIn(b'public-project-page', app_js)

    def test_contributors_frontend_includes_estifanie(self):
        app_html = self.client.get("/").data
        app_js = self.client.get("/static/js/app.js").data
        self.assertIn(b'data-page="contributors"', app_html)
        self.assertIn(b'ESTIFANIE FERNANDO', app_js)

    def test_glassmorphism_styles_are_available(self):
        css = self.client.get("/static/css/app.css").data
        self.assertIn(b"Glassmorphism visual system", css)
        self.assertIn(b"backdrop-filter", css)


if __name__ == "__main__":
    unittest.main()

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

    def test_project_pages_render_without_initial_dashboard_flash(self):
        for path, title in (
            ("/pipeline", "Processing Pipeline"),
            ("/architecture", "System Architecture"),
            ("/compare", "Slop vs Engineered"),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertIn(f'<body class="app-body public-project-initial">'.encode(), response.data)
                self.assertIn(f'<h1 id="page-title">{title}</h1>'.encode(), response.data)

    def test_static_assets_are_available(self):
        self.assertEqual(self.client.get("/static/css/app.css").status_code, 200)
        self.assertEqual(self.client.get("/static/js/app.js").status_code, 200)
        self.assertIn(b"pipeline", self.client.get("/static/js/app.js").data)

    def test_species_color_picker_and_white_architecture(self):
        app_js = self.client.get("/static/js/app.js").data
        architecture = self.client.get("/docs/architecture.html").data
        self.assertIn(b'name:"color",label:"Label color",type:"color"', app_js)
        self.assertIn(b"background:${color}", app_js)
        self.assertIn(b"--bg:#fff;--panel:#fff", architecture)
        self.assertNotIn(b"prefers-color-scheme:dark", architecture)

    def test_site_form_uses_province_filtered_philippine_localities(self):
        app_js = self.client.get("/static/js/app.js").data
        self.assertIn(b'fetchRows("v2/provinces")', app_js)
        self.assertIn(b'fetchRows("v2/cities-municipalities")', app_js)
        self.assertIn(b'place.province === provinceName', app_js)
        self.assertIn(b'label:"Municipality / City"', app_js)
        self.assertIn(b'name:"latitude",label:"Latitude",type:"number",step:"any"', app_js)
        self.assertIn(b'name:"longitude",label:"Longitude",type:"number",step:"any"', app_js)
        self.assertIn(b'field.step !== undefined ? ` step="${escapeHtml(field.step)}"` : ""', app_js)

    def test_leaflet_stylesheet_integrity_hash_matches_cdn_asset(self):
        app_html = self.client.get("/").data
        self.assertIn(
            b'integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="',
            app_html,
        )

    def test_member_navigation_excludes_admin_pages(self):
        app_html = self.client.get("/").data
        app_js = self.client.get("/static/js/app.js").data
        for page in ("users", "contributors", "monitoring", "analytics"):
            with self.subTest(page=page):
                self.assertIn(f'data-page="{page}" class="admin-only" hidden'.encode(), app_html)
        self.assertIn(b'user?.role !== "admin"', app_js)
        self.assertIn(b'const adminPages = ["users", "contributors", "monitoring", "monitoring/import", "analytics"]', app_js)
        self.assertIn(b'user?.role === "admin" ? api(`/api/reports/survival-by-site${filterQuery}`) : Promise.resolve([])', app_js)
        self.assertIn(b'user?.role === "admin" ? `<section class="panel">', app_js)

    def test_project_tools_are_on_dashboard_instead_of_sidebar(self):
        app_html = self.client.get("/").data
        app_js = self.client.get("/static/js/app.js").data
        for page in ("pipeline", "architecture", "compare"):
            with self.subTest(page=page):
                self.assertNotIn(f'data-page="{page}"'.encode(), app_html)
                self.assertIn(f'href="/{page}"'.encode(), app_js)
        self.assertIn(b'user?.role === "admin" ? \'<a class="button button-secondary" href="/pipeline">', app_js)

    def test_login_links_to_public_project_pages(self):
        login_html = self.client.get("/login").data
        self.assertIn(b'href="/pipeline"', login_html)
        self.assertIn(b'class="login-projects"', login_html)
        self.assertNotIn(b"Open the pipeline without signing in. Administrators can run it.", login_html)
        self.assertNotIn(b'class="login-explore"', login_html)
        for path, label in ((b"/architecture", b"System Architecture"), (b"/compare", b"AI Slop vs. Engineered")):
            with self.subTest(path=path):
                self.assertIn(b'href="' + path + b'"', login_html)
                self.assertIn(label, login_html)
        app_js = self.client.get("/static/js/app.js").data
        self.assertIn(b'const publicPages = ["/architecture", "/compare", "/pipeline"]', app_js)
        self.assertIn(b'public-project-page', app_js)
        self.assertIn(b'Pipeline run history', app_js)

    def test_contributors_frontend_includes_team_members(self):
        app_html = self.client.get("/").data
        app_js = self.client.get("/static/js/app.js").data
        self.assertIn(b'data-page="contributors"', app_html)
        self.assertIn(b'ESTIFANIE FERNANDO', app_js)
        self.assertIn(b'handle:"@23ln5400ms-cmd"', app_js)
        self.assertIn(b'handle:"@httpaniii"', app_js)
        self.assertIn(b'name:"IAN GEOFREY SANGALANG"', app_js)
        self.assertIn(b'handle:"@Geo-1818"', app_js)
        self.assertIn(b'role:"Backend Development"', app_js)

    def test_glassmorphism_styles_are_available(self):
        css = self.client.get("/static/css/app.css").data
        self.assertIn(b"Glassmorphism visual system", css)
        self.assertIn(b"backdrop-filter", css)

    def test_monitoring_pagination_and_polished_table_are_available(self):
        app_js = self.client.get("/static/js/app.js").data
        css = self.client.get("/static/css/app.css").data
        self.assertIn(b"/api/monitoring?page=${page}&per_page=10", app_js)
        self.assertIn(b'data-monitoring-page="${item}"', app_js)
        self.assertIn(b"paginationControls(pagination)", app_js)
        self.assertIn(b".pagination-bar", css)
        self.assertIn(b".monitoring-page-header", css)
        self.assertIn(b".count-alive", css)

    def test_dashboard_city_filter_and_responsive_styles_are_available(self):
        app_js = self.client.get("/static/js/app.js").data
        css = self.client.get("/static/css/app.css").data
        self.assertIn(b'id="dashboard-city-filter"', app_js)
        self.assertIn(b'/api/reports/dashboard${filterQuery}', app_js)
        self.assertIn(b"renderDashboard(event.target.value)", app_js)
        self.assertIn(b".dashboard-filter", css)
        self.assertIn(b"@media (max-width:380px)", css)

    def test_monitoring_csv_import_ui_is_available(self):
        app_js = self.client.get("/static/js/app.js").data
        css = self.client.get("/static/css/app.css").data
        csv_template = self.client.get(
            "/static/csv/survival-monitoring-template.csv"
        )
        self.assertIn(b'"/api/monitoring/import"', app_js)
        self.assertIn(b"Import a File", app_js)
        self.assertIn(b'href="/monitoring/import"', app_js)
        self.assertIn(b"Import Survival Monitoring", app_js)
        self.assertIn(b"Download sample CSV", app_js)
        self.assertIn(b"seedling_record_id,monitoring_date", app_js)
        self.assertIn(b".csv-import-panel", css)
        self.assertEqual(csv_template.status_code, 200)
        self.assertIn(b"seedling_record_id,monitoring_date", csv_template.data)

    def test_monitoring_import_route_renders(self):
        response = self.client.get("/monitoring/import")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<h1 id="page-title">Import Monitoring CSV</h1>', response.data)


if __name__ == "__main__":
    unittest.main()

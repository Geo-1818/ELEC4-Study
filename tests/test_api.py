import io
import unittest
from datetime import date

from app import create_app
from app.extensions import db
from app.models import MonitoringRecord, PlantingActivity, PlantingSite, SeedlingRecord, TreeSpecies, User
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SECRET_KEY = "test-secret-key-with-at-least-32-characters"
    JWT_SECRET_KEY = "test-secret-key-with-at-least-32-characters"
    AUTO_SEED = False


class APITestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.app.app_context().push()
        db.create_all()
        self.admin = User(name="Admin", username="admin", role="admin")
        self.admin.set_password("Admin123!")
        db.session.add(self.admin)
        db.session.commit()
        self.client = self.app.test_client()
        login = self.client.post("/api/auth/login", json={"username": "admin", "password": "Admin123!"})
        self.token = login.get_json()["data"]["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def tearDown(self):
        db.session.remove()
        db.drop_all()

    def test_login_health_and_error_format(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        response = self.client.post("/api/auth/login", json={"username": "bad", "password": "bad"})
        self.assertEqual(response.status_code, 401)
        self.assertIn("error", response.get_json())
        self.assertEqual(self.client.get("/api/does-not-exist").status_code, 404)

    def test_registration_and_delete_status(self):
        registration = self.client.post("/api/auth/register", json={
            "name": "New Member",
            "username": "new-member",
            "password": "Member123!",
        })
        self.assertEqual(registration.status_code, 201)
        duplicate = self.client.post("/api/auth/register", json={
            "name": "Duplicate Member",
            "username": "new-member",
            "password": "Member123!",
        })
        self.assertEqual(duplicate.status_code, 409)

        unauthorized = self.client.post("/api/sites", json={"name": "Unauthorized"})
        self.assertEqual(unauthorized.status_code, 401)

        created = self.client.post("/api/sites", headers=self.headers, json={"name": "Delete Me"})
        self.assertEqual(created.status_code, 201)
        deleted = self.client.delete(f"/api/sites/{created.get_json()['data']['id']}", headers=self.headers)
        self.assertEqual(deleted.status_code, 204)

    def test_site_coordinates_preserve_decimal_precision(self):
        latitude = 16.111111122121
        longitude = 120.123456789012
        created = self.client.post("/api/sites", headers=self.headers, json={
            "name": "Precise Location",
            "latitude": latitude,
            "longitude": longitude,
        })
        self.assertEqual(created.status_code, 201)
        site_id = created.get_json()["data"]["id"]
        self.assertEqual(created.get_json()["data"]["latitude"], latitude)
        self.assertEqual(created.get_json()["data"]["longitude"], longitude)

        updated_latitude = 16.222222233232
        updated_longitude = 120.234567890123
        updated = self.client.put(f"/api/sites/{site_id}", headers=self.headers, json={
            "latitude": updated_latitude,
            "longitude": updated_longitude,
        })
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["data"]["latitude"], updated_latitude)
        self.assertEqual(updated.get_json()["data"]["longitude"], updated_longitude)

    def test_species_color_is_persisted_and_reported(self):
        created = self.client.post("/api/species", headers=self.headers, json={
            "name": "Red Lauan",
            "color": "#123abc",
        })
        self.assertEqual(created.status_code, 201)
        species_id = created.get_json()["data"]["id"]
        self.assertEqual(created.get_json()["data"]["color"], "#123abc")

        invalid = self.client.put(f"/api/species/{species_id}", headers=self.headers, json={
            "color": "not-a-color",
        })
        self.assertEqual(invalid.status_code, 422)

        report = self.client.get("/api/reports/survival-by-species", headers=self.headers)
        self.assertEqual(report.status_code, 200)
        row = next(item for item in report.get_json()["data"] if item["species_id"] == species_id)
        self.assertEqual(row["color"], "#123abc")

    def test_monitoring_validation_and_creation(self):
        site = PlantingSite(name="Test Site", municipality="Lingayen")
        db.session.add(site)
        db.session.flush()
        activity = PlantingActivity(name="Test Planting", site_id=site.id, planting_date=date(2026, 7, 15), created_by_id=self.admin.id)
        species = TreeSpecies(name="Narra")
        db.session.add_all([activity, species])
        db.session.flush()
        seedling = SeedlingRecord(activity_id=activity.id, species_id=species.id, quantity_planted=50)
        db.session.add(seedling)
        db.session.commit()

        invalid = self.client.post("/api/monitoring", headers=self.headers, json={
            "seedling_record_id": seedling.id, "monitoring_date": "2026-09-15",
            "alive_count": 40, "dead_count": 15, "missing_count": 0,
        })
        self.assertIn(invalid.status_code, (400, 422))
        valid = self.client.post("/api/monitoring", headers=self.headers, json={
            "seedling_record_id": seedling.id, "monitoring_date": "2026-09-15",
            "alive_count": 40, "dead_count": 8, "missing_count": 2,
        })
        self.assertEqual(valid.status_code, 201)
        self.assertEqual(valid.get_json()["data"]["survival_rate"], 80.0)

        second = self.client.post("/api/monitoring", headers=self.headers, json={
            "seedling_record_id": seedling.id, "monitoring_date": "2026-09-16",
            "alive_count": 42, "dead_count": 6, "missing_count": 2,
        })
        self.assertEqual(second.status_code, 201)
        paginated = self.client.get("/api/monitoring?page=1&per_page=1", headers=self.headers)
        payload = paginated.get_json()
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["pagination"], {
            "page": 1,
            "per_page": 1,
            "total": 2,
            "total_pages": 2,
        })

    def test_dashboard_municipality_filter(self):
        alaminos = PlantingSite(name="Alaminos Site", municipality="Alaminos")
        lingayen = PlantingSite(name="Lingayen Site", municipality="Lingayen")
        db.session.add_all([alaminos, lingayen])
        db.session.flush()
        activity_a = PlantingActivity(
            name="Alaminos Activity", site_id=alaminos.id,
            planting_date=date(2026, 7, 15), created_by_id=self.admin.id,
        )
        activity_l = PlantingActivity(
            name="Lingayen Activity", site_id=lingayen.id,
            planting_date=date(2026, 7, 15), created_by_id=self.admin.id,
        )
        species = TreeSpecies(name="Narra")
        db.session.add_all([activity_a, activity_l, species])
        db.session.flush()
        db.session.add_all([
            SeedlingRecord(activity_id=activity_a.id, species_id=species.id, quantity_planted=40),
            SeedlingRecord(activity_id=activity_l.id, species_id=species.id, quantity_planted=60),
        ])
        db.session.commit()

        response = self.client.get(
            "/api/reports/dashboard?municipality=Alaminos",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        dashboard = response.get_json()["data"]
        self.assertEqual(dashboard["total_sites"], 1)
        self.assertEqual(dashboard["total_activities"], 1)
        self.assertEqual(dashboard["seedlings_planted"], 40)

    def test_monitoring_csv_import(self):
        site = PlantingSite(name="Import Site", municipality="Alaminos")
        db.session.add(site)
        db.session.flush()
        activity = PlantingActivity(
            name="Import Activity", site_id=site.id,
            planting_date=date(2026, 7, 15), created_by_id=self.admin.id,
        )
        species = TreeSpecies(name="Narra")
        db.session.add_all([activity, species])
        db.session.flush()
        seedling = SeedlingRecord(
            activity_id=activity.id,
            species_id=species.id,
            quantity_planted=100,
        )
        db.session.add(seedling)
        db.session.commit()

        csv_data = (
            "seedling_record_id,monitoring_date,alive_count,dead_count,"
            "missing_count,notes\n"
            f"{seedling.id},2026-12-17,80,15,5,Valid row\n"
            f"{seedling.id},2026-12-18,90,20,0,Invalid total\n"
        )
        response = self.client.post(
            "/api/monitoring/import",
            headers=self.headers,
            data={"file": (io.BytesIO(csv_data.encode("utf-8")), "monitoring.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()["data"]
        self.assertEqual(payload["imported"], 1)
        self.assertEqual(len(payload["rejected"]), 1)
        self.assertEqual(MonitoringRecord.query.count(), 1)

    def test_crud_404_403_and_conflict(self):
        self.assertEqual(self.client.get("/api/sites/9999", headers=self.headers).status_code, 404)
        member = User(name="Member", username="member", role="member")
        member.set_password("Member123!")
        db.session.add(member)
        db.session.commit()
        login = self.client.post("/api/auth/login", json={"username": "member", "password": "Member123!"})
        member_headers = {"Authorization": f"Bearer {login.get_json()['data']['access_token']}"}
        self.assertEqual(self.client.get("/api/users", headers=member_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/monitoring", headers=member_headers).status_code, 403)
        self.assertEqual(self.client.post("/api/monitoring", headers=member_headers, json={}).status_code, 403)
        self.assertEqual(self.client.get("/api/reports/dashboard", headers=member_headers).status_code, 200)
        self.assertEqual(self.client.get("/api/reports/survival-by-site", headers=member_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/reports/survival-by-species", headers=member_headers).status_code, 403)
        duplicate = self.client.post("/api/users", headers=self.headers, json={"name": "Duplicate", "username": "admin", "password": "Admin123!", "role": "admin"})
        self.assertEqual(duplicate.status_code, 409)


if __name__ == "__main__":
    unittest.main()

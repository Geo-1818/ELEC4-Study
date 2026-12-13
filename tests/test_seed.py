import unittest
from app import create_app
from app.extensions import db
from app.models import MonitoringRecord, PlantingActivity, PlantingSite, SeedlingRecord, TreeSpecies, User
from scripts.seed import DEMO_ACTIVITIES, seed_database
from config import Config


class SeedTestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SECRET_KEY = "seed-test-secret-key-with-at-least-32-characters"
    JWT_SECRET_KEY = "seed-test-secret-key-with-at-least-32-characters"
    AUTO_SEED = False


class SeedTestCase(unittest.TestCase):
    def test_seed_counts_and_known_accounts(self):
        app = create_app(SeedTestConfig)
        with app.app_context():
            db.create_all()
            seed_database(app=app)
            self.assertGreaterEqual(User.query.filter_by(role="admin").count(), 20)
            self.assertGreaterEqual(User.query.filter_by(role="member").count(), 20)
            self.assertGreaterEqual(PlantingSite.query.count(), 20)
            self.assertGreaterEqual(TreeSpecies.query.count(), 20)
            self.assertGreaterEqual(PlantingActivity.query.count(), 20)
            demo_activities = PlantingActivity.query.filter(
                PlantingActivity.notes.like("Demo scenario (fictional):%")
            ).all()
            self.assertEqual(len(demo_activities), 20)
            self.assertEqual(len({activity.name for activity in demo_activities}), 20)
            municipalities = {name: municipality for name, municipality, _ in DEMO_ACTIVITIES}
            for activity in demo_activities:
                self.assertEqual(activity.site.municipality, municipalities[activity.name])
            self.assertGreaterEqual(SeedlingRecord.query.count(), 20)
            self.assertGreaterEqual(MonitoringRecord.query.count(), 20)
            activity_count = PlantingActivity.query.count()
            seed_database(app=app)
            self.assertEqual(PlantingActivity.query.count(), activity_count)
            db.session.remove()
            db.drop_all()


if __name__ == "__main__":
    unittest.main()

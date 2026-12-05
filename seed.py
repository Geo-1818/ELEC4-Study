import os
from datetime import date

from app import create_app
from app.extensions import db
from app.models import (
    MonitoringRecord,
    PlantingActivity,
    PlantingSite,
    SeedlingRecord,
    TreeSpecies,
    User,
)


def seed_database(reset=False):
    app = create_app()
    with app.app_context():
        os.makedirs(app.instance_path, exist_ok=True)
        db.create_all()
        if reset:
            db.drop_all()
            db.create_all()

        admin = User.query.filter_by(username="admin").first()
        if not admin:
            admin = User(name="Development Administrator", username="admin", role="admin")
            admin.set_password(os.getenv("SEED_ADMIN_PASSWORD", "Admin123!"))
            db.session.add(admin)

        member = User.query.filter_by(username="member").first()
        if not member:
            member = User(name="Development Member", username="member", role="member")
            member.set_password(os.getenv("SEED_MEMBER_PASSWORD", "Member123!"))
            db.session.add(member)

        db.session.flush()

        if PlantingSite.query.first() is None:
            site = PlantingSite(
                name="Lingayen Coastal Reforestation Area",
                address="Coastal Road",
                municipality="Lingayen",
                province="Pangasinan",
                latitude=16.0218,
                longitude=120.2319,
                area_hectares=2.5,
            )
            db.session.add(site)

            species = [
                TreeSpecies(name="Narra", scientific_name="Pterocarpus indicus"),
                TreeSpecies(name="Mangrove", scientific_name="Rhizophora apiculata"),
            ]
            db.session.add_all(species)
            db.session.flush()

            db.session.flush()
            activity = PlantingActivity(
                name="Group 10 Community Tree Planting",
                site_id=site.id,
                planting_date=date(2026, 7, 15),
                notes="Development seed record for demonstration.",
                created_by_id=admin.id,
            )
            db.session.add(activity)
            db.session.flush()

            narra = SeedlingRecord(activity_id=activity.id, species_id=species[0].id, quantity_planted=100)
            mangrove = SeedlingRecord(activity_id=activity.id, species_id=species[1].id, quantity_planted=80)
            db.session.add_all([narra, mangrove])
            db.session.flush()

            db.session.add_all([
                MonitoringRecord(
                    seedling_record_id=narra.id,
                    monitoring_date=date(2026, 9, 15),
                    alive_count=92,
                    dead_count=6,
                    missing_count=2,
                    notes="First development monitoring.",
                ),
                MonitoringRecord(
                    seedling_record_id=mangrove.id,
                    monitoring_date=date(2026, 9, 15),
                    alive_count=74,
                    dead_count=4,
                    missing_count=2,
                    notes="First development monitoring.",
                ),
            ])

        db.session.commit()
        print("Development data seeded.")


if __name__ == "__main__":
    seed_database(reset="--reset" in __import__("sys").argv)

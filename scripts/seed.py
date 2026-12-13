import os
from datetime import date, timedelta

from app import create_app
from app.extensions import db
from app.models import MonitoringRecord, PlantingActivity, PlantingSite, SeedlingRecord, TreeSpecies, User


SITES = [
    ("Lingayen Coastal Forest", "Lingayen", 16.0218, 120.2319),
    ("Alaminos Mangrove Site", "Alaminos", 16.1560, 119.9814),
    ("San Carlos Watershed", "San Carlos", 15.9281, 120.3477),
    ("Dagupan Green Belt", "Dagupan", 16.0439, 120.3333),
    ("Urdaneta Agroforest", "Urdaneta", 15.9768, 120.5719),
]

SPECIES = [
    ("Narra", "Pterocarpus indicus"),
    ("Mangrove", "Rhizophora apiculata"),
    ("Molave", "Vitex parviflora"),
    ("Mahogany", "Swietenia macrophylla"),
    ("Bakawan", "Rhizophora mucronata"),
]

DEMO_ACTIVITIES = [
    ("Lingayen Gulf Mangrove Restoration", "Lingayen", "Demo scenario (fictional): Community volunteers planted bakawan along a coastal buffer and scheduled survival checks."),
    ("Alaminos Estuary Mangrove Recovery", "Alaminos", "Demo scenario (fictional): The planting team restored mangrove cover near an estuary and recorded the area for follow-up monitoring."),
    ("San Carlos Watershed Rehabilitation", "San Carlos", "Demo scenario (fictional): Native seedlings were planted in a watershed buffer with erosion-control follow-up."),
    ("Dagupan Riverbank Greening Drive", "Dagupan", "Demo scenario (fictional): Volunteers established native shade trees along a riverbank to strengthen riparian cover."),
    ("Urdaneta Agroforestry Demonstration", "Urdaneta", "Demo scenario (fictional): Farmers tested a mixed tree-and-crop layout along a community-managed field."),
    ("Lingayen Coastal Buffer Replanting", "Lingayen", "Demo scenario (fictional): A second planting phase replaced gaps in a coastal windbreak and marked seedlings for survival checks."),
    ("Alaminos Coastal Greenbelt Planting", "Alaminos", "Demo scenario (fictional): Local volunteers expanded a greenbelt with salt-tolerant native species."),
    ("San Carlos Riparian Corridor Planting", "San Carlos", "Demo scenario (fictional): Tree seedlings were planted along a stream corridor with a maintenance visit planned after the rainy season."),
    ("Dagupan Urban Greenbelt Tree Planting", "Dagupan", "Demo scenario (fictional): The activity added shade trees to a neighborhood greenbelt and logged the planting site for monitoring."),
    ("Urdaneta Farm Boundary Tree Planting", "Urdaneta", "Demo scenario (fictional): Farmers planted mixed native trees along field boundaries to create shelter and improve tree cover."),
    ("Lingayen Riverbank Native Tree Drive", "Lingayen", "Demo scenario (fictional): Community members planted native trees along a riverbank and recorded locations for later inspection."),
    ("Alaminos Watershed Native Tree Drive", "Alaminos", "Demo scenario (fictional): Native tree seedlings were planted near a watershed area with a follow-up maintenance schedule."),
    ("San Carlos Hillside Erosion Control Planting", "San Carlos", "Demo scenario (fictional): The planting focused on stabilizing a hillside using locally appropriate tree species."),
    ("Dagupan Creekside Buffer Restoration", "Dagupan", "Demo scenario (fictional): Volunteers replanted a creekside buffer and noted the area for future survival surveys."),
    ("Urdaneta Roadside Shade Tree Planting", "Urdaneta", "Demo scenario (fictional): Shade trees were planted along a community road with watering and maintenance visits planned."),
    ("Lingayen Community Forest Enrichment", "Lingayen", "Demo scenario (fictional): Native seedlings were added to an existing community forest for canopy enrichment."),
    ("Alaminos Community Nursery Outplanting", "Alaminos", "Demo scenario (fictional): Nursery-grown native seedlings were transferred to a restoration plot and tagged for monitoring."),
    ("San Carlos Native Canopy Enrichment", "San Carlos", "Demo scenario (fictional): The team enriched an existing tree stand with native seedlings and documented its monitoring area."),
    ("Dagupan Schoolyard Native Tree Drive", "Dagupan", "Demo scenario (fictional): Volunteers planted native shade trees on a school green space with a care schedule."),
    ("Urdaneta Community Forest Enrichment", "Urdaneta", "Demo scenario (fictional): Community members added native tree seedlings to a forest plot and planned a survival check."),
]


def seed_database(reset=False, app=None):
    app = app or create_app()
    with app.app_context():
        os.makedirs(app.instance_path, exist_ok=True)
        db.create_all()
        if reset:
            db.drop_all()
            db.create_all()

        for i in range(20):
            username = "admin" if i == 0 else f"admin{i + 1}"
            if not User.query.filter_by(username=username).first():
                user = User(name=f"Made-up Administrator {i + 1}", username=username, role="admin")
                user.set_password(os.getenv("SEED_ADMIN_PASSWORD", "Admin123!") if i == 0 else "Admin123!")
                db.session.add(user)
        for i in range(20):
            username = "member" if i == 0 else f"member{i + 1}"
            if not User.query.filter_by(username=username).first():
                user = User(name=f"Made-up Member {i + 1}", username=username, role="member")
                user.set_password(os.getenv("SEED_MEMBER_PASSWORD", "Member123!") if i == 0 else "Member123!")
                db.session.add(user)
        db.session.flush()

        admin = User.query.filter_by(username="admin").first()
        if PlantingSite.query.count() < 20:
            i = 0
            while PlantingSite.query.count() < 20:
                base = SITES[i % len(SITES)]
                name = f"{base[1]} Community Forest {i + 1}"
                if PlantingSite.query.filter_by(name=name).first():
                    i += 1
                    continue
                site = PlantingSite(
                    name=name,
                    municipality=base[1],
                    province="Pangasinan",
                    latitude=base[2] + (i % 5) * 0.002,
                    longitude=base[3] + (i % 7) * 0.002,
                    area_hectares=round(1.5 + i * 0.35, 2),
                )
                db.session.add(site)
                db.session.flush()
                i += 1
        db.session.flush()

        if TreeSpecies.query.count() < 20:
            i = 0
            while TreeSpecies.query.count() < 20:
                common, scientific = SPECIES[i % len(SPECIES)]
                name = f"{common} {i + 1}"
                if not TreeSpecies.query.filter_by(name=name).first():
                    db.session.add(TreeSpecies(name=name, scientific_name=scientific))
                    db.session.flush()
                i += 1
        db.session.flush()

        sites = PlantingSite.query.order_by(PlantingSite.id).limit(20).all()
        sites_by_municipality = {}
        for site in sites:
            sites_by_municipality.setdefault(site.municipality, []).append(site)
        species = TreeSpecies.query.limit(20).all()
        legacy_demo_note = "Made-up demonstration planting record."
        demo_note_prefix = "Demo scenario (fictional):"
        site_offsets = {}
        for i, (name, municipality, notes) in enumerate(DEMO_ACTIVITIES):
            activity = PlantingActivity.query.filter_by(name=name).first()
            if activity and not (activity.notes or "").startswith(demo_note_prefix):
                continue
            if not activity:
                legacy = PlantingActivity.query.filter_by(name=f"Community Planting Activity {i + 1}").first()
                if legacy and legacy.notes == legacy_demo_note:
                    activity = legacy
                    activity.name = name
                else:
                    activity = PlantingActivity(
                        name=name,
                        created_by_id=admin.id,
                    )
                    db.session.add(activity)
            activity.notes = notes
            matching_sites = sites_by_municipality.get(municipality)
            if not matching_sites:
                raise ValueError(f"No demo planting site found in {municipality}.")
            offset = site_offsets.get(municipality, 0)
            activity.site_id = matching_sites[offset % len(matching_sites)].id
            site_offsets[municipality] = offset + 1
            activity.planting_date = date(2025, 1, 1) + timedelta(days=i * 12)
        db.session.flush()

        activities = PlantingActivity.query.limit(20).all()
        if SeedlingRecord.query.count() < 20:
            i = 0
            while SeedlingRecord.query.count() < 20:
                activity = activities[i % len(activities)]
                species_item = species[i % len(species)]
                existing = SeedlingRecord.query.filter_by(
                    activity_id=activity.id,
                    species_id=species_item.id,
                ).first()
                if not existing:
                    db.session.add(SeedlingRecord(
                        activity_id=activity.id,
                        species_id=species_item.id,
                        quantity_planted=80 + i * 7,
                    ))
                    db.session.flush()
                i += 1
        db.session.flush()

        seedlings = SeedlingRecord.query.limit(20).all()
        if MonitoringRecord.query.count() < 20:
            i = 0
            while MonitoringRecord.query.count() < 20:
                seedling = seedlings[i % len(seedlings)]
                planted = seedling.quantity_planted
                alive = max(0, planted - (i % 8) * 2)
                dead = min((i % 5), planted - alive)
                missing = planted - alive - dead
                monitoring_date = date(2026, 1, 1) + timedelta(days=i * 15)
                existing = MonitoringRecord.query.filter_by(
                    seedling_record_id=seedling.id,
                    monitoring_date=monitoring_date,
                ).first()
                if not existing:
                    db.session.add(MonitoringRecord(
                        seedling_record_id=seedling.id,
                        monitoring_date=monitoring_date,
                        alive_count=alive,
                        dead_count=dead,
                        missing_count=missing,
                        notes="Made-up monitoring record.",
                    ))
                    db.session.flush()
                i += 1
        db.session.commit()
        print_verification(app)
        print("Seed complete: at least 20 users per role, core records, and 20 demo planting activities.")


def print_verification(app):
    with app.app_context():
        tables = (
            ("users - admin", User.query.filter_by(role="admin").count()),
            ("users - member", User.query.filter_by(role="member").count()),
            ("planting_sites", PlantingSite.query.count()),
            ("tree_species", TreeSpecies.query.count()),
            ("planting_activities", PlantingActivity.query.count()),
            ("planting_activities - demo", PlantingActivity.query.filter(
                PlantingActivity.notes.like("Demo scenario (fictional):%")
            ).count()),
            ("seedling_records", SeedlingRecord.query.count()),
            ("monitoring_records", MonitoringRecord.query.count()),
            ("pipeline_runs", __import__("app.models", fromlist=["PipelineRun"]).PipelineRun.query.count()),
        )
        print("Table record counts:")
        for name, count in tables:
            print(f"- {name}: {count}")


if __name__ == "__main__":
    import sys
    if "--verify" in sys.argv:
        app = create_app()
        print_verification(app)
    else:
        seed_database(reset="--reset" in sys.argv)

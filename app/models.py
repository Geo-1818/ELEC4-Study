from datetime import date, datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class User(TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="member")

    activities = db.relationship("PlantingActivity", back_populates="created_by")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "username": self.username,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PlantingSite(TimestampMixin, db.Model):
    __tablename__ = "planting_sites"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(255))
    municipality = db.Column(db.String(100))
    province = db.Column(db.String(100))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    area_hectares = db.Column(db.Float)

    activities = db.relationship("PlantingActivity", back_populates="site", cascade="all, delete")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "municipality": self.municipality,
            "province": self.province,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "area_hectares": self.area_hectares,
        }


class TreeSpecies(TimestampMixin, db.Model):
    __tablename__ = "tree_species"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    scientific_name = db.Column(db.String(150))
    description = db.Column(db.Text)
    color = db.Column(db.String(7))

    planting_records = db.relationship("SeedlingRecord", back_populates="species", cascade="all, delete")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "scientific_name": self.scientific_name,
            "description": self.description,
            "color": self.color or species_color(self.id),
        }


def species_color(species_id):
    palette = (
        "#277153", "#2f75b5", "#d97706", "#7c3aed", "#be185d",
        "#0f766e", "#9333ea", "#c2410c", "#2563eb", "#059669",
        "#dc2626", "#0891b2", "#65a30d", "#4f46e5", "#db2777",
        "#0369a1", "#15803d", "#b45309", "#6d28d9", "#a21caf",
    )
    return palette[((species_id or 1) - 1) % len(palette)]


class PlantingActivity(TimestampMixin, db.Model):
    __tablename__ = "planting_activities"

    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey("planting_sites.id"), nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    planting_date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text)

    site = db.relationship("PlantingSite", back_populates="activities")
    created_by = db.relationship("User", back_populates="activities")
    seedling_records = db.relationship("SeedlingRecord", back_populates="activity", cascade="all, delete")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "site_id": self.site_id,
            "site_name": self.site.name if self.site else None,
            "created_by_id": self.created_by_id,
            "planting_date": self.planting_date.isoformat(),
            "notes": self.notes,
        }


class SeedlingRecord(TimestampMixin, db.Model):
    __tablename__ = "seedling_records"

    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey("planting_activities.id"), nullable=False, index=True)
    species_id = db.Column(db.Integer, db.ForeignKey("tree_species.id"), nullable=False, index=True)
    quantity_planted = db.Column(db.Integer, nullable=False)

    activity = db.relationship("PlantingActivity", back_populates="seedling_records")
    species = db.relationship("TreeSpecies", back_populates="planting_records")
    monitoring_records = db.relationship("MonitoringRecord", back_populates="seedling_record", cascade="all, delete")

    __table_args__ = (
        db.CheckConstraint("quantity_planted >= 0", name="ck_seedling_quantity_nonnegative"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "activity_id": self.activity_id,
            "species_id": self.species_id,
            "species_name": self.species.name if self.species else None,
            "quantity_planted": self.quantity_planted,
        }


class MonitoringRecord(TimestampMixin, db.Model):
    __tablename__ = "monitoring_records"

    id = db.Column(db.Integer, primary_key=True)
    seedling_record_id = db.Column(db.Integer, db.ForeignKey("seedling_records.id"), nullable=False, index=True)
    monitoring_date = db.Column(db.Date, nullable=False)
    alive_count = db.Column(db.Integer, nullable=False)
    dead_count = db.Column(db.Integer, nullable=False)
    missing_count = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text)

    seedling_record = db.relationship("SeedlingRecord", back_populates="monitoring_records")

    __table_args__ = (
        db.CheckConstraint("alive_count >= 0", name="ck_monitor_alive_nonnegative"),
        db.CheckConstraint("dead_count >= 0", name="ck_monitor_dead_nonnegative"),
        db.CheckConstraint("missing_count >= 0", name="ck_monitor_missing_nonnegative"),
    )

    def survival_rate(self):
        total = self.seedling_record.quantity_planted
        if total == 0:
            return 0.0
        return round((self.alive_count / total) * 100, 2)

    def to_dict(self):
        return {
            "id": self.id,
            "seedling_record_id": self.seedling_record_id,
            "monitoring_date": self.monitoring_date.isoformat(),
            "alive_count": self.alive_count,
            "dead_count": self.dead_count,
            "missing_count": self.missing_count,
            "total_seedlings_planted": self.seedling_record.quantity_planted,
            "survival_rate": self.survival_rate(),
            "notes": self.notes,
        }


class PipelineRun(TimestampMixin, db.Model):
    __tablename__ = "pipeline_runs"

    id = db.Column(db.Integer, primary_key=True)
    started_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), nullable=False, default="running")
    source = db.Column(db.String(255), nullable=False, default="sample")
    rejected_count = db.Column(db.Integer, nullable=False, default=0)
    rejected_json = db.Column(db.Text)
    stage_logs = db.relationship("PipelineStageLog", back_populates="run", cascade="all, delete")


class PipelineStageLog(db.Model):
    __tablename__ = "pipeline_stage_logs"

    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(db.Integer, db.ForeignKey("pipeline_runs.id"), nullable=False, index=True)
    stage_name = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    records_in = db.Column(db.Integer, nullable=False, default=0)
    records_out = db.Column(db.Integer, nullable=False, default=0)
    error_count = db.Column(db.Integer, nullable=False, default=0)
    duration_ms = db.Column(db.Integer, nullable=False, default=0)

    run = db.relationship("PipelineRun", back_populates="stage_logs")


class ProcessedMonitoringRecord(db.Model):
    __tablename__ = "processed_monitoring_records"

    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(db.Integer, db.ForeignKey("pipeline_runs.id"), nullable=False, index=True)
    source_record_id = db.Column(db.String(100), nullable=False)
    planted = db.Column(db.Integer, nullable=False)
    alive = db.Column(db.Integer, nullable=False)
    dead = db.Column(db.Integer, nullable=False)
    missing = db.Column(db.Integer, nullable=False)
    monitoring_date = db.Column(db.Date, nullable=False)
    species = db.Column(db.String(150))
    site = db.Column(db.String(150))
    municipality = db.Column(db.String(100))
    province = db.Column(db.String(100))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    survival_rate = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("run_id", "source_record_id", name="uq_processed_record_per_run"),
        db.CheckConstraint("planted >= 0", name="ck_processed_planted_nonnegative"),
        db.CheckConstraint("alive >= 0", name="ck_processed_alive_nonnegative"),
        db.CheckConstraint("dead >= 0", name="ck_processed_dead_nonnegative"),
        db.CheckConstraint("missing >= 0", name="ck_processed_missing_nonnegative"),
    )

    run = db.relationship("PipelineRun")

    def to_dict(self):
        return {
            "id": self.id,
            "run_id": self.run_id,
            "record_id": self.source_record_id,
            "planted": self.planted,
            "alive": self.alive,
            "dead": self.dead,
            "missing": self.missing,
            "monitoring_date": self.monitoring_date.isoformat(),
            "species": self.species,
            "site": self.site,
            "municipality": self.municipality,
            "province": self.province,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "survival_rate": self.survival_rate,
            "status": self.status,
        }

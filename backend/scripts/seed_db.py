"""Idempotent database seed script for FactoryVision AI 360 (Phase 5).

Seeds clearly labeled SIMULATED demo fleet records, starter automotive components,
starter configurable assembly rules, and sample simulated production records.
Safe to run multiple times without creating duplicate rows.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models.entities import (
    AssemblyConfigRecord,
    AutomotiveComponent,
    Machine,
    ProductionBatch,
    ProductionRecord,
)


def seed() -> None:
    db = SessionLocal()
    try:
        # 1. Simulated machines
        machines_data = [
            ("MCH-CNC-01", "CNC Mill Line A (Simulated)", "M", "Line A", "Healthy", 1240.5),
            ("MCH-PRS-02", "Hydraulic Stamping Press (Simulated)", "H", "Line A", "Healthy", 1890.0),
            ("MCH-WLD-03", "Robotic Spot Welder (Simulated)", "L", "Line B", "Healthy", 960.2),
        ]
        machine_map = {}
        for code, name, mtype, line, status, hrs in machines_data:
            existing = db.scalar(select(Machine).where(Machine.machine_code == code))
            if existing is None:
                existing = Machine(
                    machine_code=code,
                    name=name,
                    machine_type=mtype,
                    line_name=line,
                    status=status,
                    is_simulated=True,
                    operating_hours=hrs,
                )
                db.add(existing)
                db.flush()
            machine_map[code] = existing

        # 2. Starter automotive components catalog
        components_data = [
            ("COMP-NUT-M12", "Hex Nut M12", "fastener", "Standard automotive wheel/chassis hex nut."),
            ("COMP-BLT-M12", "Lug Bolt M12", "fastener", "High-tensile flange bolt."),
            ("COMP-SCR-M6", "Machine Screw M6", "fastener", "Bracket mounting screw."),
            ("COMP-WSH-M12", "Flat Washer M12", "fastener", "Load-distribution steel washer."),
            ("COMP-GR-01", "Spur Gear", "drivetrain", "Precision transmission gear."),
            ("COMP-ENG-BRK", "Engine Bracket", "engine", "Structural engine bay mounting part."),
        ]
        for code, name, cat, desc in components_data:
            if db.scalar(select(AutomotiveComponent).where(AutomotiveComponent.code == code)) is None:
                db.add(AutomotiveComponent(code=code, name=name, category=cat, description=desc))

        # 3. Starter configurable assembly rules
        configs_data = [
            (
                "cfg_wheel_hub_v1",
                "Wheel Hub Fastener Assembly (Example Rule)",
                "Configurable rule: 4 bolts, 4 nuts, 4 washers.",
                {"bolt": 4, "nut": 4, "washer": 4},
                False,
                True,
            ),
            (
                "cfg_bracket_v1",
                "Engine Bracket Sub-Assembly (Example Rule)",
                "Configurable rule: 1 engine_part, 2 bolts, 2 screws, 1 gear.",
                {"engine_part": 1, "bolt": 2, "screw": 2, "gear": 1},
                False,
                True,
            ),
        ]
        for cid, name, desc, exp, allow_extra, is_def in configs_data:
            if db.scalar(select(AssemblyConfigRecord).where(AssemblyConfigRecord.config_id == cid)) is None:
                db.add(
                    AssemblyConfigRecord(
                        config_id=cid,
                        name=name,
                        description=desc,
                        expected_components=exp,
                        allow_unexpected=allow_extra,
                        is_default=is_def,
                    )
                )

        # 4. Simulated production batch + daily records (clearly tagged is_simulated=True)
        batch = db.scalar(select(ProductionBatch).where(ProductionBatch.batch_code == "SIM-BATCH-2026-01"))
        if batch is None:
            batch = ProductionBatch(
                batch_code="SIM-BATCH-2026-01",
                product_name="Wheel Hub Sub-Assembly (Simulated Demo)",
                target_quantity=200,
                completed_quantity=165,
                defect_quantity=7,
                status="active",
                is_simulated=True,
            )
            db.add(batch)
            db.flush()

            today = date.today()
            sample_days = [
                (today - timedelta(days=2), "MCH-CNC-01", 55, 55, 2, 12.0),
                (today - timedelta(days=1), "MCH-PRS-02", 60, 60, 3, 18.5),
                (today, "MCH-WLD-03", 50, 50, 2, 8.0),
            ]
            for rdate, mcode, prod, insp, defe, down in sample_days:
                db.add(
                    ProductionRecord(
                        batch_id=batch.id,
                        machine_id=machine_map[mcode].id,
                        record_date=rdate,
                        units_produced=prod,
                        units_inspected=insp,
                        units_defective=defe,
                        downtime_minutes=down,
                        is_simulated=True,
                        notes="Seeded simulated demo record — NOT real factory production output.",
                    )
                )

        db.commit()
        print("Database seed completed (idempotent).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

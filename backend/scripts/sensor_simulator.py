"""Synthetic industrial sensor data generator for FactoryVision AI 360.

ALL OUTPUTS ARE EXPLICITLY LABELED `is_simulated=True` / `data_source="synthetic_sensor_simulator"`.
Never present generated readings as real factory measurements.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import random
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV = PROJECT_ROOT / "datasets" / "synthetic_sensor_data" / "simulated_readings.csv"

SIMULATED_MACHINES: List[Dict[str, str]] = [
    {"machine_id": "MCH-CNC-01", "machine_name": "CNC Mill Line A (Simulated)", "machine_type": "M"},
    {"machine_id": "MCH-PRS-02", "machine_name": "Hydraulic Stamping Press (Simulated)", "machine_type": "H"},
    {"machine_id": "MCH-WLD-03", "machine_name": "Robotic Spot Welder (Simulated)", "machine_type": "L"},
]


@dataclass
class SensorReading:
    timestamp: str
    machine_id: str
    machine_name: str
    machine_type: str
    air_temperature_k: float
    process_temperature_k: float
    rotational_speed_rpm: int
    torque_nm: float
    tool_wear_min: int
    vibration_mm_s: float
    machine_load_pct: float
    pressure_bar: float
    operating_hours: float
    production_speed_upm: float
    is_simulated: bool = True
    data_source: str = "synthetic_sensor_simulator"


def generate_reading(
    machine: Dict[str, str],
    rng: random.Random | None = None,
    stress_mode: bool = False,
) -> SensorReading:
    r = rng or random.Random()
    if stress_mode:
        air_k = round(r.uniform(302.5, 305.0), 2)
        proc_k = round(air_k + r.uniform(10.5, 13.0), 2)
        rpm = r.randint(1200, 1420)
        torque = round(r.uniform(56.0, 74.0), 2)
        tool_wear = r.randint(195, 248)
        vibration = round(r.uniform(5.2, 8.8), 2)
        load_pct = round(r.uniform(86.0, 99.0), 1)
        pressure = round(r.uniform(6.8, 8.6), 2)
        speed = round(r.uniform(18.0, 26.0), 1)
    else:
        air_k = round(r.uniform(297.5, 301.5), 2)
        proc_k = round(air_k + r.uniform(9.2, 11.2), 2)
        rpm = r.randint(1420, 1780)
        torque = round(r.uniform(28.0, 48.0), 2)
        tool_wear = r.randint(10, 165)
        vibration = round(r.uniform(1.1, 3.6), 2)
        load_pct = round(r.uniform(45.0, 79.0), 1)
        pressure = round(r.uniform(4.8, 6.4), 2)
        speed = round(r.uniform(28.0, 42.0), 1)

    return SensorReading(
        timestamp=datetime.now(timezone.utc).isoformat(),
        machine_id=machine["machine_id"],
        machine_name=machine["machine_name"],
        machine_type=machine["machine_type"],
        air_temperature_k=air_k,
        process_temperature_k=proc_k,
        rotational_speed_rpm=rpm,
        torque_nm=torque,
        tool_wear_min=tool_wear,
        vibration_mm_s=vibration,
        machine_load_pct=load_pct,
        pressure_bar=pressure,
        operating_hours=round(r.uniform(420.0, 2600.0), 1),
        production_speed_upm=speed,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate clearly labeled synthetic sensor CSV data.")
    parser.add_argument("--samples", type=int, default=120, help="Total rows to generate")
    parser.add_argument("--stress-prob", type=float, default=0.15, help="Probability of high-stress reading")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=DEFAULT_CSV)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    rows = [
        asdict(
            generate_reading(
                SIMULATED_MACHINES[i % len(SIMULATED_MACHINES)],
                rng=rng,
                stress_mode=rng.random() < args.stress_prob,
            )
        )
        for i in range(args.samples)
    ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} clearly labeled SIMULATED sensor readings at {args.output}")


if __name__ == "__main__":
    main()

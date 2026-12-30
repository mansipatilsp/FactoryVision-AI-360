# Synthetic Industrial Sensor Data

> **Simulation Disclaimer:**
> All readings generated in this folder or via `/api/sensors/simulate-tick` are **SYNTHETIC / SIMULATED**.
> They are used solely for dashboard visualization, API communication testing, and alert threshold demonstrations — **never** presented as real factory measurements.

## Simulated Signals
- Air temperature (`K` / `°C`) & process temperature (`K` / `°C`)
- Vibration (`mm/s`)
- Rotational speed (`RPM`)
- Torque (`Nm`)
- Machine load (`%`)
- Pressure (`bar`)
- Tool wear (`min`)
- Operating hours (`h`)
- Production speed (`units/min`)

## Run Standalone Simulator
```bash
cd backend && source .venv/bin/activate
python scripts/sensor_simulator.py --samples 100
```
Writes clearly labeled CSV output (`is_simulated=True`) to `datasets/synthetic_sensor_data/simulated_readings.csv`.

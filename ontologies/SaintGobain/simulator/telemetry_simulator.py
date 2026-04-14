"""
Saint-Gobain Manufacturing Ontology — Telemetry Simulator

Generates realistic sensor readings, equipment status, and production metrics,
streaming into KQL tables via Kusto streaming ingestion. Optionally injects
anomalies on a configurable interval (one at a time, cycling through 4 types)
to trigger the Operations Agent pipeline.

Usage:
    python ontologies/SaintGobain/simulator/telemetry_simulator.py
    python ontologies/SaintGobain/simulator/telemetry_simulator.py --interval 15 --anomaly-interval 5
    python ontologies/SaintGobain/simulator/telemetry_simulator.py --no-anomalies
    python ontologies/SaintGobain/simulator/telemetry_simulator.py --sensors SG-SN-001,SG-SN-015

Auth: Uses DefaultAzureCredential (run 'az login' first).
"""

import argparse
import csv
import io
import json
import os
import random
import signal
import sys
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

from azure.identity import DefaultAzureCredential

# ---------------------------------------------------------------------------
# Globals
# ---------------------------------------------------------------------------
RUNNING = True

QUALITY_CHOICES = ["Good"] * 90 + ["Uncertain"] * 8 + ["Bad"] * 2
EQUIPMENT_STATUS_WEIGHTS = {"Operating": 75, "Idle": 15, "Maintenance": 10}
ALERT_PROBABILITY = 0.05
SEVERITY_WEIGHTS = {"Critical": 10, "Warning": 40, "Info": 50}

ANOMALY_TYPES = ["temperature", "fault", "oee", "maintenance"]


def _weighted_choice(weights: dict) -> str:
    population = list(weights.keys())
    w = list(weights.values())
    return random.choices(population, weights=w, k=1)[0]


def signal_handler(_sig, _frame):
    global RUNNING
    print("\n[Ctrl+C] Stopping simulator...")
    RUNNING = False


signal.signal(signal.SIGINT, signal_handler)

# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------

def load_config(config_path: str) -> dict:
    """Load config.json and extract simulator settings with defaults."""
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    sim = config.get("simulator", {})
    return {
        "cluster": config["kqlDatabase"]["queryServiceUri"],
        "database": config["kqlDatabase"]["name"],
        "telemetry_interval_seconds": sim.get("telemetry_interval_seconds", 30),
        "anomaly_interval_minutes": sim.get("anomaly_interval_minutes", 10),
        "sensor_ids": sim.get("sensor_ids", None),
        "enabled_anomaly_types": sim.get("enabled_anomaly_types", ANOMALY_TYPES[:]),
        "anomaly_targets": sim.get("anomaly_targets", {
            "temperature": {"sensorId": "SG-SN-015", "value": 1250},
            "fault": {"equipmentId": "SG-EQ-004"},
            "oee": {"lineId": "SG-LN-001", "value": 0.48},
            "maintenance": {"equipmentId": "SG-EQ-008"},
        }),
    }

# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_csv(filepath: str) -> list[dict]:
    with open(filepath, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_metadata(data_dir: str):
    sensors = load_csv(os.path.join(data_dir, "sensors.csv"))
    equipment = load_csv(os.path.join(data_dir, "equipment.csv"))
    lines = load_csv(os.path.join(data_dir, "lines.csv"))
    return sensors, equipment, lines

# ---------------------------------------------------------------------------
# Value generators
# ---------------------------------------------------------------------------

def generate_sensor_reading(sensor: dict) -> dict:
    min_val = float(sensor["MinValue"])
    max_val = float(sensor["MaxValue"])
    mid = (min_val + max_val) / 2.0
    std = (max_val - min_val) / 6.0
    value = random.gauss(mid, std)
    value = max(min_val * 0.95, min(max_val * 1.05, value))
    return {
        "SensorId": sensor["SensorId"],
        "Timestamp": datetime.now(timezone.utc).isoformat(),
        "Value": round(value, 2),
        "Unit": sensor["Unit"],
        "Quality": random.choice(QUALITY_CHOICES),
    }


_equipment_state: dict[str, dict] = {}


def generate_equipment_status(equip: dict, interval: int) -> dict:
    """Generate equipment status matching KQL schema:
    EquipmentId, Timestamp, RunTimeMinutes, DownTimeMinutes, OperatingStatus
    """
    eid = equip["EquipmentId"]
    if eid not in _equipment_state:
        _equipment_state[eid] = {
            "RunTimeMinutes": round(random.uniform(5000, 50000), 1),
            "DownTimeMinutes": round(random.uniform(100, 2000), 1),
        }
    state = _equipment_state[eid]
    status = _weighted_choice(EQUIPMENT_STATUS_WEIGHTS)
    if status == "Operating":
        state["RunTimeMinutes"] = round(state["RunTimeMinutes"] + interval / 60, 2)
    else:
        state["DownTimeMinutes"] = round(state["DownTimeMinutes"] + interval / 60, 2)
    return {
        "EquipmentId": eid,
        "Timestamp": datetime.now(timezone.utc).isoformat(),
        "RunTimeMinutes": state["RunTimeMinutes"],
        "DownTimeMinutes": state["DownTimeMinutes"],
        "OperatingStatus": status,
    }


def generate_production_metrics(line: dict) -> dict:
    """Generate production metrics matching KQL schema:
    LineId, Timestamp, Efficiency, UnitCount, CycleTime
    """
    capacity = int(line.get("Capacity", 1000))
    unit_count = random.randint(int(capacity * 0.005), int(capacity * 0.02))
    return {
        "LineId": line["LineId"],
        "Timestamp": datetime.now(timezone.utc).isoformat(),
        "Efficiency": round(random.uniform(65, 95), 1),  # percentage
        "UnitCount": unit_count,
        "CycleTime": round(random.uniform(0.5, 2.5), 3),  # seconds
    }


_alert_counter = 0


def maybe_generate_alert(entity_id: str, entity_type: str) -> dict | None:
    """Generate alert matching KQL schema:
    AlertId, Timestamp, EntityType, EntityId, AlertType, Severity, Message, IsAcknowledged
    """
    global _alert_counter
    if random.random() > ALERT_PROBABILITY:
        return None
    _alert_counter += 1
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    alert_types = ["Threshold", "Anomaly", "Maintenance", "Performance"]
    return {
        "AlertId": f"ALT-{date_str}-{_alert_counter:04d}",
        "Timestamp": datetime.now(timezone.utc).isoformat(),
        "EntityType": entity_type,
        "EntityId": entity_id,
        "AlertType": random.choice(alert_types),
        "Severity": _weighted_choice(SEVERITY_WEIGHTS),
        "Message": f"Threshold exceeded on {entity_type} {entity_id}",
        "IsAcknowledged": False,
    }

# ---------------------------------------------------------------------------
# Anomaly injection
# ---------------------------------------------------------------------------

def inject_anomaly(
    query_uri: str, database: str, token: str, anomaly_type: str,
    targets: dict, anomaly_counter: int
) -> str:
    """Inject a single anomaly into the appropriate KQL table + Alerts.
    Uses correct column names matching KQL table schemas.
    """
    now = datetime.now(timezone.utc)
    ts = now.isoformat()
    date_str = now.strftime("%Y%m%d")
    alert_id = f"ALT-{date_str}-A{anomaly_counter:04d}"

    if anomaly_type == "temperature":
        t = targets.get("temperature", {})
        sensor_id = t.get("sensorId", "SG-SN-015")
        value = t.get("value", 1250)
        row = {"SensorId": sensor_id, "Timestamp": ts, "Value": value,
               "Unit": "Celsius", "Quality": "Good"}
        ingest_rows(query_uri, database, token, "SensorTelemetry", [row])
        alert_row = {
            "AlertId": alert_id, "Timestamp": ts, "EntityType": "Sensor",
            "EntityId": sensor_id, "AlertType": "Threshold",
            "Severity": "Critical",
            "Message": f"Simulated temperature anomaly: {sensor_id} = {value} C (threshold: 1100 C)",
            "IsAcknowledged": False,
        }
        ingest_rows(query_uri, database, token, "Alerts", [alert_row])
        return f"temperature: {sensor_id}={value} C"

    elif anomaly_type == "fault":
        t = targets.get("fault", {})
        equip_id = t.get("equipmentId", "SG-EQ-004")
        state = _equipment_state.get(equip_id, {"RunTimeMinutes": 8520.5, "DownTimeMinutes": 450.0})
        row = {"EquipmentId": equip_id, "Timestamp": ts,
               "RunTimeMinutes": state["RunTimeMinutes"],
               "DownTimeMinutes": state["DownTimeMinutes"],
               "OperatingStatus": "Fault"}
        ingest_rows(query_uri, database, token, "EquipmentStatus", [row])
        alert_row = {
            "AlertId": alert_id, "Timestamp": ts, "EntityType": "Equipment",
            "EntityId": equip_id, "AlertType": "Anomaly",
            "Severity": "Critical",
            "Message": f"Simulated fault: {equip_id} status = Fault",
            "IsAcknowledged": False,
        }
        ingest_rows(query_uri, database, token, "Alerts", [alert_row])
        return f"fault: {equip_id}=Fault"

    elif anomaly_type == "oee":
        t = targets.get("oee", {})
        line_id = t.get("lineId", "SG-LN-001")
        efficiency_val = t.get("value", 48)  # percentage
        row = {"LineId": line_id, "Timestamp": ts,
               "Efficiency": efficiency_val, "UnitCount": 120, "CycleTime": 2.8}
        ingest_rows(query_uri, database, token, "ProductionMetrics", [row])
        alert_row = {
            "AlertId": alert_id, "Timestamp": ts, "EntityType": "Line",
            "EntityId": line_id, "AlertType": "Performance",
            "Severity": "Critical",
            "Message": f"Simulated low efficiency: {line_id} = {efficiency_val}% (threshold: 75%)",
            "IsAcknowledged": False,
        }
        ingest_rows(query_uri, database, token, "Alerts", [alert_row])
        return f"oee: {line_id}={efficiency_val}%"

    elif anomaly_type == "maintenance":
        t = targets.get("maintenance", {})
        equip_id = t.get("equipmentId", "SG-EQ-008")
        state = _equipment_state.get(equip_id, {"RunTimeMinutes": 16900.0, "DownTimeMinutes": 980.0})
        row = {"EquipmentId": equip_id, "Timestamp": ts,
               "RunTimeMinutes": state["RunTimeMinutes"],
               "DownTimeMinutes": state["DownTimeMinutes"],
               "OperatingStatus": "Maintenance"}
        ingest_rows(query_uri, database, token, "EquipmentStatus", [row])
        alert_row = {
            "AlertId": alert_id, "Timestamp": ts, "EntityType": "Equipment",
            "EntityId": equip_id, "AlertType": "Maintenance",
            "Severity": "Warning",
            "Message": f"Simulated maintenance: {equip_id} status = Maintenance",
            "IsAcknowledged": False,
        }
        ingest_rows(query_uri, database, token, "Alerts", [alert_row])
        return f"maintenance: {equip_id}=Maintenance"

    return f"unknown: {anomaly_type}"

# ---------------------------------------------------------------------------
# Ingestion helpers (uses .ingest inline — proven to work with Fabric KQL)
# ---------------------------------------------------------------------------

def _kql_escape(v) -> str:
    """Format a value for KQL inline CSV ingest (no quotes on strings)."""
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def ingest_rows(query_uri: str, database: str, token: str, table: str, rows: list[dict]):
    """Ingest rows via .ingest inline management command."""
    if not rows:
        return
    # Build CSV lines (no header, values only)
    csv_lines = []
    for row in rows:
        csv_lines.append(",".join(_kql_escape(v) for v in row.values()))
    csv_block = "\n".join(csv_lines)
    kql = f".ingest inline into table {table} <|\n{csv_block}"
    body = json.dumps({"db": database, "csl": kql}).encode("utf-8")
    req = urllib.request.Request(
        f"{query_uri}/v1/rest/mgmt", data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            pass
    except Exception as e:
        print(f"  [WARN] Ingest to {table} failed: {e}")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="SG Manufacturing Telemetry Simulator")
    parser.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config.json"),
                        help="Path to config.json")
    parser.add_argument("--data-dir", default=str(Path(__file__).resolve().parent.parent / "data"),
                        help="Path to CSV data directory")
    parser.add_argument("--interval", type=int, default=None,
                        help="Override telemetry interval (seconds)")
    parser.add_argument("--anomaly-interval", type=int, default=None,
                        help="Override anomaly interval (minutes)")
    parser.add_argument("--sensors", type=str, default=None,
                        help="Comma-separated sensor IDs to simulate")
    parser.add_argument("--no-anomalies", action="store_true",
                        help="Disable anomaly injection")
    args = parser.parse_args()

    cfg = load_config(args.config)
    cluster = cfg["cluster"]
    database = cfg["database"]
    interval = args.interval or cfg["telemetry_interval_seconds"]
    anomaly_interval_min = args.anomaly_interval or cfg["anomaly_interval_minutes"]
    anomaly_interval_sec = anomaly_interval_min * 60
    enabled_types = [t for t in cfg["enabled_anomaly_types"] if t in ANOMALY_TYPES]
    anomaly_targets = cfg["anomaly_targets"]
    do_anomalies = not args.no_anomalies and len(enabled_types) > 0

    # Sensor ID filter
    sensor_id_filter = None
    if args.sensors:
        sensor_id_filter = set(args.sensors.split(","))
    elif cfg["sensor_ids"]:
        sensor_id_filter = set(cfg["sensor_ids"])

    # Load metadata
    sensors, equipment, lines = load_metadata(args.data_dir)
    if sensor_id_filter:
        valid_ids = {s["SensorId"] for s in sensors}
        unknown = sensor_id_filter - valid_ids
        if unknown:
            print(f"  [WARN] Unknown sensor IDs (skipped): {', '.join(sorted(unknown))}")
        sensors = [s for s in sensors if s["SensorId"] in sensor_id_filter]

    # Validate anomaly targets
    all_sensor_ids = {s["SensorId"] for s in load_csv(os.path.join(args.data_dir, "sensors.csv"))}
    all_equip_ids = {e["EquipmentId"] for e in load_csv(os.path.join(args.data_dir, "equipment.csv"))}
    if do_anomalies:
        for atype in enabled_types[:]:
            t = anomaly_targets.get(atype, {})
            if atype == "temperature" and t.get("sensorId") not in all_sensor_ids:
                print(f"  [WARN] Target {t.get('sensorId')} not in sensors.csv, skipping {atype}")
                enabled_types.remove(atype)
            elif atype in ("fault", "maintenance") and t.get("equipmentId") not in all_equip_ids:
                print(f"  [WARN] Target {t.get('equipmentId')} not in equipment.csv, skipping {atype}")
                enabled_types.remove(atype)
        do_anomalies = len(enabled_types) > 0

    # Banner
    print("=" * 60)
    print("  SG Manufacturing Telemetry Simulator")
    print("=" * 60)
    print(f"  Cluster:          {cluster}")
    print(f"  Database:         {database}")
    print(f"  Interval:         {interval}s")
    print(f"  Anomaly interval: {anomaly_interval_min} min {'(disabled)' if not do_anomalies else ''}")
    print(f"  Anomaly types:    {', '.join(enabled_types) if do_anomalies else 'none'}")
    print(f"  Sensors:          {len(sensors)}")
    print(f"  Equipment:        {len(equipment)}")
    print(f"  Lines:            {len(lines)}")
    print()
    print("Streaming telemetry... Press Ctrl+C to stop.\n")

    # Get token for KQL ingestion
    credential = DefaultAzureCredential()
    token = credential.get_token("https://api.kusto.windows.net/.default").token

    tick = 0
    anomaly_index = 0
    anomaly_counter = 0
    next_anomaly_time = time.time() + anomaly_interval_sec

    while RUNNING:
        tick += 1
        ts = datetime.now(timezone.utc).strftime("%H:%M:%S")

        # Normal telemetry
        sensor_rows = [generate_sensor_reading(s) for s in sensors if s.get("Status") == "Active"]
        ingest_rows(cluster, database, token, "SensorTelemetry", sensor_rows)

        equip_rows = [generate_equipment_status(e, interval) for e in equipment]
        ingest_rows(cluster, database, token, "EquipmentStatus", equip_rows)

        line_rows = [generate_production_metrics(ln) for ln in lines if ln.get("Status") == "Active"]
        ingest_rows(cluster, database, token, "ProductionMetrics", line_rows)

        # Random alerts
        alerts = []
        for s in sensors:
            a = maybe_generate_alert(s["SensorId"], "Sensor")
            if a:
                alerts.append(a)
        for e in equipment:
            a = maybe_generate_alert(e["EquipmentId"], "Equipment")
            if a:
                alerts.append(a)
        if alerts:
            ingest_rows(cluster, database, token, "Alerts", alerts)

        # Anomaly injection (one at a time, round-robin)
        anomaly_desc = ""
        if do_anomalies and time.time() >= next_anomaly_time:
            atype = enabled_types[anomaly_index % len(enabled_types)]
            anomaly_counter += 1
            anomaly_desc = inject_anomaly(cluster, database, token, atype, anomaly_targets, anomaly_counter)
            anomaly_index += 1
            next_anomaly_time = time.time() + anomaly_interval_sec

        anomaly_str = f" | ANOMALY: {anomaly_desc}" if anomaly_desc else ""
        print(
            f"[{ts}] Tick {tick}: "
            f"{len(sensor_rows)} sensors, {len(equip_rows)} equipment, "
            f"{len(line_rows)} lines, {len(alerts)} alerts"
            f"{anomaly_str}"
        )

        time.sleep(interval)

    print("\nSimulator stopped.")


if __name__ == "__main__":
    main()

# Data Model: Real-Time Operations Dashboard + Live Telemetry Simulator

**Feature**: 003-rti-dashboard-simulator | **Date**: 2026-04-10

## Entities

### KQL Tables (Existing — Read/Append Only)

These tables are created by 001-ontology-e2e. This feature appends data to them but does NOT modify their schemas.

#### SensorTelemetry
Real-time sensor readings from IoT sensors on equipment.

| Column | Type | Description |
|--------|------|-------------|
| SensorId | string | Sensor identifier (SG-SN-001 through SG-SN-020) |
| Timestamp | datetime | UTC timestamp of reading |
| Value | real | Sensor reading value |
| Unit | string | Measurement unit (Celsius, mm, m/min, kW, mbar, nm, Bar, RPM, Nm) |
| Quality | string | Reading quality (Good, Uncertain, Bad) |

**Simulator writes**: Normal telemetry (Gaussian distribution) + temperature anomaly (SG-SN-015 = 1250°C).

#### EquipmentStatus
Periodic equipment operational state snapshots.

| Column | Type | Description |
|--------|------|-------------|
| EquipmentId | string | Equipment identifier (SG-EQ-001 through SG-EQ-018) |
| Timestamp | datetime | UTC timestamp of status snapshot |
| Status | string | Operating, Idle, Maintenance, Fault |
| RunHours | real | Cumulative run hours |
| CycleCount | long | Cumulative cycle count |

**Simulator writes**: Normal status snapshots + fault anomaly (SG-EQ-004 → "Fault") + maintenance anomaly (SG-EQ-008 → "Maintenance").

#### ProductionMetrics
Production line output and efficiency metrics.

| Column | Type | Description |
|--------|------|-------------|
| LineId | string | Production line identifier (SG-LN-001 through SG-LN-012) |
| Timestamp | datetime | UTC timestamp |
| OutputUnits | long | Units produced in interval |
| DefectRate | real | Defect rate (0.0 - 1.0) |
| OEE | real | Overall Equipment Effectiveness (0.0 - 1.0) |

**Simulator writes**: Normal production metrics (OEE 0.65-0.92) + OEE anomaly (SG-LN-001 OEE = 0.48).

#### Alerts
Operational alerts from threshold violations or anomaly detection.

| Column | Type | Description |
|--------|------|-------------|
| AlertId | string | Unique alert ID (ALT-{date}-{counter}) |
| EntityId | string | Affected entity (sensor/equipment/line ID) |
| EntityType | string | Entity type: Sensor, Equipment, Line |
| Timestamp | datetime | UTC timestamp of alert |
| Severity | string | Critical, Warning, Info |
| Message | string | Alert description |
| IsResolved | bool | Resolution state |

**Simulator writes**: One Alert row per anomaly injection (Severity: Critical).

---

### Static Metadata (Existing — Read Only)

#### Sensor Definitions (`sensors.csv`)
20 sensors with calibration ranges. Used by simulator to generate realistic values.

| Column | Used By Simulator |
|--------|-------------------|
| SensorId | ✅ Entity identifier |
| Name | ✅ Logging |
| EquipmentId | ⬜ Not directly (anomaly targets are hardcoded) |
| SensorType | ⬜ Not directly |
| Unit | ✅ Ingested with telemetry |
| MinValue | ✅ Gaussian distribution bounds |
| MaxValue | ✅ Gaussian distribution bounds |
| Status | ✅ Only "Active" sensors emit telemetry |

#### Equipment Definitions (`equipment.csv`)
18 equipment items. Used by simulator for equipment status generation.

| Column | Used By Simulator |
|--------|-------------------|
| EquipmentId | ✅ Entity identifier |
| Name | ✅ Logging |
| LineId | ⬜ Not directly |
| EquipmentType | ⬜ Not directly |
| Status | ✅ Initial status reference |

---

### Configuration Entities (New Sections in `config.json`)

#### SimulatorConfig (`config.json` → `simulator`)

```json
{
    "simulator": {
        "telemetry_interval_seconds": 30,
        "anomaly_interval_minutes": 10,
        "sensor_ids": null,
        "enabled_anomaly_types": ["temperature", "fault", "oee", "maintenance"],
        "anomaly_targets": {
            "temperature": { "sensorId": "SG-SN-015", "value": 1250 },
            "fault": { "equipmentId": "SG-EQ-004" },
            "oee": { "lineId": "SG-LN-001", "value": 0.48 },
            "maintenance": { "equipmentId": "SG-EQ-008" }
        }
    }
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| telemetry_interval_seconds | int | 30 | Seconds between normal telemetry batches |
| anomaly_interval_minutes | int | 10 | Minutes between anomaly injections |
| sensor_ids | list[str] \| null | null | Subset of sensor IDs to simulate (null = all 20) |
| enabled_anomaly_types | list[str] | all 4 | Which anomaly types to cycle through |
| anomaly_targets | dict | see above | Target entities and values for each anomaly type |

#### DashboardConfig (`config.json` → `dashboard`)

```json
{
    "dashboard": {
        "id": null,
        "displayName": "SG-RTI-Dashboard"
    }
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| id | string \| null | null | Fabric item ID (populated after first deploy) |
| displayName | string | "SG-RTI-Dashboard" | Dashboard display name in workspace |

---

### Fabric Items (New)

#### KQL Dashboard (`SG-RTI-Dashboard`)

| Property | Value |
|----------|-------|
| Type | KQLDashboard |
| DisplayName | SG-RTI-Dashboard |
| Workspace | SG-Manufacturing-Ontology (from config) |
| Data Source | SG_ManufacturingEventhouse (from config) |
| Tiles | 4 (Live Telemetry, Equipment Health, Alert Timeline, OEE Benchmarking) |
| Auto-refresh | 1 minute |

---

## State Transitions

### Anomaly Cycle State Machine

```
START
  │
  ▼
[temperature] ──(10min)──► [fault] ──(10min)──► [oee] ──(10min)──► [maintenance]
                                                                          │
                                                                    (10min)
                                                                          │
                                                                          ▼
                                                                   [temperature] (repeat)
```

- Counter: `anomaly_index = 0` → increments after each injection → `mod 4`
- Types: `["temperature", "fault", "oee", "maintenance"]`
- Timer: fires when `(time.time() - start_time) >= next_anomaly_time`

### Equipment Status Transitions (Normal)

```
Operating ←→ Idle (weighted random per interval)
Operating ←→ Maintenance (weighted random per interval, anomaly override)
Any → Fault (anomaly injection only for target equipment)
```

---

## Validation Rules

| Rule | Enforcement |
|------|-------------|
| Sensor values within 95%-105% of MinValue-MaxValue range | Gaussian clamp in `generate_sensor_reading` |
| AlertId uniqueness | Date + counter pattern: `ALT-{YYYYMMDD}-{NNNN}` |
| Only active sensors emit telemetry | Filter on `Status == "Active"` from CSV |
| Temperature anomaly exceeds threshold | Hardcoded value (1250) > config threshold (1100) |
| OEE anomaly below threshold | Hardcoded value (0.48) < config threshold (0.75) |
| Timestamps are UTC | `datetime.now(timezone.utc)` everywhere |

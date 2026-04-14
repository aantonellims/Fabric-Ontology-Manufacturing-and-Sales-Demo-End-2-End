# Contract: Simulator Configuration Extensions

**Feature**: 003-rti-dashboard-simulator | **Date**: 2026-04-10

## Overview

This contract defines the new `simulator` and `dashboard` sections added to `ontologies/SaintGobain/config.json`. These sections are read by the simulator and dashboard deploy scripts respectively.

## Config Schema

### Full config.json (new sections only)

```json
{
    "...existing sections (workspace, capacity, lakehouse, eventhouse, kqlDatabase, ontology, semanticModel, apiBase, operationsAgent, foundryAgent)...",

    "simulator": {
        "telemetry_interval_seconds": 30,
        "anomaly_interval_minutes": 10,
        "sensor_ids": null,
        "enabled_anomaly_types": ["temperature", "fault", "oee", "maintenance"],
        "anomaly_targets": {
            "temperature": {
                "sensorId": "SG-SN-015",
                "value": 1250
            },
            "fault": {
                "equipmentId": "SG-EQ-004"
            },
            "oee": {
                "lineId": "SG-LN-001",
                "value": 0.48
            },
            "maintenance": {
                "equipmentId": "SG-EQ-008"
            }
        }
    },
    "dashboard": {
        "id": null,
        "displayName": "SG-RTI-Dashboard"
    }
}
```

### Field Specifications

#### `simulator` Section

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `telemetry_interval_seconds` | integer | No | 30 | Seconds between normal telemetry batches. Min: 5, Max: 300. |
| `anomaly_interval_minutes` | integer | No | 10 | Minutes between anomaly injections. Min: 1, Max: 60. |
| `sensor_ids` | array[string] \| null | No | null | If null, all 20 sensors emit telemetry. If array, only listed sensor IDs emit. Values must match SensorId in `sensors.csv`. |
| `enabled_anomaly_types` | array[string] | No | all 4 | Subset of `["temperature", "fault", "oee", "maintenance"]`. The cycle only includes enabled types. |
| `anomaly_targets` | object | No | see below | Target entities and values for each anomaly type. |
| `anomaly_targets.temperature.sensorId` | string | No | "SG-SN-015" | Sensor ID for temperature exceedance anomaly. Must exist in `sensors.csv`. |
| `anomaly_targets.temperature.value` | number | No | 1250 | Injected temperature value. Must exceed `operationsAgent.thresholds.temperature_max` (1100). |
| `anomaly_targets.fault.equipmentId` | string | No | "SG-EQ-004" | Equipment ID to set to "Fault" status. Must exist in `equipment.csv`. |
| `anomaly_targets.oee.lineId` | string | No | "SG-LN-001" | Line ID for low OEE anomaly. Must exist in lines data. |
| `anomaly_targets.oee.value` | number | No | 0.48 | Injected OEE value as decimal (0.0-1.0). Must be below `operationsAgent.thresholds.oee_min` (0.75). |
| `anomaly_targets.maintenance.equipmentId` | string | No | "SG-EQ-008" | Equipment ID to set to "Maintenance" status. Must exist in `equipment.csv`. |

#### `dashboard` Section

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `id` | string \| null | No | null | Fabric item ID. Auto-populated by `deploy_rti_dashboard.py` after first deployment. |
| `displayName` | string | No | "SG-RTI-Dashboard" | Display name of the dashboard item in the Fabric workspace. |

## Validation Rules

1. If `simulator` section is missing from config.json, the simulator uses all defaults.
2. If `dashboard` section is missing, the deploy script creates it with defaults.
3. `sensor_ids` values (if provided) are validated against `sensors.csv` at startup. Unknown IDs log a warning and are skipped.
4. `enabled_anomaly_types` values must be from the set `{temperature, fault, oee, maintenance}`. Unknown types are ignored with a warning.
5. `anomaly_targets` entity IDs are validated against CSV metadata at startup. Missing targets skip that anomaly type with a warning.

## Backward Compatibility

- The `simulator` and `dashboard` sections are **additive** — no existing config sections are modified.
- Scripts that read only existing sections (001, 002) are unaffected.
- If the entire `simulator` section is absent, the simulator falls back to hardcoded defaults matching the spec.

## CLI Overrides

The simulator supports CLI arguments that override config.json values:

| CLI Argument | Overrides |
|-------------|-----------|
| `--config <path>` | Path to config.json (default: `ontologies/SaintGobain/config.json`) |
| `--interval <seconds>` | `simulator.telemetry_interval_seconds` |
| `--anomaly-interval <minutes>` | `simulator.anomaly_interval_minutes` |
| `--sensors <id1,id2,...>` | `simulator.sensor_ids` |
| `--no-anomalies` | Disables anomaly injection entirely |

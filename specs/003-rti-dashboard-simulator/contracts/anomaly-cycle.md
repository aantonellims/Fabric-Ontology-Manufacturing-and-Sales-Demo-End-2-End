# Contract: Anomaly Injection Cycle

**Feature**: 003-rti-dashboard-simulator | **Date**: 2026-04-10

## Overview

The simulator injects exactly one anomaly per anomaly interval, cycling through 4 rule types in a deterministic round-robin order. This contract defines the anomaly types, their KQL payloads, the cycling logic, and the corresponding Alert rows.

## Anomaly Cycle Order

```
Index 0: temperature → Index 1: fault → Index 2: oee → Index 3: maintenance → (repeat)
```

The cycle is deterministic and predictable for demo purposes.

## Anomaly Type Definitions

### Type 0: Temperature Exceedance

| Property | Value |
|----------|-------|
| Target Table | SensorTelemetry |
| Target Entity | SG-SN-015 (Autoclave Temperature) |
| Injected Value | 1250 (°C) |
| Threshold | `operationsAgent.thresholds.temperature_max` = 1100 |
| Operations Agent Rule | Sensor Temperature |

**KQL Payload** (streaming ingest JSON):
```json
{
    "SensorId": "SG-SN-015",
    "Timestamp": "2026-04-10T14:40:00Z",
    "Value": 1250,
    "Unit": "Celsius",
    "Quality": "Good"
}
```

**Alert Row**:
```json
{
    "AlertId": "ALT-20260410-0001",
    "EntityId": "SG-SN-015",
    "EntityType": "Sensor",
    "Timestamp": "2026-04-10T14:40:00Z",
    "Severity": "Critical",
    "Message": "Simulated temperature anomaly: SG-SN-015 Autoclave Temperature = 1250°C (threshold: 1100°C)",
    "IsResolved": false
}
```

### Type 1: Equipment Fault

| Property | Value |
|----------|-------|
| Target Table | EquipmentStatus |
| Target Entity | SG-EQ-004 (Magnetron Sputter Coater) |
| Injected Status | "Fault" |
| Threshold | `operationsAgent.thresholds.fault_statuses` includes "Fault" |
| Operations Agent Rule | Equipment Fault |

**KQL Payload**:
```json
{
    "EquipmentId": "SG-EQ-004",
    "Timestamp": "2026-04-10T14:50:00Z",
    "Status": "Fault",
    "RunHours": 8520.5,
    "CycleCount": 45230
}
```

**Alert Row**:
```json
{
    "AlertId": "ALT-20260410-0002",
    "EntityId": "SG-EQ-004",
    "EntityType": "Equipment",
    "Timestamp": "2026-04-10T14:50:00Z",
    "Severity": "Critical",
    "Message": "Simulated fault anomaly: SG-EQ-004 Magnetron Sputter Coater status = Fault",
    "IsResolved": false
}
```

### Type 2: OEE Below Target

| Property | Value |
|----------|-------|
| Target Table | ProductionMetrics |
| Target Entity | SG-LN-001 (Float Line 1) |
| Injected OEE | 0.48 (48%) |
| Threshold | `operationsAgent.thresholds.oee_min` = 0.75 |
| Operations Agent Rule | OEE Below Target |

**KQL Payload**:
```json
{
    "LineId": "SG-LN-001",
    "Timestamp": "2026-04-10T15:00:00Z",
    "OutputUnits": 320,
    "DefectRate": 0.042,
    "OEE": 0.48
}
```

**Alert Row**:
```json
{
    "AlertId": "ALT-20260410-0003",
    "EntityId": "SG-LN-001",
    "EntityType": "Line",
    "Timestamp": "2026-04-10T15:00:00Z",
    "Severity": "Critical",
    "Message": "Simulated OEE anomaly: SG-LN-001 Float Line 1 OEE = 48% (threshold: 75%)",
    "IsResolved": false
}
```

### Type 3: Equipment Maintenance

| Property | Value |
|----------|-------|
| Target Table | EquipmentStatus |
| Target Entity | SG-EQ-008 (Autoclave Unit) |
| Injected Status | "Maintenance" |
| Threshold | `operationsAgent.thresholds.fault_statuses` includes "Maintenance" |
| Operations Agent Rule | Equipment Fault (same rule, different status) |

**KQL Payload**:
```json
{
    "EquipmentId": "SG-EQ-008",
    "Timestamp": "2026-04-10T15:10:00Z",
    "Status": "Maintenance",
    "RunHours": 12450.3,
    "CycleCount": 67890
}
```

**Alert Row**:
```json
{
    "AlertId": "ALT-20260410-0004",
    "EntityId": "SG-EQ-008",
    "EntityType": "Equipment",
    "Timestamp": "2026-04-10T15:10:00Z",
    "Severity": "Critical",
    "Message": "Simulated maintenance anomaly: SG-EQ-008 Autoclave Unit status = Maintenance",
    "IsResolved": false
}
```

## Timing Logic

```python
ANOMALY_TYPES = ["temperature", "fault", "oee", "maintenance"]
anomaly_index = 0
next_anomaly_time = start_time + anomaly_interval_seconds

# In main loop:
if current_time >= next_anomaly_time:
    inject_anomaly(ANOMALY_TYPES[anomaly_index])
    anomaly_index = (anomaly_index + 1) % len(ANOMALY_TYPES)
    next_anomaly_time = current_time + anomaly_interval_seconds
```

## Constraints

1. **One anomaly per cycle**: Power Automate cannot parallelize Foundry Agent calls. Only one anomaly is injected per interval.
2. **Alert row always written**: Even if the Operations Agent is not deployed, the Alert row ensures the dashboard's Alert Timeline panel shows the anomaly immediately.
3. **Normal telemetry continues**: Anomaly injection does not pause or replace normal telemetry generation. Both happen in the same tick if the anomaly timer fires.
4. **Configurable types**: If `enabled_anomaly_types` excludes a type, the cycle skips it. E.g., `["temperature", "oee"]` cycles between only those two.
5. **Entity validation**: If the target entity ID (e.g., SG-SN-015) is not found in CSV metadata, the anomaly is skipped for that cycle with a warning log, and the index still advances.

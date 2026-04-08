# Contract: Alert Payload Schema

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The AlertPayload is the data packet constructed by the monitor script when an anomaly is detected. It is passed as the user message content to the Foundry Agent thread.

## Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AlertPayload",
  "type": "object",
  "required": ["anomalyType", "equipmentId", "value", "threshold", "severity", "timestamp", "kqlTable", "evaluationWindow"],
  "properties": {
    "anomalyType": {
      "type": "string",
      "enum": ["temperature_exceedance", "excessive_downtime", "oee_below_target", "equipment_fault", "yield_below_target"]
    },
    "equipmentId": {
      "type": "string",
      "pattern": "^SG-EQ-\\d{3}$",
      "description": "Equipment ID. For sensor-based anomalies, resolved from sensor→equipment relationship."
    },
    "plantId": {
      "type": ["string", "null"],
      "pattern": "^SG-PLT-\\d{3}$",
      "description": "Plant ID, resolved from ontology equipment hierarchy. Null if resolution fails."
    },
    "lineId": {
      "type": ["string", "null"],
      "pattern": "^SG-LN-\\d{3}$",
      "description": "Production line ID, resolved from ontology equipment hierarchy."
    },
    "sensorId": {
      "type": ["string", "null"],
      "pattern": "^SG-SN-\\d{3}$",
      "description": "Only present for temperature_exceedance anomalies."
    },
    "value": {
      "type": "number",
      "description": "The metric value that triggered the anomaly."
    },
    "threshold": {
      "type": "number",
      "description": "The configured threshold that was breached."
    },
    "severity": {
      "type": "string",
      "enum": ["low", "medium", "high", "critical"]
    },
    "timestamp": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 UTC timestamp of the anomaly detection."
    },
    "kqlTable": {
      "type": "string",
      "enum": ["SensorTelemetry", "EquipmentStatus", "ProductionMetrics"]
    },
    "evaluationWindow": {
      "type": "string",
      "description": "KQL timespan of the evaluation window (e.g., '10m')."
    }
  }
}
```

## Severity Determination

The default severity for each anomaly type is defined in `anomaly-rules.json`. However, the monitor script MAY escalate severity based on these rules:

| Condition | Escalation |
|-----------|-----------|
| Value exceeds threshold by >20% | Escalate to next severity level |
| Multiple anomalies on same equipment within same window | Escalate to `critical` |
| Equipment status is "Fault" (not just "Maintenance") | Always `critical` |

## Entity Resolution Flow

For anomalies on `SensorTelemetry`:
1. `SensorId` → look up in `sensors.csv` mapping → `EquipmentId`
2. `EquipmentId` → ontology GQL: `Equipment→Line→Plant` → `LineId`, `PlantId`

For anomalies on `EquipmentStatus`:
1. `EquipmentId` → directly from KQL row
2. `EquipmentId` → ontology GQL → `LineId`, `PlantId`

For anomalies on `ProductionMetrics`:
1. `LineId` → directly from KQL row
2. `LineId` → ontology GQL: `Line→Plant` → `PlantId`
3. `EquipmentId` → set to first equipment on the line (or null)

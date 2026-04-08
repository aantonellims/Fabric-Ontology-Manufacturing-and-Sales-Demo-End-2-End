# Contract: Alert Payload Schema

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The AlertPayload is the data packet passed through the full chain: Operations Agent → Power Automate → Azure Function Wrapper. Power Automate adds a `Timestamp` field before forwarding.

## Flow

```
Operations Agent              Power Automate               Azure Function Wrapper
(PowerAutomateAction)    →   (Fabric Activator trigger)  → (HTTP POST)
                              + adds Timestamp
```

## Schema (Operations Agent Action Parameters)

Defined in `Configurations.json` → `actions[0].parameters`:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "OperationsAgentActionParameters",
  "type": "object",
  "required": ["EquipmentId", "AnomalyType", "Value", "Threshold", "Severity"],
  "properties": {
    "EquipmentId": {
      "type": "string",
      "description": "Equipment, sensor, or line ID that triggered the anomaly."
    },
    "AnomalyType": {
      "type": "string",
      "enum": ["temperature_exceedance", "excessive_downtime", "oee_below_target", "equipment_fault", "yield_below_target"],
      "description": "Type of anomaly detected."
    },
    "Value": {
      "type": "number",
      "description": "The metric value that triggered the anomaly."
    },
    "Threshold": {
      "type": "number",
      "description": "The configured threshold that was breached."
    },
    "Severity": {
      "type": "string",
      "enum": ["low", "medium", "high", "critical"],
      "description": "Severity level determined by the Operations Agent."
    }
  }
}
```

## Schema (HTTP POST to Azure Function Wrapper)

After Power Automate receives the trigger, it enriches the payload with `Timestamp` and forwards to the wrapper:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "WrapperAlertPayload",
  "type": "object",
  "required": ["EquipmentId", "AnomalyType", "Value", "Threshold", "Severity", "Timestamp"],
  "properties": {
    "EquipmentId": { "type": "string" },
    "AnomalyType": { "type": "string", "enum": ["temperature_exceedance", "excessive_downtime", "oee_below_target", "equipment_fault", "yield_below_target"] },
    "Value": { "type": "number" },
    "Threshold": { "type": "number" },
    "Severity": { "type": "string", "enum": ["low", "medium", "high", "critical"] },
    "Timestamp": { "type": "string", "format": "date-time", "description": "ISO 8601 UTC timestamp added by Power Automate." }
  }
}
```

**Example**:
```json
{
  "EquipmentId": "SG-EQ-003",
  "AnomalyType": "temperature_exceedance",
  "Value": 1180,
  "Threshold": 1100,
  "Severity": "critical",
  "Timestamp": "2026-04-08T14:30:00Z"
}
```

## Notes

- `EquipmentId` may contain a SensorId (e.g., `SG-SN-001`) for temperature anomalies or a LineId (e.g., `SG-LN-001`) for production metrics. The Foundry Agent resolves the full hierarchy via ontology queries.
- The Operations Agent may escalate severity based on its own analysis — the severity reflects the agent's assessment.
- `Timestamp` is added by Power Automate using `utcNow()`, not by the Operations Agent.

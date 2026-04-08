# Contract: Alert Payload Schema

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The AlertPayload is the data packet passed through the full chain: Operations Agent → Power Automate → Foundry REST API. Power Automate adds a `Timestamp` and formats the payload as the `input` field in the Foundry REST API request.

## Flow

```
Operations Agent              Power Automate               Foundry REST API
(PowerAutomateAction)    →   (Fabric Activator trigger)  → (POST /openai/v1/responses)
                              + adds Timestamp               input = formatted alert text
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

## Foundry REST API Request (Composed by Power Automate)

Power Automate formats the alert parameters into the Foundry REST API `/openai/v1/responses` request:

```json
{
  "input": "Manufacturing alert received.\nEquipment: SG-EQ-003\nAnomaly: temperature_exceedance\nValue: 1180\nThreshold: 1100\nSeverity: critical\nTimestamp: 2026-04-08T14:30:00Z\n\nAnalyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions (immediate/short-term/long-term), and incident summary.",
  "agent_reference": {
    "name": "SG-FoundryAgent"
  },
  "tool_choice": "auto"
}
```

**Power Automate expression for `input`**:
```
Manufacturing alert received.
Equipment: @{triggerOutputs()?['body/EquipmentId']}
Anomaly: @{triggerOutputs()?['body/AnomalyType']}
Value: @{triggerOutputs()?['body/Value']}
Threshold: @{triggerOutputs()?['body/Threshold']}
Severity: @{triggerOutputs()?['body/Severity']}
Timestamp: @{utcNow()}

Analyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions (immediate/short-term/long-term), and incident summary.
```

## Notes

- `EquipmentId` may contain a SensorId (e.g., `SG-SN-001`) for temperature anomalies or a LineId (e.g., `SG-LN-001`) for production metrics. The Foundry Agent uses the Fabric Data Agent to resolve the full hierarchy.
- The Operations Agent may escalate severity based on its own analysis — the severity reflects the agent's assessment.
- `Timestamp` is added by Power Automate using `utcNow()`, not by the Operations Agent.
- The `agent_reference.name` must match the Foundry Agent's name exactly (`SG-FoundryAgent`).

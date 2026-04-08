# Contract: Operations Agent Definition (`Configurations.json`)

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The Operations Agent is a Fabric RTI item of `type: OperationsAgent`. Its behavior is defined by a `Configurations.json` file, which is Base64-encoded and pushed via the Fabric Items REST API as the item's definition.

## Deployment API

### Create Item

```
POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items
Content-Type: application/json

{
  "type": "OperationsAgent",
  "displayName": "SG-OperationsAgent",
  "definition": {
    "parts": [
      {
        "path": "Configurations.json",
        "payload": "<base64-encoded-configurations-json>",
        "payloadType": "InlineBase64"
      }
    ]
  }
}
```

### Update Definition (Idempotent)

```
POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items/{itemId}/updateDefinition
Content-Type: application/json

{
  "definition": {
    "parts": [
      {
        "path": "Configurations.json",
        "payload": "<base64-encoded-configurations-json>",
        "payloadType": "InlineBase64"
      }
    ]
  }
}
```

### Find Existing Item

```
GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items?type=OperationsAgent
```

Filter by `displayName` to find existing agent for idempotent updates.

## `Configurations.json` Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "OperationsAgentConfiguration",
  "type": "object",
  "required": ["goals", "instructions", "dataSources", "actions", "shouldRun"],
  "properties": {
    "goals": {
      "type": "array",
      "items": { "type": "string" },
      "minItems": 1,
      "description": "Business objectives that guide the agent's monitoring behavior."
    },
    "instructions": {
      "type": "string",
      "minLength": 1,
      "description": "Natural-language monitoring instructions. References KQL table schemas and thresholds."
    },
    "dataSources": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["type", "databaseId"],
        "properties": {
          "type": { "type": "string", "const": "KustoDatabase" },
          "databaseId": { "type": "string" }
        }
      },
      "minItems": 1,
      "maxItems": 1
    },
    "actions": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["kind", "displayName", "parameters"],
        "properties": {
          "kind": { "type": "string", "const": "PowerAutomateAction" },
          "displayName": { "type": "string" },
          "parameters": {
            "type": "object",
            "properties": {
              "EquipmentId": { "type": "object", "properties": { "type": { "const": "string" } } },
              "AnomalyType": { "type": "object", "properties": { "type": { "const": "string" } } },
              "Value": { "type": "object", "properties": { "type": { "const": "number" } } },
              "Threshold": { "type": "object", "properties": { "type": { "const": "number" } } },
              "Severity": { "type": "object", "properties": { "type": { "const": "string" } } }
            }
          }
        }
      },
      "minItems": 1
    },
    "shouldRun": {
      "type": "boolean",
      "description": "Whether the agent is active."
    },
    "recipient": {
      "type": "object",
      "properties": {
        "type": { "type": "string", "const": "User" },
        "id": { "type": "string" }
      },
      "description": "Teams notification recipient."
    }
  }
}
```

## Example `Configurations.json`

```json
{
  "goals": [
    "Minimize unplanned equipment downtime across all 5 Saint-Gobain manufacturing plants",
    "Prevent cascading failures by detecting early warning signals in sensor telemetry",
    "Maintain production quality standards — OEE above 75%, yield above 85%",
    "Alert operations teams immediately when equipment enters Fault or Maintenance status",
    "Monitor furnace and process temperatures to prevent thermal damage"
  ],
  "instructions": "You are monitoring a Saint-Gobain glass and building materials manufacturing operation with 5 plants, 12 production lines, 18 pieces of equipment, and 20 sensors.\n\nMonitor the following KQL tables in the connected database:\n\n1. **SensorTelemetry** — columns: SensorId, Timestamp, Value, Unit, Quality. Alert when Value > 1100 for temperature sensors (SG-SN-001, SG-SN-002, SG-SN-005, SG-SN-011, SG-SN-016, SG-SN-019). Severity: high if > 1100, critical if > 1200.\n\n2. **EquipmentStatus** — columns: EquipmentId, Timestamp, Status, RunHours, CycleCount. Alert when Status is 'Fault' or 'Maintenance'. Alert when non-Operating duration exceeds 150 minutes.\n\n3. **ProductionMetrics** — columns: LineId, Timestamp, OutputUnits, DefectRate, OEE. Alert when OEE < 0.75. Alert when (1 - DefectRate) < 0.85 (yield below target).\n\nWhen you detect an anomaly, trigger the Power Automate action with the EquipmentId (or SensorId/LineId mapped to its parent equipment), AnomalyType, the triggering Value, the Threshold, and the Severity level.\n\nAlso send a Teams notification to the configured recipient with a concise summary of the anomaly.",
  "dataSources": [
    { "type": "KustoDatabase", "databaseId": "{kqlDatabaseId}" }
  ],
  "actions": [
    {
      "kind": "PowerAutomateAction",
      "displayName": "Alert Foundry Agent",
      "parameters": {
        "EquipmentId": { "type": "string" },
        "AnomalyType": { "type": "string" },
        "Value": { "type": "number" },
        "Threshold": { "type": "number" },
        "Severity": { "type": "string" }
      }
    }
  ],
  "shouldRun": true,
  "recipient": { "type": "User", "id": "{recipientUserId}" }
}
```

## Deployment Script

`deploy/deploy_operations_agent.py`:
1. Reads `config.json` for workspace ID, KQL database ID, thresholds, and recipient
2. Generates `Configurations.json` with threshold values substituted into the instructions
3. Base64-encodes the JSON
4. Queries workspace for existing `OperationsAgent` items with matching `displayName`
5. If found → `updateDefinition`; if not → create new item
6. Saves item ID to `config.json` → `operationsAgent.id`

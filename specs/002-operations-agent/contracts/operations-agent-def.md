# Contract: Operations Agent Definition (`Configurations.json`)

**Feature**: `002-operations-agent` | **Date**: 2026-04-08  
**Source**: Official Fabric REST API item-definitions for OperationsAgent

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
    "format": "OperationsAgentV1",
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
    "format": "OperationsAgentV1",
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

## `Configurations.json` Schema (Official)

Root shape: `OperationsAgentDefinition`

| Name | Type | Required | Description |
|------|------|----------|-------------|
| configuration | OperationsAgentConfiguration | true | User-authored configuration: goals, instructions, data sources, and actions |
| playbook | Object | true | Playbook definition (reserved). Provide empty `{}` |
| shouldRun | Boolean | true | Whether the agent should currently run |

### OperationsAgentConfiguration

| Name | Type | Required | Description |
|------|------|----------|-------------|
| goals | String | true | Business goals (single string) |
| instructions | String | true | Monitoring instructions/procedures |
| dataSources | Object (dictionary) | true | Map of alias → DataSource objects |
| actions | Object (dictionary) | true | Map of alias → Action objects |
| recipient | String | false | Recipient email address |

### DataSource

| Name | Type | Required | Description |
|------|------|----------|-------------|
| id | String (GUID) | true | Data source ID (e.g., KQL database ID) |
| type | String (enum) | true | `"KustoDatabase"` |
| workspaceId | String (GUID) | true | Workspace ID containing the data source |

### Action

| Name | Type | Required | Description |
|------|------|----------|-------------|
| id | String (GUID) | true | Unique identifier for the action |
| displayName | String | true | Display name |
| description | String | true | Action description |
| kind | String (enum) | true | `"PowerAutomateAction"` |
| parameters | Parameter[] | false | Parameter metadata list |

### Parameter

| Name | Type | Required | Description |
|------|------|----------|-------------|
| name | String | true | Parameter name |
| description | String | false | Human-friendly description |

## Example `Configurations.json`

```json
{
  "configuration": {
    "goals": "Minimize unplanned equipment downtime across all 5 Saint-Gobain manufacturing plants. Prevent cascading failures by detecting early warning signals in sensor telemetry. Maintain production quality standards — OEE above 75%, yield above 85%. Alert operations teams immediately when equipment enters Fault or Maintenance status. Monitor furnace and process temperatures to prevent thermal damage.",
    "instructions": "You are monitoring a Saint-Gobain glass and building materials manufacturing operation...",
    "dataSources": {
      "kqlTelemetry": {
        "id": "{kqlDatabaseId}",
        "type": "KustoDatabase",
        "workspaceId": "{workspaceId}"
      }
    },
    "actions": {
      "alertFoundryAgent": {
        "id": "{actionGuid}",
        "kind": "PowerAutomateAction",
        "displayName": "Alert Foundry Agent",
        "description": "Triggers a Power Automate flow that calls the Foundry Agent for intelligent analysis of manufacturing anomalies.",
        "parameters": [
          { "name": "EquipmentId", "description": "Equipment identifier (e.g. SG-EQ-003)" },
          { "name": "AnomalyType", "description": "Type of anomaly detected" },
          { "name": "Value", "description": "The triggering metric value" },
          { "name": "Threshold", "description": "The configured threshold that was breached" },
          { "name": "Severity", "description": "Alert severity level (low, medium, high, critical)" }
        ]
      }
    },
    "recipient": "user@contoso.com"
  },
  "playbook": {},
  "shouldRun": true
}
```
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

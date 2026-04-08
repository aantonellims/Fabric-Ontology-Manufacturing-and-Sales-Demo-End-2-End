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
            "required": ["EquipmentId", "AnomalyType", "Value", "Threshold", "Severity"],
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
    "shouldRun": { "type": "boolean" },
    "recipient": {
      "type": "object",
      "properties": {
        "type": { "type": "string", "const": "User" },
        "id": { "type": "string" }
      }
    }
  }
}
```

## Validation Rules (enforced by deploy script)

1. `goals` must have at least 1 entry
2. `instructions` must be non-empty
3. `dataSources` must have exactly 1 entry with `type: "KustoDatabase"` and a valid `databaseId`
4. `actions` must have at least 1 entry with `kind: "PowerAutomateAction"`
5. `databaseId` must match config.json `kqlDatabase.id`

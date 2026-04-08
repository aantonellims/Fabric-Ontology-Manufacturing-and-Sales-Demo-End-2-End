# Contract: config.json Extensions

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The existing `config.json` at `ontologies/SaintGobain/config.json` is extended with two new top-level sections: `operationsAgent` and `foundryAgent`. Existing sections (`workspace`, `capacity`, `lakehouse`, `eventhouse`, `kqlDatabase`, `ontology`, `semanticModel`, `apiBase`) are not modified.

**Note**: The previous plan included an `agentWrapper` section for Azure Function configuration. This has been **removed** — the Foundry Agent is invoked directly via REST API from Power Automate, eliminating the need for a wrapper.

## New Sections

### `operationsAgent` Section

```json
{
  "operationsAgent": {
    "id": null,
    "displayName": "SG-OperationsAgent",
    "powerAutomateConnectionString": null,
    "shouldRun": true,
    "recipientUserId": null,
    "thresholds": {
      "temperature_max": 1100,
      "downtime_max_minutes": 150,
      "oee_min": 0.75,
      "yield_min": 0.85,
      "fault_statuses": ["Fault", "Maintenance"]
    }
  }
}
```

| Field | Type | Default | Set By | Description |
|-------|------|---------|--------|-------------|
| `id` | string \| null | `null` | Deploy script | Fabric Operations Agent item ID |
| `displayName` | string | `"SG-OperationsAgent"` | User | Agent display name in workspace |
| `powerAutomateConnectionString` | string \| null | `null` | User (manual) | Power Automate flow connection reference |
| `shouldRun` | boolean | `true` | User | Whether agent is active |
| `recipientUserId` | string \| null | `null` | User | Microsoft Entra user object ID for Teams notifications |
| `thresholds` | object | (see below) | User | Anomaly detection thresholds |
| `thresholds.temperature_max` | number | `1100` | User | Max temperature in °C before alert |
| `thresholds.downtime_max_minutes` | number | `150` | User | Max non-Operating duration (minutes) |
| `thresholds.oee_min` | number | `0.75` | User | Minimum OEE (0.0–1.0) |
| `thresholds.yield_min` | number | `0.85` | User | Minimum yield (0.0–1.0). Yield = 1 − DefectRate |
| `thresholds.fault_statuses` | string[] | `["Fault", "Maintenance"]` | User | Equipment statuses that trigger alerts |

### `foundryAgent` Section

```json
{
  "foundryAgent": {
    "projectEndpoint": "https://eastus2.api.azureml.ms/agents/v1.0/subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.MachineLearningServices/workspaces/{project}",
    "agentId": null,
    "agentName": "SG-FoundryAgent",
    "model": "gpt-4o",
    "fabricConnectionId": null,
    "vectorStoreId": null
  }
}
```

| Field | Type | Default | Set By | Description |
|-------|------|---------|--------|-------------|
| `projectEndpoint` | string | — | User | Azure AI Foundry project endpoint URL. **Must be configured before deployment.** |
| `agentId` | string \| null | `null` | Deploy script | Agent ID (populated by `deploy_foundry_agent.py`) |
| `agentName` | string | `"SG-FoundryAgent"` | User | Agent display name |
| `model` | string | `"gpt-4o"` | User | Model deployment to use |
| `fabricConnectionId` | string \| null | `null` | User (manual) | Foundry project connection ID for Fabric Data Agent. Created in Foundry portal → Connected Resources → Microsoft Fabric. |
| `vectorStoreId` | string \| null | `null` | Deploy script | Vector store ID for KB articles (populated by `deploy_foundry_agent.py`) |

## Validation Rules

The deployment scripts validate config before proceeding:

1. `operationsAgent.thresholds.temperature_max` must be > 0
2. `operationsAgent.thresholds.oee_min` must be between 0.0 and 1.0
3. `operationsAgent.thresholds.yield_min` must be between 0.0 and 1.0
4. `operationsAgent.thresholds.downtime_max_minutes` must be > 0
5. `foundryAgent.projectEndpoint` must be a valid URL (when deploying Foundry Agent)
6. `foundryAgent.model` must be a non-empty string
7. `foundryAgent.fabricConnectionId` must be a non-empty string (when deploying Foundry Agent)
8. `kqlDatabase.id` must exist (required for Operations Agent data source)

## Example: Full config.json After Deployment

```json
{
  "workspace": {
    "id": "e66952f9-431f-45db-bfd4-56e31413ffd9",
    "name": "SG-Manufacturing-Ontology"
  },
  "capacity": {
    "name": "msfabric001"
  },
  "lakehouse": {
    "id": "bf867648-3337-4ef4-8410-edb6da85648f",
    "name": "SG_ManufacturingLakehouse"
  },
  "eventhouse": {
    "id": "bdc1b545-a092-4c8f-a9bd-00a44df45e2e",
    "name": "SG_ManufacturingEventhouse"
  },
  "kqlDatabase": {
    "id": "8dbb2598-02d8-4fe6-84f0-7f16a05368ec",
    "name": "SG_ManufacturingEventhouse",
    "queryServiceUri": "https://trd-avnf7am1q6yqb4mnwk.z2.kusto.fabric.microsoft.com"
  },
  "ontology": {
    "id": "72c7c916-df43-40e5-ba7b-833ffd063a71",
    "name": "SG_ManufacturingOntology"
  },
  "semanticModel": {
    "id": "9af46896-b4ae-4114-8b3e-9ff837fdc18a",
    "name": "SG-Manufacturing"
  },
  "apiBase": "https://api.fabric.microsoft.com/v1",
  "operationsAgent": {
    "id": "a1b2c3d4-...",
    "displayName": "SG-OperationsAgent",
    "powerAutomateConnectionString": "...(copied from portal)...",
    "shouldRun": true,
    "recipientUserId": "user-object-id-here",
    "thresholds": {
      "temperature_max": 1100,
      "downtime_max_minutes": 150,
      "oee_min": 0.75,
      "yield_min": 0.85,
      "fault_statuses": ["Fault", "Maintenance"]
    }
  },
  "foundryAgent": {
    "projectEndpoint": "https://eastus2.api.azureml.ms/agents/v1.0/subscriptions/.../workspaces/...",
    "agentId": "agent-id-from-deploy",
    "agentName": "SG-FoundryAgent",
    "model": "gpt-4o",
    "fabricConnectionId": "connection-id-from-portal",
    "vectorStoreId": "vs-id-from-deploy"
  }
}
```

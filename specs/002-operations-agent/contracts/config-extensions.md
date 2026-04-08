# Contract: config.json Extensions

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The existing `config.json` at `ontologies/SaintGobain/config.json` is extended with three new top-level sections: `operationsAgent`, `foundryAgent`, and `agentWrapper`. Existing sections (`workspace`, `capacity`, `lakehouse`, `eventhouse`, `kqlDatabase`, `ontology`, `semanticModel`, `apiBase`) are not modified.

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
    "model": "gpt-4o"
  }
}
```

| Field | Type | Default | Set By | Description |
|-------|------|---------|--------|-------------|
| `projectEndpoint` | string | — | User | Azure AI Foundry project endpoint URL. **Must be configured before deployment.** |
| `agentId` | string \| null | `null` | Deploy script | Agent ID (populated by `deploy_foundry_agent.py`) |
| `agentName` | string | `"SG-FoundryAgent"` | User | Agent display name |
| `model` | string | `"gpt-4o"` | User | Model deployment to use |

### `agentWrapper` Section (NEW)

```json
{
  "agentWrapper": {
    "functionUrl": null,
    "functionAppName": "sg-agent-wrapper",
    "resourceGroup": "<resource-group-name>"
  }
}
```

| Field | Type | Default | Set By | Description |
|-------|------|---------|--------|-------------|
| `functionUrl` | string \| null | `null` | Deploy script | Azure Function HTTP endpoint URL (populated by `deploy_agent_wrapper.py`) |
| `functionAppName` | string | `"sg-agent-wrapper"` | User | Azure Function App name. Must be globally unique. |
| `resourceGroup` | string | — | User | Azure resource group for the Function App. **Must be configured before deployment.** |

## Validation Rules

The deployment scripts validate config before proceeding:

1. `operationsAgent.thresholds.temperature_max` must be > 0
2. `operationsAgent.thresholds.oee_min` must be between 0.0 and 1.0
3. `operationsAgent.thresholds.yield_min` must be between 0.0 and 1.0
4. `operationsAgent.thresholds.downtime_max_minutes` must be > 0
5. `foundryAgent.projectEndpoint` must be a valid URL (when deploying Foundry Agent)
6. `foundryAgent.model` must be a non-empty string
7. `kqlDatabase.id` must exist (required for Operations Agent data source)
8. `agentWrapper.resourceGroup` must be a non-empty string (when deploying wrapper)
9. `agentWrapper.functionAppName` must be a non-empty string (when deploying wrapper)

## Example: Full config.json After Deployment

```json
{
  "workspace": {
    "id": "e66952f9-431f-45db-bfd4-56e31413ffd9",
    "name": "SG-Manufacturing-Ontology"
  },
  "capacity": { "name": "msfabric001" },
  "lakehouse": { "id": "bf867648-...", "name": "SG_ManufacturingLakehouse" },
  "eventhouse": { "id": "bdc1b545-...", "name": "SG_ManufacturingEventhouse" },
  "kqlDatabase": {
    "id": "8dbb2598-...",
    "name": "SG_ManufacturingEventhouse",
    "queryServiceUri": "https://trd-avnf7am1q6yqb4mnwk.z2.kusto.fabric.microsoft.com"
  },
  "ontology": { "id": "72c7c916-...", "name": "SG_ManufacturingOntology" },
  "semanticModel": { "id": "9af46896-...", "name": "SG-Manufacturing" },
  "apiBase": "https://api.fabric.microsoft.com/v1",
  "operationsAgent": {
    "id": "abc12345-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
    "displayName": "SG-OperationsAgent",
    "powerAutomateConnectionString": "https://prod-xx.westus.logic.azure.com:443/workflows/...",
    "shouldRun": true,
    "recipientUserId": "user-entra-oid",
    "thresholds": {
      "temperature_max": 1100,
      "downtime_max_minutes": 150,
      "oee_min": 0.75,
      "yield_min": 0.85,
      "fault_statuses": ["Fault", "Maintenance"]
    }
  },
  "foundryAgent": {
    "projectEndpoint": "https://eastus2.api.azureml.ms/agents/v1.0/subscriptions/xxx/resourceGroups/xxx/providers/Microsoft.MachineLearningServices/workspaces/xxx",
    "agentId": "asst_abc123def456",
    "agentName": "SG-FoundryAgent",
    "model": "gpt-4o"
  },
  "agentWrapper": {
    "functionUrl": "https://sg-agent-wrapper.azurewebsites.net/api/invoke",
    "functionAppName": "sg-agent-wrapper",
    "resourceGroup": "rg-sg-manufacturing"
  }
}
```

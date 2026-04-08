# Contract: config.json Extensions

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The existing `config.json` at `ontologies/SaintGobain/config.json` is extended with three new top-level sections: `monitoring`, `foundryAgent`, and `notifications`. Existing sections (`workspace`, `capacity`, `lakehouse`, `eventhouse`, `kqlDatabase`, `ontology`, `semanticModel`, `apiBase`) are not modified.

## New Sections

### `monitoring` Section

```json
{
  "monitoring": {
    "enabled": true,
    "scheduleMinutes": 5,
    "evaluationWindow": "10m",
    "thresholds": {
      "temperature_max": 1100,
      "downtime_max_minutes": 150,
      "oee_min": 0.75,
      "yield_min": 0.85,
      "fault_statuses": ["Fault", "Maintenance"]
    },
    "pipelineId": null,
    "notebookId": null
  }
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `enabled` | boolean | `true` | Master switch for monitoring pipeline |
| `scheduleMinutes` | integer | `5` | Pipeline execution interval |
| `evaluationWindow` | string | `"10m"` | Default KQL lookback window |
| `thresholds` | object | (see above) | Anomaly detection thresholds |
| `thresholds.temperature_max` | number | `1100` | Max temperature in °C before alert |
| `thresholds.downtime_max_minutes` | number | `150` | Max non-Operating duration (minutes) |
| `thresholds.oee_min` | number | `0.75` | Minimum OEE (0.0–1.0) |
| `thresholds.yield_min` | number | `0.85` | Minimum yield (0.0–1.0). Yield = 1 − DefectRate |
| `thresholds.fault_statuses` | string[] | `["Fault", "Maintenance"]` | Equipment statuses that trigger fault alerts |
| `pipelineId` | string \| null | `null` | Fabric Data Pipeline ID (populated by `deploy_trigger.py`) |
| `notebookId` | string \| null | `null` | Fabric Notebook ID (populated by `deploy_trigger.py`) |

### `foundryAgent` Section

```json
{
  "foundryAgent": {
    "projectEndpoint": "https://eastus2.api.azureml.ms/agents/v1.0/subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.MachineLearningServices/workspaces/{project}",
    "agentId": null,
    "agentName": "SG-OperationsAgent",
    "model": "gpt-4o"
  }
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `projectEndpoint` | string | — | Azure AI Foundry project endpoint URL. **Must be configured before deployment.** |
| `agentId` | string \| null | `null` | Agent ID (populated by `deploy_foundry_agent.py`) |
| `agentName` | string | `"SG-OperationsAgent"` | Agent display name |
| `model` | string | `"gpt-4o"` | Model deployment to use |

### `notifications` Section (P3 — Optional)

```json
{
  "notifications": {
    "enabled": false,
    "minSeverity": "high",
    "teamsWebhookUrl": null,
    "emailAddresses": []
  }
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `enabled` | boolean | `false` | Whether notifications are active |
| `minSeverity` | string | `"high"` | Minimum severity to trigger notification |
| `teamsWebhookUrl` | string \| null | `null` | Microsoft Teams incoming webhook URL |
| `emailAddresses` | string[] | `[]` | Email addresses for notification delivery |

## Validation Rules

The deployment scripts validate the config before proceeding:

1. `monitoring.thresholds.temperature_max` must be > 0
2. `monitoring.thresholds.oee_min` must be between 0.0 and 1.0
3. `monitoring.thresholds.yield_min` must be between 0.0 and 1.0
4. `monitoring.thresholds.downtime_max_minutes` must be > 0
5. `monitoring.scheduleMinutes` must be ≥ 1
6. `foundryAgent.projectEndpoint` must be a valid URL (when deploying the agent)
7. `foundryAgent.model` must be a non-empty string
8. If `notifications.enabled` is `true`, at least one of `teamsWebhookUrl` or `emailAddresses` must be configured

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
  "kqlDatabase": { "id": "8dbb2598-...", "name": "SG_ManufacturingEventhouse", "queryServiceUri": "https://..." },
  "ontology": { "id": "72c7c916-...", "name": "SG_ManufacturingOntology" },
  "semanticModel": { "id": "9af46896-...", "name": "SG-Manufacturing" },
  "apiBase": "https://api.fabric.microsoft.com/v1",
  "monitoring": {
    "enabled": true,
    "scheduleMinutes": 5,
    "evaluationWindow": "10m",
    "thresholds": {
      "temperature_max": 1100,
      "downtime_max_minutes": 150,
      "oee_min": 0.75,
      "yield_min": 0.85,
      "fault_statuses": ["Fault", "Maintenance"]
    },
    "pipelineId": "abc123-...",
    "notebookId": "def456-..."
  },
  "foundryAgent": {
    "projectEndpoint": "https://eastus2.api.azureml.ms/agents/v1.0/subscriptions/.../workspaces/sg-foundry-project",
    "agentId": "asst_xyz789...",
    "agentName": "SG-OperationsAgent",
    "model": "gpt-4o"
  },
  "notifications": {
    "enabled": false,
    "minSeverity": "high",
    "teamsWebhookUrl": null,
    "emailAddresses": []
  }
}
```

# Contract: config.json V2 Sections

**Feature**: 004-sales-domain-logistics

## New Config Sections (additive — no V1 changes)

These sections are added to the existing `config.json` at the top level alongside existing keys:

```json
{
    "ontologyV2": {
        "id": null,
        "name": "SG_ManufacturingOntology_V2"
    },
    "dataAgentV2": {
        "id": null,
        "name": "SG_ManufacturingAgent_V2"
    },
    "foundryAgentV2": {
        "projectEndpoint": "<same as foundryAgent.projectEndpoint>",
        "agentId": null,
        "agentName": "SG-FoundryAgent-V2",
        "model": "gpt-4o",
        "vectorStoreId": null
    },
    "semanticModelV2": {
        "id": null,
        "name": "SG-Manufacturing-V2"
    },
    "dashboardV2": {
        "id": null,
        "displayName": "SG-Dashboard-RTI-V2"
    },
    "truckSimulator": {
        "telemetry_interval_seconds": 30,
        "routes_file": "ontologies/SaintGobain/simulator/truck_routes.json",
        "truck_count": 6
    }
}
```

## Field Descriptions

### ontologyV2
| Field | Type | Description | Set By |
|-------|------|-------------|--------|
| id | string \| null | Fabric item ID, populated after deployment | `deploy_ontology_v2.py` |
| name | string | Display name of V2 ontology | Static |

### dataAgentV2
| Field | Type | Description | Set By |
|-------|------|-------------|--------|
| id | string \| null | Fabric item ID, populated after deployment | `deploy_data_agent_v2.py` |
| name | string | Display name of V2 data agent | Static |

### foundryAgentV2
| Field | Type | Description | Set By |
|-------|------|-------------|--------|
| projectEndpoint | string | Azure AI Foundry project endpoint (same as V1) | Static (copied) |
| agentId | string \| null | Foundry agent ID, populated after deployment | `deploy_foundry_agent_v2.py` |
| agentName | string | Display name of V2 foundry agent | Static |
| model | string | LLM model name | Static |
| vectorStoreId | string \| null | Vector store ID with 10 KB articles | `deploy_foundry_agent_v2.py` |

### semanticModelV2
| Field | Type | Description | Set By |
|-------|------|-------------|--------|
| id | string \| null | Fabric item ID, populated after deployment | `deploy_semantic_model_v2.py` |
| name | string | Display name of V2 semantic model | Static |

### dashboardV2
| Field | Type | Description | Set By |
|-------|------|-------------|--------|
| id | string \| null | Fabric item ID, populated after deployment | `deploy_rti_dashboard_v2.py` |
| displayName | string | Display name of V2 dashboard | Static |

### truckSimulator
| Field | Type | Description | Set By |
|-------|------|-------------|--------|
| telemetry_interval_seconds | integer | Interval between GPS writes to KQL | Static (default 30) |
| routes_file | string | Path to truck routes JSON | Static |
| truck_count | integer | Number of active simulated trucks | Static (default 6) |

## Invariant

Existing config sections (`workspace`, `capacity`, `lakehouse`, `eventhouse`, `kqlDatabase`, `ontology`, `semanticModel`, `operationsAgent`, `foundryAgent`, `simulator`, `dashboard`) are **never modified** by V2 scripts.

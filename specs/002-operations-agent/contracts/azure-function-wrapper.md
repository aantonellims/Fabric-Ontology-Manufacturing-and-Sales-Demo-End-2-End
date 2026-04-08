# Contract: Azure Function Wrapper

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The Azure Function Wrapper is an HTTP-triggered Azure Function that bridges Power Automate's synchronous HTTP world to the Foundry Agent's asynchronous conversation API. It implements:
1. The Foundry Agent **invoke loop** (thread → message → run → poll → tool execution → submit → response)
2. Three **tool handlers** (query_ontology, query_telemetry, get_equipment_context) that call Fabric APIs

## HTTP Endpoint

| Property | Value |
|----------|-------|
| Method | `POST` |
| Path | `/api/invoke` |
| Auth | Function-level key (`x-functions-key` header) |
| Content-Type | `application/json` |
| Timeout | 60 seconds (configurable in `host.json`) |

### Request

Body: [AlertPayload](alert-payload.md) JSON.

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

### Response (200 OK)

The Foundry Agent's structured analysis as plain text (markdown-formatted).

```json
{
  "status": "completed",
  "agentResponseTimeMs": 12450,
  "response": "## Context Analysis\n...\n## Equipment Hierarchy\n...\n## Root Cause Hypothesis\n...\n## Recommended Actions\n...\n## Incident Summary\n...\n## Severity Assessment\n..."
}
```

### Response (500 Error)

```json
{
  "status": "error",
  "error": "Foundry Agent run failed: <details>",
  "agentResponseTimeMs": 5200
}
```

### Response (408 Timeout)

```json
{
  "status": "timeout",
  "error": "Foundry Agent run did not complete within 55 seconds",
  "agentResponseTimeMs": 55000
}
```

## Invoke Loop Implementation

The wrapper implements the full Foundry Agent conversation pattern:

```python
# Pseudocode — actual implementation in agent_wrapper/function_app.py
async def invoke_foundry_agent(alert_payload: dict) -> str:
    client = AgentsClient(endpoint, credential=DefaultAzureCredential())
    
    # 1. Create thread
    thread = client.threads.create()
    
    # 2. Add user message (alert as JSON string)
    client.messages.create(
        thread_id=thread.id,
        role="user",
        content=json.dumps(alert_payload)
    )
    
    # 3. Create run
    run = client.runs.create(thread_id=thread.id, agent_id=AGENT_ID)
    
    # 4. Poll loop
    while run.status in ("queued", "in_progress", "requires_action"):
        if run.status == "requires_action":
            # 5. Execute tool calls
            tool_outputs = []
            for tool_call in run.required_action.submit_tool_outputs.tool_calls:
                result = dispatch_tool(tool_call.function.name, tool_call.function.arguments)
                tool_outputs.append({"tool_call_id": tool_call.id, "output": result})
            
            # 6. Submit tool outputs
            run = client.runs.submit_tool_outputs(
                thread_id=thread.id, run_id=run.id, tool_outputs=tool_outputs
            )
        else:
            time.sleep(1)
            run = client.runs.get(thread_id=thread.id, run_id=run.id)
    
    # 7. Get final message
    if run.status == "completed":
        messages = client.messages.list(thread_id=thread.id)
        return messages.data[0].content[0].text.value
    else:
        raise Exception(f"Run failed: {run.last_error}")
```

## Tool Handler Specifications

### `query_ontology`

Calls the Fabric Ontology GQL API.

| Property | Value |
|----------|-------|
| API endpoint | `POST https://api.fabric.microsoft.com/v1/workspaces/{wsId}/graphqlapis/{ontologyId}/graphql` |
| Auth | `Authorization: Bearer <token>` via `DefaultAzureCredential` (scope: `https://api.fabric.microsoft.com/.default`) |
| Input | `gql_query` (string) — GQL query |
| Output | GQL response JSON (data + errors) |

**Example input** (from Foundry Agent tool call):
```json
{"gql_query": "MATCH (e:Equipment)-[:Has_Sensor]->(s:Sensor) WHERE e.EquipmentId = 'SG-EQ-003' RETURN s.Name, s.SensorType"}
```

**Example output** (returned to Foundry Agent):
```json
{"data": [{"s.Name": "Temperature Sensor F3", "s.SensorType": "Temperature"}]}
```

### `query_telemetry`

Calls the KQL Management API.

| Property | Value |
|----------|-------|
| API endpoint | `POST https://{queryServiceUri}/v1/rest/query` |
| Auth | `Authorization: Bearer <token>` via `DefaultAzureCredential` (scope: `https://kusto.kusto.windows.net/.default`) |
| Input | `kql_query` (string) — KQL query |
| Output | KQL result JSON (tables + rows) |

**Example input**:
```json
{"kql_query": "SensorTelemetry | where SensorId == 'SG-SN-005' | where Timestamp > ago(1h) | order by Timestamp desc | take 10"}
```

**Example output**:
```json
{"tables": [{"rows": [["SG-SN-005", "2026-04-08T14:25:00Z", 1180.5, "°C", "Good"]]}]}
```

### `get_equipment_context`

Multi-hop convenience function combining multiple GQL queries.

| Property | Value |
|----------|-------|
| Input | `equipment_id` (string) |
| Output | Consolidated context JSON |

**Implementation**: Chains 5 GQL queries sequentially:
1. Equipment properties: `MATCH (e:Equipment) WHERE e.EquipmentId = '{id}' RETURN e`
2. Parent line: `MATCH (l:ProductionLine)-[:Has_Equipment]->(e:Equipment) WHERE e.EquipmentId = '{id}' RETURN l`
3. Parent plant: `MATCH (p:Plant)-[:Has_Line]->(l:ProductionLine)-[:Has_Equipment]->(e:Equipment) WHERE e.EquipmentId = '{id}' RETURN p`
4. Sibling equipment: `MATCH (l:ProductionLine)-[:Has_Equipment]->(e2:Equipment) WHERE l.LineId = '{lineId}' RETURN e2`
5. Sensors: `MATCH (e:Equipment)-[:Has_Sensor]->(s:Sensor) WHERE e.EquipmentId = '{id}' RETURN s`

**Example output**:
```json
{
  "equipment": {"EquipmentId": "SG-EQ-003", "Name": "Coating Robot C1", "Type": "CoatingRobot"},
  "line": {"LineId": "SG-LN-002", "Name": "Coating Line A"},
  "plant": {"PlantId": "SG-PLT-002", "Name": "Isover Chemille Insulation"},
  "siblingEquipment": [
    {"EquipmentId": "SG-EQ-004", "Name": "Mixing Unit M1"}
  ],
  "sensors": [
    {"SensorId": "SG-SN-005", "Name": "Temperature Sensor C1", "SensorType": "Temperature"},
    {"SensorId": "SG-SN-006", "Name": "Pressure Sensor C1", "SensorType": "Pressure"}
  ]
}
```

## Error Handling

| Scenario | Wrapper Behavior |
|----------|-----------------|
| GQL API unreachable | Tool handler returns `{"error": "Ontology API unavailable"}` — agent sees error and degrades gracefully |
| KQL query fails | Tool handler returns `{"error": "KQL query failed: <detail>"}` — agent notes missing telemetry data |
| Tool handler timeout (>10s) | Returns partial result or error — does not block the invoke loop |
| Invalid equipment ID in `get_equipment_context` | Returns `{"error": "Equipment not found in ontology"}` — agent provides generic recommendations |
| Foundry Agent run fails | Wrapper returns 500 with error details |
| Polling timeout (>55s) | Wrapper returns 408 so Power Automate doesn't hang |
| Invalid AlertPayload | Wrapper returns 400 with validation error |

## Application Settings

| Name | Description | Source |
|------|-------------|--------|
| `FOUNDRY_PROJECT_ENDPOINT` | Foundry project endpoint URL | `config.json` → `foundryAgent.projectEndpoint` |
| `FOUNDRY_AGENT_ID` | Foundry Agent ID | `config.json` → `foundryAgent.agentId` |
| `FABRIC_WORKSPACE_ID` | Fabric workspace ID | `config.json` → `workspace.id` |
| `FABRIC_ONTOLOGY_ID` | Ontology item ID | `config.json` → `ontology.id` |
| `KQL_QUERY_URI` | KQL query service URI | `config.json` → `kqlDatabase.queryServiceUri` |
| `KQL_DATABASE_NAME` | KQL database name | `config.json` → `kqlDatabase.name` |

## Deployment

The wrapper is deployed via `deploy/deploy_agent_wrapper.py`:

1. `az functionapp create` — creates the Function App (or reuses existing)
2. `az functionapp config appsettings set` — configures application settings
3. `az functionapp identity assign` — enables system-assigned managed identity
4. `az functionapp deployment source config-zip` — deploys `agent_wrapper/` as a zip
5. Saves `agentWrapper.functionUrl` to `config.json`

### Local Development

```bash
cd agent_wrapper
cp local.settings.json.example local.settings.json  # fill in values
func start
# POST to http://localhost:7071/api/invoke
```

The Function uses `DefaultAzureCredential`, which resolves to `az login` credentials locally and the Function App's managed identity in Azure.

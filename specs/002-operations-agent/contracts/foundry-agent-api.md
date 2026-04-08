# Contract: Foundry Agent API

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The Foundry Agent is invoked by the trigger script via the `azure-ai-projects` SDK. Communication follows the OpenAI-compatible Agents API pattern: create a thread, post a message, run the agent, and poll for completion (handling function-calling tool requests in-process).

## Agent Identity

| Property | Value |
|----------|-------|
| Name | `SG-OperationsAgent` |
| Model | `gpt-4o` (configurable via `config.json`) |
| Type | Prompt agent with function-calling tools |
| SDK | `azure-ai-projects` (`AgentsClient`) |

## Input: User Message (AlertPayload)

The trigger script sends the alert as a structured user message to the agent thread:

```
ANOMALY DETECTED — Immediate Analysis Required

Type: {anomalyType}
Equipment: {equipmentId}
Severity: {severity}
Detected At: {timestamp}
Triggering Value: {value}
Threshold: {threshold}
Source Table: {kqlTable}
Evaluation Window: {evaluationWindow}

Please analyze this anomaly using the available tools. Query the ontology
to understand the equipment context (parent line, parent plant, sibling
equipment, associated sensors). Check recent telemetry for related equipment.
Provide a structured incident report with context analysis, recommended
corrective actions (prioritized), and an incident summary.
```

## Output: Agent Response (IncidentReport)

The agent's final text response is parsed as a structured incident report. The agent is instructed (via system prompt) to respond in this format:

```
## Context Analysis
{free-text analysis of what happened, where, and what is affected}

## Equipment Hierarchy
- Plant: {plantName} ({plantId})
- Line: {lineName} ({lineId})
- Equipment: {equipmentName} ({equipmentId})
- Related Sensors: {list of sensors on this equipment}
- Sibling Equipment: {other equipment on the same line}

## Recommended Actions
1. [IMMEDIATE] {action description}
2. [SHORT-TERM] {action description}
3. [PREVENTIVE] {action description}

## Incident Summary
{one-line summary suitable for a dashboard or notification}

## Severity Assessment
Original: {severity} | Adjusted: {adjusted severity based on context}
```

The trigger script extracts:
- `AgentAnalysis` ← "Context Analysis" section (raw text)
- `RecommendedActions` ← "Recommended Actions" section (parsed to JSON array)
- `IncidentSummary` ← "Incident Summary" section (one-line string)

## Function-Calling Tools

The agent has 3 tools it can invoke during analysis:

### Tool 1: `query_ontology`

Query the Fabric Ontology GQL API for entity relationships.

**Parameters**:
```json
{
  "name": "query_ontology",
  "description": "Query the Saint-Gobain manufacturing ontology to find entity properties and relationships. Use GQL syntax.",
  "parameters": {
    "type": "object",
    "properties": {
      "gql_query": {
        "type": "string",
        "description": "GQL query to execute. Example: MATCH (e:Equipment)-[:Has_Sensor]->(s:Sensor) WHERE e.EquipmentId = 'SG-EQ-001' RETURN s.Name, s.SensorType"
      }
    },
    "required": ["gql_query"]
  }
}
```

**Middleware Implementation**: The trigger script executes the GQL query against the Fabric Ontology GQL API endpoint (`POST /workspaces/{wsId}/graphqlapis/{ontologyId}/graphql`) and returns the result as a JSON string.

### Tool 2: `query_telemetry`

Query KQL telemetry data for recent readings.

**Parameters**:
```json
{
  "name": "query_telemetry",
  "description": "Query the KQL database for recent telemetry data. Use KQL syntax.",
  "parameters": {
    "type": "object",
    "properties": {
      "kql_query": {
        "type": "string",
        "description": "KQL query to execute against the telemetry database. Example: SensorTelemetry | where SensorId == 'SG-SN-001' | where Timestamp > ago(1h) | order by Timestamp desc | take 10"
      }
    },
    "required": ["kql_query"]
  }
}
```

**Middleware Implementation**: The trigger script executes the KQL query against the Kusto query endpoint (`POST {queryServiceUri}/v1/rest/query`) and returns the result as a JSON table.

### Tool 3: `get_equipment_context`

Convenience tool that retrieves full equipment context in a single call (reduces round-trips).

**Parameters**:
```json
{
  "name": "get_equipment_context",
  "description": "Get the full context for a piece of equipment: parent line, parent plant, sibling equipment on the same line, and all sensors attached to this equipment.",
  "parameters": {
    "type": "object",
    "properties": {
      "equipment_id": {
        "type": "string",
        "description": "Equipment ID (e.g., SG-EQ-001)"
      }
    },
    "required": ["equipment_id"]
  }
}
```

**Middleware Implementation**: Executes a multi-hop GQL query:
```
MATCH (p:Plant)-[:Has_Line]->(l:ProductionLine)-[:Has_Equipment]->(e:Equipment)
WHERE e.EquipmentId = '{equipment_id}'
OPTIONAL MATCH (e)-[:Has_Sensor]->(s:Sensor)
OPTIONAL MATCH (l)-[:Has_Equipment]->(sibling:Equipment)
WHERE sibling.EquipmentId != '{equipment_id}'
RETURN p, l, e, collect(s) as sensors, collect(sibling) as siblings
```

Returns a structured JSON object:
```json
{
  "equipment": {"id": "SG-EQ-001", "name": "Float Bath", "type": "Furnace"},
  "line": {"id": "SG-LN-001", "name": "Float Line 1"},
  "plant": {"id": "SG-PLT-001", "name": "Saint-Gobain Aachen Flat Glass"},
  "sensors": [{"id": "SG-SN-001", "name": "Bath Temp Primary", "type": "Temperature"}],
  "siblings": [{"id": "SG-EQ-002", "name": "Annealing Lehr"}]
}
```

## Error Handling

| Scenario | Behavior |
|----------|----------|
| Agent endpoint unreachable | Retry 3x with exponential backoff (1s, 2s, 4s); log failure; continue to next anomaly |
| Function call fails (GQL/KQL error) | Return error message to agent; agent produces degraded analysis without that context |
| Agent exceeds token limit | System prompt truncates historical context; always includes current alert data |
| Agent response unparseable | Store raw response text as `AgentAnalysis`; set `RecommendedActions` to `[]` and `IncidentSummary` to "Agent response could not be parsed" |
| Agent times out (>60s) | Cancel run; log timeout; create incident with `AgentAnalysis = "Agent timed out"` |

## Rate Limits

- Maximum 1 concurrent agent invocation per pipeline run
- Anomalies within the same evaluation window are processed sequentially
- If >10 anomalies detected in a single run, process first 10 and log overflow warning

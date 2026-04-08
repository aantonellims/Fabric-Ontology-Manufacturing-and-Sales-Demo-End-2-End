# Contract: Foundry Agent API

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The Foundry Agent is a prompt agent deployed in Azure AI Foundry with function-calling tools. It is **invoked by the Azure Function Wrapper** (not directly by Power Automate). The wrapper handles the thread/run lifecycle; this contract defines the agent's identity, tools, and response format.

## Agent Identity

| Property | Value |
|----------|-------|
| Name | `SG-FoundryAgent` |
| Model | `gpt-4o` (configurable via `config.json`) |
| Type | Prompt agent with function-calling tools |
| SDK | `azure-ai-projects` (`AgentsClient`) — for deployment and wrapper invocation |
| Invoked by | Azure Function Wrapper (via `AgentsClient` thread/run API) |

## Input

The wrapper adds the AlertPayload as a user message to a new thread:

```
User message content (string): 
{
  "EquipmentId": "SG-EQ-003",
  "AnomalyType": "temperature_exceedance",
  "Value": 1180,
  "Threshold": 1100,
  "Severity": "critical",
  "Timestamp": "2026-04-08T14:30:00Z"
}
```

The system prompt instructs the agent to interpret this as an anomaly alert and initiate analysis.

## Output: Agent Response (Structured Text)

The agent responds with a structured markdown response. The wrapper returns this as the HTTP response body.

```
## Context Analysis
{free-text analysis of what happened, where, and what is affected}

## Equipment Hierarchy
- Plant: {plantName} ({plantId})
- Line: {lineName} ({lineId})
- Equipment: {equipmentName} ({equipmentId})
- Related Sensors: {list of sensors on this equipment}
- Sibling Equipment: {other equipment on the same line}

## Root Cause Hypothesis
{analysis of why the anomaly occurred, correlating with other data}

## Recommended Actions
1. [IMMEDIATE] {action description}
2. [SHORT-TERM] {action description}
3. [PREVENTIVE] {action description}

## Incident Summary
{one-line summary suitable for a dashboard or notification}

## Severity Assessment
Original: {severity} | Adjusted: {adjusted severity based on context}
```

For incident persistence (optional Power Automate step):
- `AgentAnalysis` ← "Context Analysis" section
- `RecommendedActions` ← "Recommended Actions" section (parsed to JSON array)
- `IncidentSummary` ← "Incident Summary" section

## Function-Calling Tools

The agent has 3 tools. When it issues a tool call, the **Azure Function Wrapper** executes the tool handler and submits results back via `submit_tool_outputs`. See [azure-function-wrapper.md](azure-function-wrapper.md) for handler implementation details.

### Tool 1: `query_ontology`

Query the Fabric Ontology GQL API for entity relationships.

```json
{
  "name": "query_ontology",
  "description": "Query the Saint-Gobain manufacturing ontology to find entity properties and relationships. Use GQL syntax to traverse the entity graph: Plants, Lines, Equipment, Sensors, Products.",
  "parameters": {
    "type": "object",
    "properties": {
      "gql_query": {
        "type": "string",
        "description": "GQL query. Example: MATCH (e:Equipment)-[:Has_Sensor]->(s:Sensor) WHERE e.EquipmentId = 'SG-EQ-001' RETURN s.Name, s.SensorType"
      }
    },
    "required": ["gql_query"]
  }
}
```

### Tool 2: `query_telemetry`

Query the KQL database for recent telemetry data.

```json
{
  "name": "query_telemetry",
  "description": "Query the KQL database for recent sensor telemetry, equipment status, or production metrics. Use KQL syntax.",
  "parameters": {
    "type": "object",
    "properties": {
      "kql_query": {
        "type": "string",
        "description": "KQL query. Example: SensorTelemetry | where SensorId == 'SG-SN-001' | where Timestamp > ago(1h) | order by Timestamp desc | take 10"
      }
    },
    "required": ["kql_query"]
  }
}
```

### Tool 3: `get_equipment_context`

Combined multi-hop resolution: equipment → line → plant → sibling equipment → sensors.

```json
{
  "name": "get_equipment_context",
  "description": "Get comprehensive context for a piece of equipment: its parent line, parent plant, sibling equipment on the same line, and all associated sensors. Returns the full equipment hierarchy.",
  "parameters": {
    "type": "object",
    "properties": {
      "equipment_id": {
        "type": "string",
        "description": "Equipment ID (e.g., 'SG-EQ-003')"
      }
    },
    "required": ["equipment_id"]
  }
}
```

## System Prompt Summary

The Foundry Agent's system prompt includes:
1. **Domain context**: Saint-Gobain manufacturing (glass production, 5 plants, product types, quality standards)
2. **Ontology model**: Plant → Line → Equipment → Sensor hierarchy, relationship types (`Has_Line`, `Has_Equipment`, `Has_Sensor`, `Assigned_To`, `Produces`)
3. **Instructions**: Always query the ontology before recommending actions. Use `get_equipment_context` first for equipment-related alerts. Check related telemetry for cascading failures.
4. **Output format**: Structured markdown with sections for Context Analysis, Equipment Hierarchy, Root Cause, Recommended Actions, Incident Summary, Severity Assessment.
5. **Behavior**: Categorize actions by urgency (immediate/short-term/preventive). Adjust severity based on context. Note data gaps explicitly.

## Error Handling

| Scenario | Agent Behavior |
|----------|---------------|
| Tool returns error | Agent notes the limitation in its response, proceeds with available data |
| No ontology data found | Agent provides generic recommendations, explicitly states "equipment not found in ontology" |
| KQL returns empty | Agent notes "no recent telemetry data available" and focuses on ontology context |
| Multiple concurrent anomalies | Agent handles each independently based on the alert in the user message |

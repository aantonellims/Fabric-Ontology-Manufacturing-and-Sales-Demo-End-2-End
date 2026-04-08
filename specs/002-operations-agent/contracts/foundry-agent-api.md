# Contract: Foundry Agent API

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Overview

The Foundry Agent is a prompt agent deployed in Azure AI Foundry with two native tools: `fabric_dataagent_preview` (connecting to the existing Fabric Data Agent) and `file_search` (KB articles knowledge index). It is invoked **directly** by Power Automate via the Foundry REST API — no wrapper, no invoke loop.

## Agent Identity

| Property | Value |
|----------|-------|
| Name | `SG-FoundryAgent` |
| Model | `gpt-4o` (configurable via `config.json`) |
| Type | Prompt agent with native server-side tools |
| SDK | `azure-ai-projects` (`AgentsClient`) — for deployment only |
| Invoked by | Power Automate HTTP action → `POST /openai/v1/responses` |

## Invocation: REST API

### Endpoint

```
POST {projectEndpoint}/openai/v1/responses
```

### Authentication

Bearer token from Azure AD. Power Automate obtains this via the "HTTP with Azure AD" connector (resource: `https://ml.azure.com`).

### Request

```json
{
  "input": "<alert text with parameters and instructions>",
  "agent_reference": {
    "name": "SG-FoundryAgent"
  },
  "tool_choice": "auto"
}
```

The `input` field contains the formatted alert text. See [alert-payload.md](alert-payload.md) for the exact format.

### Response

The response contains the agent's full output after all tool calls have been executed server-side:

```json
{
  "id": "resp_...",
  "output": [
    {
      "type": "message",
      "content": [
        {
          "type": "output_text",
          "text": "## Context Analysis\n..."
        }
      ]
    }
  ],
  "status": "completed"
}
```

Power Automate extracts `output[0].content[0].text` for the structured response.

## Output: Agent Response (Structured Markdown)

The agent responds with a structured markdown response:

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

## KB References
- {KB-XXX}: {article title} — {relevant section}

## Incident Summary
{one-line summary suitable for a dashboard or notification}

## Severity Assessment
Original: {severity} | Adjusted: {adjusted severity based on context}
```

## Tools

### Tool 1: `fabric_dataagent_preview`

Connects to the existing Fabric Data Agent (`SG_ManufacturingAgent` from 001-ontology-e2e).

| Property | Value |
|----------|-------|
| Tool type | `fabric_dataagent_preview` |
| Connection | Foundry project connection → Microsoft Fabric workspace |
| Artifact | `SG_ManufacturingAgent` (Data Agent) |
| Capabilities | Ontology GQL queries, KQL telemetry queries, semantic model queries |
| Execution | Server-side — Foundry delegates to the Fabric Data Agent internally |
| Setup | Manual: create Foundry-Fabric connection in portal; store connection ID in `config.json` |

The Foundry Agent sends natural-language queries to the Fabric Data Agent, which translates them into GQL, KQL, or semantic model queries. Examples:
- "What equipment is SG-EQ-003 and what line/plant does it belong to?"
- "Show recent SensorTelemetry for all sensors on Float Line 1 in the last 2 hours"
- "What is the current status of all equipment on production line SG-LN-001?"

### Tool 2: `file_search`

Vector store containing 8 KB articles for equipment-specific resolution procedures.

| Property | Value |
|----------|-------|
| Tool type | `file_search` |
| Vector store | Created at deploy time; ID stored in `config.json` → `foundryAgent.vectorStoreId` |
| Files | 8 Markdown articles: KB-001 through KB-008 |
| Source | `ontologies/SaintGobain/foundry-agent/knowledge/*.md` |
| Execution | Server-side — Foundry performs vector search internally |

## System Prompt

The agent's system prompt instructs it to:

1. Always query the Fabric Data Agent first to resolve the equipment hierarchy (equipment → line → plant → siblings)
2. Always search the knowledge base for applicable KB articles
3. Correlate alert data with related equipment telemetry and status
4. Generate a structured response with all required sections
5. Cite specific KB article IDs and procedures in recommendations
6. Categorize corrective actions by urgency (immediate / short-term / preventive)

The system prompt is stored in `ontologies/SaintGobain/foundry-agent/system-prompt.md` and embedded in the agent at deploy time.

## Deployment

Created by `deploy/deploy_foundry_agent.py` using the `azure-ai-projects` SDK:

```python
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

client = AIProjectClient(endpoint=project_endpoint, credential=DefaultAzureCredential())

# 1. Create vector store + upload KB files
vector_store = client.agents.create_vector_store(name="SG-KnowledgeBase")
for kb_file in kb_files:
    client.agents.upload_file_and_poll(file_path=kb_file, purpose="agents")
# ... attach files to vector store ...

# 2. Create agent with tools
agent = client.agents.create_agent(
    model=model_name,
    name="SG-FoundryAgent",
    instructions=system_prompt,
    tools=[
        {"type": "fabric_dataagent_preview"},
        {"type": "file_search"}
    ],
    tool_resources={
        "fabric_dataagent_preview": {
            "connection_id": fabric_connection_id,
            "data_agents": [{"name": "SG_ManufacturingAgent"}]
        },
        "file_search": {
            "vector_store_ids": [vector_store.id]
        }
    }
)
```

**Note**: The exact SDK API for `fabric_dataagent_preview` tool type may vary. The deploy script will be implemented based on the latest `azure-ai-projects` SDK documentation.

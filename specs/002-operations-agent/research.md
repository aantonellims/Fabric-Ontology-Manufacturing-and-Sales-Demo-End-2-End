# Research: Fabric Operations Agent → Power Automate → Microsoft Foundry Agent

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Decision 1: Fabric Operations Agent (native RTI item)

**Decision**: Deploy a Fabric Operations Agent as a first-party Fabric item (`type: OperationsAgent`) via the Fabric REST API, with a `Configurations.json` definition that contains goals, instructions, KQL data source, and a Power Automate custom action.

**Rationale**:
- The Fabric Operations Agent is a native RTI (Real-Time Intelligence) item that autonomously monitors data sources and triggers actions. It eliminates the need for custom KQL polling scripts, Data Pipelines, or Notebooks for scheduling.
- The agent generates its own playbook of monitoring rules from the business goals and natural-language instructions. Anomaly detection logic is expressed declaratively, not as KQL query code.
- Deployment follows the same REST API pattern as other Fabric items (`POST /workspaces/{wsId}/items` with `type: OperationsAgent`), consistent with constitution principle II (Fabric-Native, Script-First).
- Built-in Teams notifications via the Fabric Operations Agent Teams app — no separate notification infrastructure needed.
- Item definition uses `updateDefinition` API with Base64-encoded `Configurations.json`, same pattern as `deploy_ontology_definition.py`.

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Custom KQL polling script | Requires maintaining scheduling infrastructure (Data Pipeline + Notebook); duplicates what the Operations Agent does natively |
| Fabric Activator (Reflex) | Limited REST API for programmatic rule deployment; GUI-oriented |
| Eventstream triggers | Requires additional Eventstream infrastructure; data already flows into KQL |
| Azure Functions timer trigger | Adds non-Fabric infrastructure for monitoring; Operations Agent is purpose-built |

**Key Configuration Structure** (`Configurations.json`):
```json
{
  "goals": ["Minimize equipment downtime", "Prevent cascading failures", ...],
  "instructions": "Monitor SensorTelemetry for temperature > {threshold}...",
  "dataSources": [{ "type": "KustoDatabase", "databaseId": "{kqlDatabaseId}" }],
  "actions": [{ "kind": "PowerAutomateAction", "parameters": {...} }],
  "shouldRun": true,
  "recipient": { "type": "User", "id": "{recipientId}" }
}
```

---

## Decision 2: Power Automate as Integration Bridge (Direct Foundry Call)

**Decision**: Use a Power Automate flow as the bridge between the Fabric Operations Agent and the Foundry Agent. The flow receives alert parameters from the Operations Agent's `PowerAutomateAction`, then calls the Foundry Agent **directly** via the Foundry REST API (`POST {projectEndpoint}/openai/v1/responses`) — a single synchronous HTTP call.

**Rationale**:
- The Operations Agent's action mechanism supports `PowerAutomateAction` natively — this is the designed integration point for custom logic beyond Teams notifications.
- The Foundry REST API endpoint `/openai/v1/responses` is a **synchronous, stateless HTTP call**: send the alert as `input`, specify the agent via `agent_reference`, and get the full agent response in one round-trip. No thread management, no polling, no invoke loop.
- This eliminates the need for an Azure Function wrapper. Power Automate's HTTP action can call the Foundry REST API directly with the alert payload.
- Power Automate provides built-in retry policies, error handling, run history logging, and conditional branching without custom code.
- Power Automate can optionally log responses, post to Teams channels, create Planner tasks, or write to SharePoint — enabling downstream actions without additional code.

**Why no Azure Function wrapper?**: The previous plan assumed the Foundry Agent API required a stateful thread/run pattern with polling and tool-call submission. The `/openai/v1/responses` endpoint eliminates this — it handles the full agent execution (including tool calls) server-side and returns the completed response. Power Automate's HTTP action is sufficient.

**Manual Step Required**: The Power Automate flow connection requires a one-time manual step: copy the Operations Agent's connection string from the Fabric portal and paste it into the flow's Fabric Activator trigger connector. This cannot be automated via REST API because Power Automate connections require interactive authentication consent.

**Flow Structure**:
```
Trigger: Fabric Activator (when Operations Agent fires action)
  → Parse JSON (extract EquipmentId, AnomalyType, Value, Threshold, Severity)
  → HTTP POST to Foundry REST API:
      URL: {projectEndpoint}/openai/v1/responses
      Headers: Authorization: Bearer {token}, Content-Type: application/json
      Body: {
        "input": "Alert: {EquipmentId} - {AnomalyType} ...",
        "agent_reference": { "name": "SG-FoundryAgent" },
        "tool_choice": "auto"
      }
  → Parse response (Foundry Agent analysis)
  → (Optional) Post summary to Teams channel
  → (Optional) Write incident to Lakehouse via Fabric API
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Azure Function wrapper + invoke loop | Over-architected — `/openai/v1/responses` handles the full execution server-side; no wrapper needed |
| Direct HTTP from Operations Agent | Operations Agent doesn't support raw HTTP actions — only Power Automate or Fabric Activator actions |
| Logic Apps | More expensive and heavyweight than Power Automate for simple HTTP bridging |
| Event Grid → Azure Function | Adds unnecessary event infrastructure and a non-Fabric compute layer |

---

## Decision 3: Foundry REST API `/openai/v1/responses` (Synchronous Invocation)

**Decision**: Invoke the Foundry Agent via `POST {projectEndpoint}/openai/v1/responses` — a single synchronous HTTP call that handles the full agent execution including tool calls.

**Rationale**:
- The `/openai/v1/responses` API is a **stateless, synchronous endpoint**: send `input` (the alert text), specify the agent via `agent_reference`, and the Foundry runtime handles everything — tool selection, tool execution (server-side), multi-turn reasoning, and response generation.
- The Foundry Agent's tools (`fabric_dataagent_preview`, `file_search`) are **server-side tools** — Foundry executes them internally. There is no `requires_action` callback to the caller, no tool output submission, no polling loop.
- This means Power Automate needs only a single HTTP POST action — no loops, no branching, no invoke management.
- Auth: Power Automate uses a service principal or managed identity bearer token for the HTTP call. The token can be obtained via the "HTTP with Azure AD" connector or a pre-configured connection.

**Request Format**:
```json
POST {projectEndpoint}/openai/v1/responses
Authorization: Bearer {token}
Content-Type: application/json

{
  "input": "Manufacturing alert: Equipment SG-EQ-003 has temperature_exceedance. Value: 1180°C, Threshold: 1100°C, Severity: critical. Timestamp: 2026-04-08T14:30:00Z. Analyze using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures.",
  "agent_reference": {
    "name": "SG-FoundryAgent"
  },
  "tool_choice": "auto"
}
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| `AgentsClient` thread/run pattern (SDK) | Requires a wrapper to manage stateful conversation; `/openai/v1/responses` is simpler |
| Power Automate calling Foundry SDK | Power Automate can't run Python SDK code; HTTP is the native integration |
| Custom invoke loop in Power Automate | Fragile, hard to debug; unnecessary since Foundry handles execution server-side |

---

## Decision 4: Foundry Prompt Agent with Native Tools (No Custom Handlers)

**Decision**: Deploy a Microsoft Foundry **prompt agent** with two native tool integrations: `fabric_dataagent_preview` (connecting to the existing Fabric Data Agent from 001) and `file_search` (a knowledge index with KB articles). No custom function-calling tools or tool handlers.

**Rationale**:
- **`fabric_dataagent_preview`**: A first-party Foundry tool type that connects to a **published Fabric Data Agent**. The Foundry Agent delegates data queries to the Fabric Data Agent, which already knows the ontology, KQL telemetry tables, and semantic model. No custom GQL/KQL handlers needed — the Data Agent handles all data access natively.
- **`file_search`**: A first-party Foundry tool that performs vector search over uploaded files. The 8 KB articles are uploaded to a vector store at deploy time, and the agent searches them automatically when relevant.
- Both tools are **server-side** — Foundry executes them internally during the `/openai/v1/responses` call. No caller-side tool execution, no `requires_action` callbacks.
- The `azure-ai-projects` SDK (`AgentsClient`) is used to create the agent with tool definitions at deploy time.
- The system prompt embeds Saint-Gobain manufacturing context, the ontology relationship model, and instructions to always query the Data Agent and search the knowledge base before recommending actions.

**Tool Integration Setup**:
1. **Fabric Data Agent tool**: Requires a Foundry project connection of type "Microsoft Fabric" linking to the workspace and Data Agent artifact. The connection is created manually in the Foundry portal (Connected Resources → Microsoft Fabric). The `deploy_foundry_agent.py` script references this connection ID from `config.json`.
2. **File search tool**: The script creates a vector store, uploads the 8 KB `.md` files, and attaches the vector store to the agent.

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Custom function-calling tools + wrapper | Over-architected; requires Azure Function, invoke loop, tool handlers — all replaced by `fabric_dataagent_preview` |
| Hosted agent (Docker) | Requires ACR, container management — over-architected for this use case |
| LangChain/Semantic Kernel | Adds framework complexity; Foundry's native tools are sufficient |
| MCP server for tool hosting | Adds infrastructure; Foundry's server-side tool execution eliminates the need |

---

## Decision 5: Knowledge Index (Vector Store) for KB Articles

**Decision**: Upload the 8 KB articles (`KB-001` through `KB-008`) from `ontologies/SaintGobain/foundry-agent/knowledge/` to a Foundry vector store, and attach it to the Foundry Agent as a `file_search` tool.

**Rationale**:
- The KB articles contain equipment-specific resolution procedures, root cause checklists, and historical incident data. These are too detailed to embed entirely in the system prompt.
- Vector search enables the agent to find the most relevant KB article(s) for a given alert — e.g., a temperature exceedance on a float bath → KB-001.
- The `file_search` tool is a first-party Foundry capability — no custom RAG pipeline needed.
- Articles are authored as Markdown files and maintained in the repo. The deploy script reads them from the filesystem and uploads via the SDK.

**KB Articles**:
| ID | Filename | Coverage |
|----|----------|----------|
| KB-001 | `KB-001-float-bath-temperature-exceedance.md` | Tin Bath Heater, Float Bath temperature issues |
| KB-002 | `KB-002-equipment-fault-cascade.md` | Cascading failures across production lines |
| KB-003 | `KB-003-oee-below-target.md` | OEE degradation analysis and corrective actions |
| KB-004 | `KB-004-cupola-furnace-fiberizing.md` | Cupola furnace and fiberizing line issues |
| KB-005 | `KB-005-automotive-glass-bending-tempering.md` | Automotive glass bending and tempering |
| KB-006 | `KB-006-coating-sputter-cvd-anomalies.md` | Coating sputter and CVD anomalies |
| KB-007 | `KB-007-mortar-mixer-bagging.md` | Mortar mixer and bagging line issues |
| KB-008 | `KB-008-laminating-autoclave-pvb.md` | Laminating autoclave and PVB issues |

**Deployment approach**:
1. `deploy_foundry_agent.py` creates a vector store via `AgentsClient`
2. Uploads each `.md` file from the knowledge directory
3. Waits for vector store processing to complete
4. Creates/updates the agent with the vector store attached as `file_search` tool resource

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Embedding all KB content in system prompt | 8 articles × ~2KB each = ~16KB — too large for system prompt; vector search is more targeted |
| Azure AI Search index | Adds infrastructure; Foundry's built-in vector store is sufficient |
| Custom RAG in wrapper | Eliminated with the wrapper; Foundry's `file_search` is native and server-side |

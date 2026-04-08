# Research: Fabric Operations Agent → Power Automate → Azure Function Wrapper → Microsoft Foundry Agent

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

## Decision 2: Power Automate as Integration Bridge

**Decision**: Use a Power Automate flow as the bridge between the Fabric Operations Agent and the Azure Function Wrapper. The Operations Agent triggers a `PowerAutomateAction` custom action, which invokes a Power Automate flow. The flow calls the Azure Function Wrapper via HTTP POST.

**Rationale**:
- The Operations Agent's action mechanism supports `PowerAutomateAction` natively — this is the designed integration point for custom logic beyond Teams notifications.
- Power Automate provides built-in retry policies, error handling, run history logging, and conditional branching without custom code.
- The HTTP action in Power Automate calls the Azure Function Wrapper endpoint, passing alert parameters as a JSON payload.
- Power Automate can optionally log responses, post to Teams channels, create Planner tasks, or write to SharePoint — enabling downstream actions without additional code.

**Manual Step Required**: The Power Automate flow connection requires a one-time manual step: copy the Operations Agent's connection string from the Fabric portal and paste it into the flow's Fabric Activator trigger connector. This cannot be automated via REST API because Power Automate connections require interactive authentication consent.

**Flow Structure**:
```
Trigger: Fabric Activator (when Operations Agent fires action)
  → Parse JSON (extract EquipmentId, AnomalyType, Value, Threshold, Severity)
  → HTTP POST to Azure Function Wrapper (JSON payload + timestamp)
  → (Optional) Parse wrapper response (Foundry Agent analysis)
  → (Optional) Post summary to Teams channel
  → (Optional) Write incident to Lakehouse via Fabric API
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Direct HTTP from Operations Agent | Operations Agent doesn't support raw HTTP actions — only Power Automate or Fabric Activator actions |
| Logic Apps | More expensive and heavyweight than Power Automate for simple HTTP bridging |
| Event Grid → Azure Function | Adds unnecessary event infrastructure; Power Automate is the native integration |

---

## Decision 3: Azure Function Wrapper for Foundry Agent Invocation

**Decision**: Deploy an HTTP-triggered Azure Function that bridges Power Automate's synchronous HTTP call to the Foundry Agent's asynchronous conversation API. The wrapper handles the full stateful invoke loop AND implements the 3 tool handlers.

**Rationale**:
- **The core problem**: Power Automate's HTTP action is synchronous — it sends a request and waits for a response. But the Foundry Agent API (`azure-ai-projects` `AgentsClient`) is *asynchronous and stateful*: you create a thread, add a message, create a run, then poll until the run completes. During the run, the agent may request function calls (`requires_action` status), which the caller must execute and submit back before the run can continue.
- **Why Power Automate can't do this directly**: The Foundry Agent's invoke loop requires multiple sequential API calls with branching logic (poll → check status → if `requires_action` → execute tools → submit → poll again). Power Automate *could* model this with loops and conditions, but it would be fragile, hard to debug, and would expose Foundry API details in the flow definition.
- **Why the wrapper also hosts tool handlers**: When the Foundry Agent issues a function call (e.g., `query_ontology`), the *caller* must execute the tool and return results. The Azure Function is the ideal host because it already has `DefaultAzureCredential` access to the Fabric APIs (GQL, KQL). Putting tool handlers in the wrapper keeps all API credentials in one place.
- **Azure Functions v4 Python model**: Uses the `@app.route()` decorator pattern. Single HTTP trigger, ~60s timeout (plenty for the invoke loop).

**Invoke Loop Sequence** (inside the wrapper):
```
1. Create thread         → AgentsClient.threads.create()
2. Add user message      → AgentsClient.messages.create(thread_id, role="user", content=alert_json)
3. Create run            → AgentsClient.runs.create(thread_id, agent_id)
4. Poll run status       → AgentsClient.runs.get(thread_id, run_id)
   └─ If "requires_action":
      a. Extract tool_calls from run.required_action
      b. For each tool_call, dispatch to local handler:
         - "query_ontology"     → call GQL API
         - "query_telemetry"    → call KQL Management API
         - "get_equipment_context" → multi-hop GQL traversal
      c. Submit tool outputs   → AgentsClient.runs.submit_tool_outputs(thread_id, run_id, outputs)
      d. Continue polling
   └─ If "completed":
      e. Get final message     → AgentsClient.messages.list(thread_id)
      f. Return response to Power Automate
   └─ If "failed":
      g. Return error response
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Power Automate loops for invoke loop | Fragile, hard to debug, exposes Foundry API internals in flow definition |
| Azure Container App | Over-architected for a single HTTP endpoint; Azure Functions is simpler and cheaper |
| Power Automate calling Foundry directly | Foundry doesn't have a simple "send message, get response" HTTP API — requires the stateful thread/run pattern |
| Embedding tool handlers in Power Automate | Would require Power Automate premium HTTP connectors for GQL/KQL calls, and complex JSON parsing for multi-hop queries |

**Deployment approach**: `deploy/deploy_agent_wrapper.py` uses the `az functionapp` CLI to:
1. Create (or reuse) a resource group and Function App
2. Deploy the `agent_wrapper/` folder as the function code
3. Set application settings (Foundry endpoint, agent ID, ontology config, KQL endpoint)
4. Save the Function App URL to `config.json` under `agentWrapper.functionUrl`

---

## Decision 4: Foundry Prompt Agent with Function-Calling Tools

**Decision**: Deploy a Microsoft Foundry **prompt agent** with function-calling tools via the `azure-ai-projects` SDK. The agent receives alert context as a user message and uses tools (executed by the wrapper) to query the ontology and telemetry for multi-system analysis.

**Rationale**:
- A prompt agent is the simplest deployment model — no Docker container, ACR, or hosting infrastructure required.
- Function-calling enables the agent to request tool execution (query ontology via GQL, query KQL for telemetry) while the wrapper handles the tool execution and result submission.
- The `azure-ai-projects` SDK provides `AgentsClient` for creating agents with tool definitions.
- The system prompt embeds Saint-Gobain manufacturing context, ontology relationship model, and incident response procedures.
- Function-calling tools are defined as JSON schemas in `tools.json`, following the OpenAI function-calling format.

**Key difference from previous plan**: Previously, the Foundry Agent was assumed to be invoked directly by Power Automate via HTTP. Now it's clear that the Foundry Agent API requires a stateful conversation pattern, so the Azure Function Wrapper mediates the interaction. The agent definition itself is unchanged — only the invocation pattern changed.

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Hosted agent (Docker) | Requires ACR, container management — over-architected for this use case |
| OpenAI Assistants API directly | Bypasses Azure AI Foundry governance, logging, and project-level management |
| LangChain/Semantic Kernel in Function | Adds framework complexity; Foundry's native function-calling is sufficient |

---

## Decision 5: Tool Handler Implementation Strategy

**Decision**: Implement all 3 tool handlers (`query_ontology`, `query_telemetry`, `get_equipment_context`) as Python functions in `agent_wrapper/tool_handlers.py`, called by the wrapper when the Foundry Agent issues `requires_action` with tool calls.

**Rationale**:
- **`query_ontology`**: Calls the Fabric Ontology GQL API (`POST /workspaces/{wsId}/graphqlapis/{ontologyId}/graphql`). Uses `DefaultAzureCredential` for auth, same as existing `test_gql_query.py`.
- **`query_telemetry`**: Calls the KQL Management API (`POST https://{queryServiceUri}/v1/rest/query`). Uses `DefaultAzureCredential`, same auth pattern as existing KQL scripts.
- **`get_equipment_context`**: A multi-hop convenience function that chains multiple GQL queries: equipment → parent line → parent plant → sibling equipment → associated sensors. Returns a consolidated context object.

**Auth strategy**: The Azure Function uses `DefaultAzureCredential`, which resolves to the Function App's managed identity in production or `az login` credentials during local development. Same credential is used for both GQL and KQL calls.

**Error handling**: Each tool handler returns a JSON result. On failure, returns `{"error": "description"}` — the Foundry Agent is instructed to handle gracefully (degrade to available data, note missing context in its response).

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Tool handlers in a separate microservice | Adds an unnecessary layer; they're lightweight HTTP calls that fit naturally in the wrapper |
| Pre-computing context on alert receipt | Would make assumptions about what context the agent needs; function-calling lets the agent decide dynamically |
| MCP (Model Context Protocol) server | Adds infrastructure; overkill for 3 well-defined tool functions |

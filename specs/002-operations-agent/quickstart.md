# Quickstart: Fabric Operations Agent → Power Automate → Foundry Agent

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Prerequisites

1. **001-ontology-e2e deployed**: Workspace, Lakehouse, Eventhouse, KQL tables, ontology, semantic model, and Data Agent must all be operational.
2. **KQL telemetry data exists**: Either from `deploy/ingest_sample_telemetry.py` or the live simulator.
3. **Fabric Operations Agent (preview) enabled**: Fabric admin must enable the Operations Agent preview feature on the tenant, and Copilot/Azure OpenAI permissions must be granted.
4. **Azure AI Foundry project**: A Foundry project must exist in the same Azure tenant. You need the project endpoint URL.
5. **Model deployment**: A `gpt-4o` model (or equivalent) must be deployed in the Foundry project.
6. **Power Automate license**: Microsoft 365 license with Power Automate and the Fabric Activator connector.
7. **Fabric Operations Agent Teams app**: Installed for the recipient user.
8. **Python packages**: `azure-identity`, `azure-ai-projects` installed.
9. **Azure CLI authenticated**: `az login` with permissions to the Fabric workspace and Foundry project.

## Step 1: Configure config.json

Add the Operations Agent and Foundry Agent sections to `ontologies/SaintGobain/config.json`:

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
  },
  "foundryAgent": {
    "projectEndpoint": "https://<region>.api.azureml.ms/agents/v1.0/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.MachineLearningServices/workspaces/<project>",
    "agentId": null,
    "agentName": "SG-FoundryAgent",
    "model": "gpt-4o",
    "fabricConnectionId": null,
    "vectorStoreId": null
  }
}
```

Replace placeholders with your Azure AI Foundry project details.

## Step 2: Publish the Fabric Data Agent (⚠️ MANUAL STEP)

The existing Fabric Data Agent (`SG_ManufacturingAgent`) must be in **Published** state for the Foundry Agent to connect to it.

1. Open the Fabric portal → navigate to your workspace (`SG-Manufacturing-Ontology`)
2. Find the Data Agent item (`SG_ManufacturingAgent`)
3. Open it → click **Publish** in the toolbar
4. Confirm the publish action

**Why manual?** The Fabric REST API does not support the publish action programmatically.

## Step 3: Create Foundry-Fabric Connection (⚠️ MANUAL STEP)

Create a connection in the Foundry project that links to the Fabric Data Agent.

1. Go to [Azure AI Foundry](https://ai.azure.com) → open your project
2. Navigate to **Connected Resources** (or **Management Center → Connected Resources**)
3. Click **+ New connection** → select **Microsoft Fabric**
4. Authenticate and select:
   - Workspace: `SG-Manufacturing-Ontology`
   - Artifact: `SG_ManufacturingAgent` (the published Data Agent)
5. Save the connection
6. Copy the **connection ID** (GUID) and add it to `config.json` → `foundryAgent.fabricConnectionId`

**Why manual?** The Foundry-Fabric connection requires interactive OAuth consent that cannot be automated via REST API.

## Step 4: Deploy Foundry Agent

```bash
python deploy/deploy_foundry_agent.py
```

This:
1. Reads `config.json` for Foundry project endpoint, model, and Fabric connection ID
2. Creates a vector store and uploads 8 KB articles from `ontologies/SaintGobain/foundry-agent/knowledge/`
3. Waits for vector store file processing to complete
4. Creates (or updates) a prompt agent with:
   - Saint-Gobain manufacturing system prompt
   - `fabric_dataagent_preview` tool connected to the Fabric Data Agent
   - `file_search` tool with the KB articles vector store
5. Saves `foundryAgent.agentId` and `foundryAgent.vectorStoreId` to `config.json`

## Step 5: Deploy Operations Agent

```bash
python deploy/deploy_operations_agent.py
```

This:
1. Reads thresholds from `config.json` → `operationsAgent.thresholds`
2. Generates `Configurations.json` with goals, instructions, KQL data source, and Power Automate action
3. Creates (or updates) the Operations Agent Fabric item via REST API
4. Saves `operationsAgent.id` to `config.json`

## Step 6: Configure Power Automate Flow (⚠️ MANUAL STEP)

This step **cannot be fully automated** — it requires interactive setup in the Power Automate portal.

### 6a. Get the Operations Agent Connection String

1. Open the Fabric portal → navigate to your workspace
2. Find the Operations Agent item (`SG-OperationsAgent`)
3. Open the item → go to **Settings** → **Actions**
4. Copy the **connection string** for the Power Automate action

### 6b. Create the Power Automate Flow

1. Go to [make.powerautomate.com](https://make.powerautomate.com)
2. Create a new **Automated cloud flow**
3. Search for the **Fabric Activator** trigger connector
4. Paste the connection string from step 6a
5. The trigger will show the dynamic parameters: `EquipmentId`, `AnomalyType`, `Value`, `Threshold`, `Severity`

### 6c. Add the HTTP Action (Call Foundry Agent)

1. Add a new action: **HTTP** (or **HTTP with Azure AD** for managed auth)
2. Method: `POST`
3. URI: `{foundryAgent.projectEndpoint}/openai/v1/responses`
   (e.g., `https://eastus2.api.azureml.ms/agents/v1.0/subscriptions/.../openai/v1/responses`)
4. Authentication: Azure AD → Resource: `https://ml.azure.com` (or configure as "HTTP with Azure AD" connector)
5. Headers:
   - `Content-Type`: `application/json`
6. Body:
   ```json
   {
     "input": "Manufacturing alert received.\nEquipment: @{triggerOutputs()?['body/EquipmentId']}\nAnomaly: @{triggerOutputs()?['body/AnomalyType']}\nValue: @{triggerOutputs()?['body/Value']}\nThreshold: @{triggerOutputs()?['body/Threshold']}\nSeverity: @{triggerOutputs()?['body/Severity']}\nTimestamp: @{utcNow()}\n\nAnalyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions (immediate/short-term/long-term), and incident summary.",
     "agent_reference": {
       "name": "SG-FoundryAgent"
     },
     "tool_choice": "auto"
   }
   ```

### 6d. (Optional) Add Follow-Up Actions

#### Post to Teams

Add a "Post message in a chat or channel" action:
- Team: Select your operations team
- Channel: Select the alerts channel
- Message: Use `body('HTTP')['output'][0]['content'][0]['text']` to get the Foundry Agent's response

#### Log Incident to FACT_INCIDENTS Table

The Foundry Agent includes a structured JSON block in its response that can be parsed and written to the Lakehouse.

1. Add a **Parse JSON** action after the HTTP action:
   - Content: `body('HTTP')['output'][0]['content'][0]['text']`
   - Use "Generate from sample" with the Incident Record JSON schema

2. Add an **HTTP** action to call the Lakehouse SQL endpoint:
   - Method: `POST`
   - URI: `https://{your-lakehouse-sql-endpoint}/v1.0/myorg/{workspace-id}/lakehouses/{lakehouse-id}/query`
   - Authentication: Azure AD → Resource: `https://api.fabric.microsoft.com`
   - Body:
   ```json
   {
     "query": "INSERT INTO FACT_INCIDENTS (IncidentId, Timestamp, AnomalyType, Severity, EquipmentId, PlantId, LineId, TriggeringValue, Threshold, AgentAnalysis, RootCauseHypothesis, RecommendedActions, IncidentSummary, KBReferences, AdjustedSeverity) VALUES ('@{body('Parse_JSON')?['incidentId']}', '@{body('Parse_JSON')?['timestamp']}', '@{body('Parse_JSON')?['anomalyType']}', '@{body('Parse_JSON')?['severity']}', '@{body('Parse_JSON')?['equipmentId']}', '@{body('Parse_JSON')?['plantId']}', '@{body('Parse_JSON')?['lineId']}', @{body('Parse_JSON')?['triggeringValue']}, @{body('Parse_JSON')?['threshold']}, '@{body('Parse_JSON')?['agentAnalysis']}', '@{body('Parse_JSON')?['rootCauseHypothesis']}', '@{join(body('Parse_JSON')?['recommendedActions'], '; ')}', '@{body('Parse_JSON')?['incidentSummary']}', '@{join(body('Parse_JSON')?['kbReferences'], ', ')}', '@{body('Parse_JSON')?['adjustedSeverity']}')"
   }
   ```

**Note**: Before using this action, create the FACT_INCIDENTS table in the Lakehouse using the schema in `ontologies/SaintGobain/kql/create-incidents-table.sql`.

### 6e. Save and Test

1. Save the flow
2. Copy the Power Automate connection string back to `config.json` → `operationsAgent.powerAutomateConnectionString` (for documentation)
3. Test by running the flow manually with sample parameters

## Step 7: Deploy Full Stack (Orchestration)

If running everything together (Steps 4 + 5):

```powershell
.\deploy\Deploy-OperationsAgent.ps1 -OntologyPath "ontologies/SaintGobain"
```

This runs Steps 4 and 5 in order. Steps 2, 3, and 6 (manual) must be done separately.

## Step 8: Verify Deployment

```bash
# Check Operations Agent was created in workspace
python tests/test_operations_agent.py

# Test Foundry Agent directly via REST API (bypasses Ops Agent + Power Automate)
python tests/test_foundry_agent.py
```

## Step 9: Test End-to-End

Inject anomalous telemetry and verify the full pipeline:

```bash
python tests/test_e2e_pipeline.py
```

Expected chain of events:
1. Operations Agent detects temperature exceedance in next evaluation cycle
2. Operations Agent sends Teams notification to recipient
3. Operations Agent triggers Power Automate action with parameters
4. Power Automate flow calls Foundry REST API with alert context
5. Foundry Agent queries Data Agent for ontology/telemetry context (server-side)
6. Foundry Agent searches KB articles for resolution procedures (server-side)
7. Foundry Agent returns structured response to Power Automate
8. (If configured) Flow posts summary to Teams / logs incident

**Note**: End-to-end latency is dominated by the Operations Agent's evaluation cycle (1–5 minutes from data ingestion to action trigger). The Foundry Agent response adds ~10–30 seconds.

## Deployment Order Summary

| Step | Script/Action | Automated? | Depends On |
|------|--------------|------------|------------|
| 1 | Configure `config.json` | Manual | — |
| 2 | Publish Fabric Data Agent | Manual (portal) | 001 deployed |
| 3 | Create Foundry-Fabric connection | Manual (portal) | Step 2 |
| 4 | `deploy/deploy_foundry_agent.py` | ✅ Script | Steps 1, 3 |
| 5 | `deploy/deploy_operations_agent.py` | ✅ Script | Step 1 |
| 6 | Wire Power Automate flow | Manual (portal) | Steps 4, 5 |

## Individual Component Testing

```bash
# Test Foundry Agent directly (bypasses Ops Agent + Power Automate)
# Uses the Foundry REST API to invoke the agent with a sample alert
python tests/test_foundry_agent.py

# Test Operations Agent exists and is configured correctly
python tests/test_operations_agent.py

# Inject anomalous telemetry and verify full chain
python tests/test_e2e_pipeline.py
```

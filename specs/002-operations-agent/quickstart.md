# Quickstart: Fabric Operations Agent → Power Automate → Azure Function Wrapper → Foundry Agent

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Prerequisites

1. **001-ontology-e2e deployed**: Workspace, Lakehouse, Eventhouse, KQL tables, ontology, semantic model, and data agent must all be operational.
2. **KQL telemetry data exists**: Either from `deploy/ingest_sample_telemetry.py` or the live simulator.
3. **Fabric Operations Agent (preview) enabled**: Fabric admin must enable the Operations Agent preview feature on the tenant, and Copilot/Azure OpenAI permissions must be granted.
4. **Azure AI Foundry project**: A Foundry project must exist in the same Azure region. You need the project endpoint URL.
5. **Model deployment**: A `gpt-4o` model (or equivalent) must be deployed in the Foundry project.
6. **Azure subscription**: For the Azure Function App (can be the same subscription as Fabric capacity).
7. **Azure Functions Core Tools**: Installed locally for testing (`npm install -g azure-functions-core-tools@4`).
8. **Power Automate license**: Microsoft 365 license with Power Automate and the Fabric Activator connector.
9. **Fabric Operations Agent Teams app**: Installed for the recipient user.
10. **Python packages**: `azure-identity`, `azure-ai-projects`, `azure-functions` installed.
11. **Azure CLI authenticated**: `az login` with permissions to the Fabric workspace, Foundry project, and Azure subscription.

## Step 1: Configure config.json

Add the Operations Agent, Foundry Agent, and Agent Wrapper sections to `ontologies/SaintGobain/config.json`:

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
    "model": "gpt-4o"
  },
  "agentWrapper": {
    "functionUrl": null,
    "functionAppName": "sg-agent-wrapper",
    "resourceGroup": "<your-resource-group>"
  }
}
```

Replace placeholders with your Azure AI Foundry project details and Azure resource group name.

## Step 2: Deploy Foundry Agent

```bash
python deploy/deploy_foundry_agent.py --ontology-path ontologies/SaintGobain
```

This creates the Foundry prompt agent with:
- Saint-Gobain manufacturing system prompt
- Function-calling tools: `query_ontology`, `query_telemetry`, `get_equipment_context`
- Saves `foundryAgent.agentId` to `config.json`

**Must be deployed first** — the agent ID is needed by the wrapper.

## Step 3: Deploy Azure Function Wrapper

```bash
python deploy/deploy_agent_wrapper.py --ontology-path ontologies/SaintGobain
```

This:
1. Creates (or reuses) a Function App in Azure via `az functionapp create`
2. Configures application settings: Foundry endpoint, agent ID, workspace ID, ontology ID, KQL endpoint
3. Deploys the `agent_wrapper/` code to the Function App
4. Enables managed identity and assigns Fabric API permissions
5. Saves `agentWrapper.functionUrl` to `config.json`

**Local testing** (optional, before cloud deploy):
```bash
cd agent_wrapper
func start
# Then POST to http://localhost:7071/api/invoke with an AlertPayload JSON body
```

## Step 4: Deploy Operations Agent

```bash
python deploy/deploy_operations_agent.py --ontology-path ontologies/SaintGobain
```

This:
1. Reads thresholds from `config.json`
2. Generates `Configurations.json` with goals, instructions, KQL data source, and Power Automate action
3. Creates (or updates) the Operations Agent Fabric item via REST API
4. Saves `operationsAgent.id` to `config.json`

## Step 5: Configure Power Automate Flow (⚠️ MANUAL STEP)

This step **cannot be fully automated** — it requires interactive setup in the Power Automate portal.

### 5a. Get the Operations Agent Connection String

1. Open the Fabric portal → navigate to your workspace
2. Find the Operations Agent item (`SG-OperationsAgent`)
3. Open the item → go to **Settings** → **Actions**
4. Copy the **connection string** for the Power Automate action

### 5b. Create the Power Automate Flow

1. Go to [make.powerautomate.com](https://make.powerautomate.com)
2. Create a new **Automated cloud flow**
3. Search for the **Fabric Activator** trigger connector
4. Paste the connection string from step 5a
5. The trigger will show the dynamic parameters: `EquipmentId`, `AnomalyType`, `Value`, `Threshold`, `Severity`

### 5c. Add the HTTP Action (Call Azure Function Wrapper)

1. Add a new action: **HTTP**
2. Method: `POST`
3. URI: The wrapper Function URL from `config.json` → `agentWrapper.functionUrl` (e.g., `https://sg-agent-wrapper.azurewebsites.net/api/invoke`)
4. Headers:
   - `Content-Type`: `application/json`
   - `x-functions-key`: `<function-key>` (from Azure Function App → Keys)
5. Body:
   ```json
   {
     "EquipmentId": "@{triggerOutputs()?['body/EquipmentId']}",
     "AnomalyType": "@{triggerOutputs()?['body/AnomalyType']}",
     "Value": @{triggerOutputs()?['body/Value']},
     "Threshold": @{triggerOutputs()?['body/Threshold']},
     "Severity": "@{triggerOutputs()?['body/Severity']}",
     "Timestamp": "@{utcNow()}"
   }
   ```

### 5d. (Optional) Add Follow-Up Actions

- **Post to Teams**: Add a "Post message in a chat or channel" action with the wrapper's response (Foundry Agent analysis)
- **Log incident**: Add an HTTP action to write the incident to the Lakehouse `FACT_INCIDENTS` table via the Fabric Lakehouse API

### 5e. Save and Test

1. Save the flow
2. Copy the Power Automate connection string back to `config.json` → `operationsAgent.powerAutomateConnectionString` (for documentation)
3. Test by running the flow manually with sample parameters

## Step 6: Deploy Full Stack (Orchestration)

If running everything together:

```powershell
.\deploy\Deploy-OperationsAgent.ps1 -OntologyPath "ontologies/SaintGobain"
```

This runs Steps 2, 3, and 4 in order. Step 5 (Power Automate) must still be done manually.

## Step 7: Verify Deployment

```bash
# Check Operations Agent was created in workspace
python tests/test_operations_agent.py

# Test Azure Function Wrapper with a sample alert
python tests/test_agent_wrapper.py

# Test Foundry Agent directly (bypasses wrapper)
python tests/test_foundry_agent.py
```

## Step 8: Test End-to-End

Inject anomalous telemetry and verify the full pipeline:

```bash
python tests/test_e2e_pipeline.py
```

Expected chain of events:
1. Operations Agent detects temperature exceedance in next evaluation cycle
2. Operations Agent sends Teams notification to recipient
3. Operations Agent triggers Power Automate action with parameters
4. Power Automate flow calls Azure Function Wrapper via HTTP POST
5. Wrapper creates Foundry Agent thread, adds alert as message, creates run
6. Wrapper polls run — Foundry Agent requests tool calls → wrapper executes tools (GQL, KQL)
7. Wrapper submits tool results, polls until completion
8. Wrapper returns structured response to Power Automate
9. (If configured) Flow logs incident to FACT_INCIDENTS table

**Note**: End-to-end latency is dominated by the Operations Agent's evaluation cycle (1–5 minutes from data ingestion to action trigger). The wrapper + Foundry Agent response adds ~10–30 seconds.

## Individual Component Testing

```bash
# Test wrapper directly (bypasses Operations Agent + Power Automate)
curl -X POST https://sg-agent-wrapper.azurewebsites.net/api/invoke \
  -H "Content-Type: application/json" \
  -H "x-functions-key: <key>" \
  -d '{"EquipmentId":"SG-EQ-003","AnomalyType":"temperature_exceedance","Value":1180,"Threshold":1100,"Severity":"critical","Timestamp":"2026-04-08T14:30:00Z"}'

# Test Foundry Agent directly (bypasses all layers)
python tests/test_foundry_agent.py --alert '{"EquipmentId":"SG-EQ-003","AnomalyType":"temperature_exceedance","Value":1180,"Threshold":1100,"Severity":"critical"}'

# Show Operations Agent definition
python tests/test_operations_agent.py --show-definition
```

## Configuration Tuning

### Adjust thresholds
Edit `config.json` `operationsAgent.thresholds` and re-deploy:
```bash
python deploy/deploy_operations_agent.py --ontology-path ontologies/SaintGobain
```

### Pause monitoring
Set `operationsAgent.shouldRun` to `false` in `config.json` and re-deploy.

### Change Foundry Agent model
Edit `config.json` `foundryAgent.model` and re-deploy:
```bash
python deploy/deploy_foundry_agent.py --ontology-path ontologies/SaintGobain
```

### Update wrapper settings
After changing config, re-deploy the wrapper to update application settings:
```bash
python deploy/deploy_agent_wrapper.py --ontology-path ontologies/SaintGobain
```

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Operations Agent not triggering | Verify `shouldRun: true` in definition. Check if Fabric capacity is running. Verify KQL data exists with anomalous values. |
| Power Automate flow not running | Check flow run history at make.powerautomate.com. Verify connection string is valid. |
| Wrapper returns 500 | Check Azure Function logs (`az functionapp log tail`). Verify managed identity has Fabric API access. |
| Wrapper returns timeout | Foundry Agent may be slow — increase `functionTimeout` in `host.json`. Check Foundry project quota. |
| Foundry Agent returns generic response | Check tool handlers are executing correctly. Verify GQL and KQL endpoints are reachable from the Function App. |
| No Teams notifications | Verify `recipientUserId` is set. Verify Fabric Operations Agent Teams app is installed for the user. |
| `query_ontology` tool fails | Check `FABRIC_ONTOLOGY_ID` app setting. Verify managed identity can call GQL API. |
| `query_telemetry` tool fails | Check `KQL_QUERY_URI` app setting. Verify managed identity has KQL database access. |

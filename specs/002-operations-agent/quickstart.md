# Quickstart: Fabric Operations Agent → Power Automate → Foundry Agent

**Feature**: `002-operations-agent` | **Date**: 2026-04-08 | **Updated**: 2026-04-10  
**Status**: ✅ Demo-Validated (E2E pipeline tested 2026-04-10)

> **⚠️ CRITICAL WARNING**: After the Operations Agent is configured in the portal (playbook generated, action connected, recipient set, agent started), **DO NOT** re-run `deploy/deploy_operations_agent.py`. The API `updateDefinition` call **wipes the playbook, action connection, recipient, and shouldRun state**. Use the script only for initial creation; all subsequent updates must be done in the Fabric portal.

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

## Step 5: Deploy Operations Agent (⚠️ INITIAL CREATION ONLY)

```bash
python deploy/deploy_operations_agent.py
```

> **⚠️ WARNING**: Use this script **only for initial creation**. Re-running it after portal setup **wipes the playbook, action connection, recipient, and shouldRun state**. After initial deployment, configure and update the Operations Agent exclusively through the Fabric portal.

This:
1. Reads thresholds from `config.json` → `operationsAgent.thresholds`
2. Generates `Configurations.json` with goals, instructions, KQL data source, and Power Automate action
3. Creates (or updates) the Operations Agent Fabric item via REST API
4. Saves `operationsAgent.id` to `config.json`
## Step 5b: Configure Operations Agent in Portal (⚠️ MANDATORY MANUAL STEP)

After the script creates the Operations Agent item, you **must** configure it in the Fabric portal:

1. Open the Fabric Portal → navigate to your workspace (`SG-Manufacturing-Ontology`)
2. Find the Operations Agent item (`SG-OperationsAgent`)
3. Open it → review/edit the monitoring instructions (already populated by the script)
4. Click **"Generate Playbook"** → the agent should produce 4 rules:
   - Sensor Temperature
   - Equipment Fault
   - Production Line OEE
   - Maintenance Status
5. **Verify Action Parameters**: Go to **Actions** → open the action definition and confirm these 5 parameters are defined:
   | Parameter | Type | Description |
   |-----------|------|-------------|
   | `EquipmentId` | string | The sensor or equipment ID that triggered the alert |
   | `AnomalyType` | string | Type of anomaly detected (e.g., temperature_exceedance, equipment_fault) |
   | `Value` | string | The measured value that breached the threshold |
   | `Threshold` | string | The configured threshold value |
   | `Severity` | string | Alert severity: low, medium, high, or critical |
   
   If any parameters are missing, add them manually in the action definition. The instructions must explicitly map KQL columns to these parameters (e.g., "EquipmentId set to the SensorId column value, Value set to the Value column value"). Without explicit mapping the playbook sends empty values.
6. Connect the Power Automate flow to the action (see Step 6)
7. Set the **recipient** email address for Teams notifications
8. Click **Start** to activate the agent

**Verification**: Run `python tests/quick_check.py` — should show:
- Agent state: Active
- shouldRun: True
- Playbook rules: 4
- Action: connected
## Step 6: Configure Power Automate Flow (⚠️ MANUAL STEP)

This step **cannot be fully automated** — it requires interactive setup in the Power Automate portal.

The flow architecture (5 steps):

```
┌─────────────────────────────────────┐
│ 1. When an activator rule is        │   ← Fabric Activator trigger
│    triggered                        │     (receives 5 parameters from
│    (EquipmentId, AnomalyType,       │      Operations Agent action)
│     Value, Threshold, Severity)     │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 2. Invoke Agent                     │   ← Calls the Foundry Agent
│    (SG-FoundryAgent)                │     (passes alert context as input)
│    Input: alert parameters from     │
│    trigger formatted as prompt      │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 3. AgentOutput                      │   ← Initialize variable to capture
│    (Initialize variable)            │     the agent's response text
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 4. Apply to each                    │   ← Loop over agent output items
│    └─ Condition                     │     Check if output is non-empty
│       ├─ True:                      │
│       │  └─ Send an email (V2)      │   ← Send analysis via Outlook
│       └─ False:                     │
│          (no action)                │
└─────────────────────────────────────┘
```

### 6a. Get the Operations Agent Connection String

1. Open the Fabric portal → navigate to your workspace
2. Find the Operations Agent item (`SG-OperationsAgent`)
3. Open the item → go to **Settings** → **Actions**
4. Copy the **connection string** for the Power Automate action

### 6b. Create the Flow — Trigger

1. Go to [make.powerautomate.com](https://make.powerautomate.com)
2. Create a new **Automated cloud flow**
3. Search for the trigger: **"When an activator rule is triggered"** (Fabric Activator connector)
4. Paste the connection string from step 6a
5. The trigger will surface the 5 dynamic parameters from the Operations Agent action:
   - `EquipmentId` (string)
   - `AnomalyType` (string)
   - `Value` (string)
   - `Threshold` (string)
   - `Severity` (string)

### 6c. Add "Invoke Agent" Action

This uses the native **AI Foundry Agent** connector — no raw HTTP POST needed.

1. Add a new action → search for **"Invoke Agent"** (Azure AI Foundry connector)
2. Configure the connection to your AI Foundry project:
   - Project endpoint: the value from `config.json` → `foundryAgent.projectEndpoint`
   - Authentication: use your Azure AD credential
3. Select the agent: **`SG-FoundryAgent`**
4. Set the **Input** field — format the trigger parameters into a natural-language prompt:
   ```
   Manufacturing alert received.
   Equipment: @{triggerBody()?['inputFields']?['EquipmentId']}
   Anomaly: @{triggerBody()?['inputFields']?['AnomalyType']}
   Value: @{triggerBody()?['inputFields']?['Value']}
   Threshold: @{triggerBody()?['inputFields']?['Threshold']}
   Severity: @{triggerBody()?['inputFields']?['Severity']}
   Timestamp: @{utcNow()}

   Analyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions (immediate/short-term/long-term), and incident summary.
   ```

### 6d. Capture Agent Output

1. Add an **"Initialize variable"** action named `AgentOutput` (type: String)
2. Set its value to the output from the Invoke Agent step

### 6e. Process Output and Send Email

1. Add an **"Apply to each"** loop over the agent output items
2. Inside the loop, add a **"Condition"** to check the output is non-empty
3. In the **True** branch, add a **"Send an email (V2)"** action (Office 365 Outlook connector):
   - **To**: your operations team email (e.g., the same recipient as the Operations Agent Teams notification)
   - **Subject**: `🚨 Manufacturing Alert: @{triggerBody()?['inputFields']?['AnomalyType']} on @{triggerBody()?['inputFields']?['EquipmentId']}`
   - **Body**: Include the Foundry Agent's analysis from the `AgentOutput` variable. This contains the full structured response with equipment hierarchy, root cause hypothesis, corrective actions, and KB references.
4. Leave the **False** branch empty (0 Actions)

### 6f. (Optional) Additional Follow-Up Actions

#### Post to Teams Channel

Add a "Post message in a chat or channel" action after the email:
- Team: Select your operations team
- Channel: Select the alerts channel
- Message: Use the `AgentOutput` variable content

#### Log Incident to FACT_INCIDENTS Table

The Foundry Agent includes a structured JSON block in its response that can be parsed and written to the Lakehouse.

1. Add a **Parse JSON** action after the Invoke Agent step
2. Add an **HTTP** action to call the Lakehouse SQL endpoint

**Note**: Before using this action, create the FACT_INCIDENTS table in the Lakehouse using the schema in `ontologies/SaintGobain/kql/create-incidents-table.sql`.

### 6g. Save and Test

1. Save the flow
2. Copy the Power Automate connection string back to `config.json` → `operationsAgent.powerAutomateConnectionString` (for documentation)
3. **Go back to the Operations Agent in Fabric portal** → Actions → connect this flow to the action
4. Test by injecting anomalous data (see Step 9)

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
# Quick state check — verify agent is Active with 4 rules and connected action
python tests/quick_check.py

# Inject anomalies across all 4 rule types using real ontology IDs
python tests/inject_anomalies.py
```

Or inject manually with specific sensors/equipment:

```bash
# Inject 6 anomalies covering all 4 Operations Agent rules
python -c "
import json, urllib.request
from datetime import datetime, timezone
from azure.identity import DefaultAzureCredential

config = json.load(open('ontologies/SaintGobain/config.json'))
query_uri = config['kqlDatabase']['queryServiceUri']
db_name = config['kqlDatabase']['name']
credential = DefaultAzureCredential()
token = credential.get_token('https://api.kusto.windows.net/.default').token

def ingest(kql):
    body = json.dumps({'db': db_name, 'csl': kql}).encode('utf-8')
    req = urllib.request.Request(f'{query_uri}/v1/rest/mgmt', data=body,
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req) as resp:
        return 'OK' if resp.status == 200 else 'FAIL'

now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

# Sensor Temperature: SG-SN-015 Autoclave Temperature = 1250 C (threshold 1100) ✓ RECOMMENDED
print('[1] SG-SN-015 Autoclave Temp =', ingest(f'.ingest inline into table SensorTelemetry <|\nSG-SN-015,{now},1250,Celsius,Good'))
# Equipment Fault: SG-EQ-004 Magnetron Sputter Coater
print('[2] SG-EQ-004 Fault =', ingest(f'.ingest inline into table EquipmentStatus <|\nSG-EQ-004,{now},Fault,8520.5,45230'))
# Low OEE: SG-LN-001 Float Line 1 at 48%
print('[3] SG-LN-001 OEE 48% =', ingest(f'.ingest inline into table ProductionMetrics <|\nSG-LN-001,{now},320,4.2,48.0'))
# Maintenance: SG-EQ-008 Autoclave Unit
print('[4] SG-EQ-008 Maint =', ingest(f'.ingest inline into table EquipmentStatus <|\nSG-EQ-008,{now},Maintenance,16900.0,98450'))
"
```

**Valid ontology IDs for testing** (see `ontologies/SaintGobain/data/sensors.csv` and `equipment.csv`):

| Type | ID Range | Key Examples |
|------|----------|-------------|
| Sensors | SG-SN-001 to SG-SN-020 | **SG-SN-015 (Autoclave Temp) ✓ recommended**, SG-SN-014 (Autoclave Pressure) |
| Equipment | SG-EQ-001 to SG-EQ-018 | SG-EQ-001 (Float Bath), SG-EQ-004 (Sputter Coater), SG-EQ-008 (Autoclave) |
| Lines | SG-LN-001 to SG-LN-012 | SG-LN-001 (Float Line 1), SG-LN-002 (Coating Line) |

> **Note**: Use **SG-SN-015** (Autoclave Temperature) for temperature tests — it is confirmed to resolve correctly via the Fabric Data Agent. Other sensors (SG-SN-001, SG-SN-003, SG-SN-005) may have hierarchy resolution issues.

Expected chain of events:
1. Operations Agent detects anomaly (e.g., temperature exceedance) in next evaluation cycle (1-5 min)
2. Operations Agent sends Teams notification to recipient via Fabric Operations Agent Teams app
3. Operations Agent triggers Power Automate action with 5 parameters (EquipmentId, AnomalyType, Value, Threshold, Severity)
4. Power Automate trigger fires → **Invoke Agent** calls the Foundry Agent (`SG-FoundryAgent`) with formatted alert context
5. Foundry Agent queries **Fabric Data Agent** for ontology hierarchy (Sensor → Equipment → Line → Plant) via `fabric_dataagent_preview` tool
6. Foundry Agent searches **KB articles** for resolution procedures via `file_search` tool
7. Foundry Agent returns structured analysis (equipment hierarchy, root cause, corrective actions, KB references)
8. Power Automate captures output in `AgentOutput` variable → loops over output → sends email with analysis

**Note**: End-to-end latency is dominated by the Operations Agent's evaluation cycle (1–5 minutes from data ingestion to action trigger). The Foundry Agent response adds ~10–30 seconds.

## Deployment Order Summary

| Step | Script/Action | Automated? | Depends On |
|------|--------------|------------|------------|
| 1 | Configure `config.json` | Manual | — |
| 2 | Publish Fabric Data Agent | Manual (portal) | 001 deployed |
| 3 | Create Foundry-Fabric connection | Manual (portal) | Step 2 |
| 4 | `deploy/deploy_foundry_agent.py` | ✅ Script | Steps 1, 3 |
| 5 | `deploy/deploy_operations_agent.py` | ✅ Script (initial only!) | Step 1 |
| 5b | Configure Ops Agent in portal (playbook, action params, recipient, start) | Manual (portal) | Step 5 |
| 6 | Create Power Automate flow (trigger + Invoke Agent + email) | Manual (portal) | Steps 4, 5b |
| 6→5b | Connect flow back to Ops Agent action | Manual (portal) | Step 6 |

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

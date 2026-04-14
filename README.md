# Microsoft Fabric RTI Ontology Accelerator

A production-ready accelerator for deploying **Microsoft Fabric Real-Time Intelligence Ontologies** with Data Agents, KQL telemetry, and Power BI semantic models.

![Fabric RTI](https://img.shields.io/badge/Microsoft%20Fabric-RTI%20Ontology-blue)
![PowerShell](https://img.shields.io/badge/PowerShell-7%2B-blue)
![Python](https://img.shields.io/badge/Python-3.11%2B-green)

## 🎯 What This Accelerator Does

This accelerator deploys a complete **Digital Twin** solution on Microsoft Fabric:

| Component | Description |
|-----------|-------------|
| **Ontology V1** | 6 entity types (Plant, Line, Equipment, Sensor, Product, WorkOrder) with relationships and data bindings |
| **Ontology V2** | 11 entity types (+Customer, SalesOrder, SalesOrderLine, Shipment, Truck) with cross-domain bridges |
| **Lakehouse** | 14 Delta tables (9 manufacturing + 5 sales/logistics) |
| **Eventhouse** | 5 KQL tables for real-time telemetry (sensors, equipment, production, alerts, truck GPS) |
| **Semantic Model** | DirectLake star schema with 15 relationships and 15 DAX measures |
| **Data Agent V2** | AI-powered NL queries across manufacturing + sales ontology |
| **Operations Agent V2** | Anomaly detection → business impact assessment via Foundry Agent |
| **Foundry Agent V2** | AI analysis with Data Agent tool + 10 KB articles (inc. supply chain + customer escalation) |
| **Truck Simulator** | GPS telemetry for 6 trucks on 5 European routes |

**Included Sample Domain**: Saint-Gobain Manufacturing (Glass & Building Materials)

## 📦 Features Overview

This accelerator is organized into 4 incremental features, each with its own spec-kit (spec, plan, tasks, quickstart):

| # | Feature | Description | Status | Spec |
|---|---------|-------------|--------|------|
| **001** | [Ontology E2E](#-option-1-deploy-existing-ontology-script-based) | Foundational deployment: workspace, lakehouse (9 tables), eventhouse (4 KQL tables), ontology (6 entities), semantic model, data agent | ✅ Deployed | [specs/001-ontology-e2e/](specs/001-ontology-e2e/) |
| **002** | [Operations Agent](#-operations-agent-feature-002--three-tier-agentic-pipeline) | Three-tier pipeline: Ops Agent → Power Automate → Foundry Agent (8 KB articles) for anomaly analysis | ✅ Deployed | [specs/002-operations-agent/](specs/002-operations-agent/) |
| **003** | RTI Dashboard + Simulator | KQL Dashboard (4 panels) + continuous telemetry simulator with anomaly injection | ✅ Deployed | [specs/003-rti-dashboard-simulator/](specs/003-rti-dashboard-simulator/) |
| **004** | [Sales & Logistics V2](#-sales--logistics-domain-extension-feature-004--cross-domain-business-impact) | +5 entity types, +6 relationships, cross-domain bridges, truck GPS, business impact assessment | ✅ Core deployed | [specs/004-sales-domain-logistics/](specs/004-sales-domain-logistics/) |

### Dependency Graph

![Dependency Graph](docs/diagrams/dependency-graph.png)

## 🏗️ Architecture

![E2E Architecture](specs/004-sales-domain-logistics/e2e-diagram.png)

> Source: [e2e-diagram.drawio](specs/004-sales-domain-logistics/e2e-diagram.drawio) — open in [draw.io](https://app.diagrams.net) to edit

---

## 📋 Prerequisites

- **PowerShell 7+**: `winget install Microsoft.PowerShell`
- **Python 3.11+**: `winget install Python.Python.3.11`
- **Azure CLI**: `winget install Microsoft.AzureCLI`
- **Fabric Capacity**: Access to a Microsoft Fabric capacity (F-SKU or P-SKU)
- **VS Code with Copilot** (for spec-kit workflow): GitHub Copilot extension installed

---

## 🚀 Option 1: Deploy Existing Ontology (Script-Based)

The fastest way to deploy the complete Saint-Gobain Manufacturing Ontology.

### Step 1: Configure Your Environment

```powershell
# Clone the repository
git clone https://github.com/YOUR-ORG/Fabric-Ontology-Manufacturing-and-Sales-Demo-End-2-End.git
cd Fabric-Ontology-Manufacturing-and-Sales-Demo-End-2-End

# Login to Azure
az login

# Update capacity name in config (if different from 'msfabric001')
$config = Get-Content ontologies/SaintGobain/config.json | ConvertFrom-Json
$config.capacity.name = "your-capacity-name"
$config | ConvertTo-Json -Depth 10 | Set-Content ontologies/SaintGobain/config.json
```

### Step 2: Deploy Everything

```powershell
# Deploy all components (infrastructure → data → KQL → ontology)
.\Deploy-Ontology.ps1
```

Or deploy step-by-step:

```powershell
# Step 1: Infrastructure (workspace, lakehouse, eventhouse)
.\Deploy-Ontology.ps1 -StepInfrastructure

# Step 2: Load sample master data into Lakehouse
.\Deploy-Ontology.ps1 -StepData

# Step 3: Create KQL telemetry tables
.\Deploy-Ontology.ps1 -StepKqlTables

# Step 4: Deploy ontology model
.\Deploy-Ontology.ps1 -StepOntology

# Step 5: Deploy semantic model (optional — for Power BI dashboards)
.\Deploy-Ontology.ps1 -StepSemanticModel

# Step 6: Ingest sample telemetry into KQL (24h of data)
python deploy/ingest_sample_telemetry.py

# Step 7: Deploy Data Agent (ontology-only source with AI instructions)
python deploy/deploy_data_agent.py
```

### Step 3: Test the Deployment

Open the **Data Agent** in Fabric Portal and ask:

```
"Which production lines does the Aachen plant have?"

"For each plant, show any equipment that ever had a downtime greater than 150 minutes."

"For each plant, show any sensors on its equipment that ever recorded a temperature above 1100 degrees."

"How many pieces of equipment does each plant have?"

"List all sensors attached to the Float Bath equipment."
```

Or validate programmatically:

```powershell
# Inspect the deployed agent definition
python tools/inspect_agent.py

# Verify KQL data is clean (no embedded quotes)
python tools/check_timestamps.py

# Run full deployment validation
python tools/validate_deployment.py
```

---

## 🤖 Operations Agent (Feature 002) — Three-Tier Agentic Pipeline

An intelligent monitoring pipeline that detects anomalies in KQL telemetry and triggers AI-powered analysis via a Foundry Agent.

**Status**: ✅ Deployed & Demo-Validated (2026-04-10)

### Architecture

![Operations Agent Pipeline](docs/diagrams/ops-agent-pipeline.png)

| Tier | Component | Purpose |
|------|-----------|---------|
| 1 | **Fabric Operations Agent** | Monitors KQL tables, detects 4 anomaly types via auto-generated playbook, triggers actions with 5 parameters |
| 2 | **Power Automate** | Fabric Activator trigger → **Invoke Agent** (Foundry connector) → AgentOutput → Condition → Send email |
| 3 | **Foundry Agent** | AI analysis with Data Agent (ontology hierarchy) + file_search (KB articles) |

### Anomaly Types Detected (4 Playbook Rules)

| Rule | KQL Table | Condition | Example |
|------|-----------|-----------|---------|
| Sensor Temperature | SensorTelemetry | Value > threshold | SG-SN-001 Bath Temp > 1120°C |
| Equipment Fault | EquipmentStatus | Status = Fault | SG-EQ-004 Magnetron Sputter Coater |
| Production Line OEE | ProductionMetrics | OEE < 75% | SG-LN-001 Float Line 1 at 48% |
| Maintenance Status | EquipmentStatus | Status = Maintenance | SG-EQ-008 Autoclave Unit |

### Deploy Operations Agent (Full E2E)

**Prerequisite**: Complete 001-ontology-e2e deployment first (Data Agent must be published).

#### Step 1: Configure config.json

Ensure `ontologies/SaintGobain/config.json` has `operationsAgent` and `foundryAgent` sections. See [quickstart.md](specs/002-operations-agent/quickstart.md) Step 1.

#### Step 2: Publish Fabric Data Agent (⚠️ MANUAL)

Open Fabric Portal → workspace → Data Agent (`SG_ManufacturingAgent`) → click **Publish**.

#### Step 3: Create Foundry-Fabric Connection (⚠️ MANUAL)

Go to [Azure AI Foundry](https://ai.azure.com) → project → Connected Resources → + New connection → Microsoft Fabric → select workspace + Data Agent. Copy connection ID to `config.json` → `foundryAgent.fabricConnectionId`.

#### Step 4: Deploy Foundry Agent (script)

```bash
python deploy/deploy_foundry_agent.py
```

Creates the Foundry prompt agent with `fabric_dataagent_preview` tool + `file_search` tool (8 KB articles vector store).

#### Step 5: Deploy Operations Agent (script — INITIAL ONLY)

```bash
python deploy/deploy_operations_agent.py
```

> **⚠️ CRITICAL**: Use this script only for **initial creation**. The API `updateDefinition` call **wipes the playbook, action connection, recipient, and shouldRun state**. After initial deploy, all updates must be done in the Fabric portal.

#### Step 6: Configure Operations Agent in Portal (⚠️ MANUAL)

After the script creates the item:

1. Open the Operations Agent in Fabric Portal
2. Review/paste the monitoring instructions
3. Click **"Generate Playbook"** — should produce 4 rules
4. **Verify Action Parameters**: Go to **Actions** and confirm these 5 parameters are defined:
   - `EquipmentId` (string) — the sensor or equipment ID triggering the alert
   - `AnomalyType` (string) — type of anomaly (e.g., temperature_exceedance)
   - `Value` (string) — measured value that breached threshold
   - `Threshold` (string) — configured threshold value
   - `Severity` (string) — alert severity level
   
   If parameters are missing, add them. The instructions must explicitly map KQL columns to parameters (e.g., "EquipmentId set to the SensorId column value") — without this, the playbook sends empty values.
5. Connect the Power Automate flow (see Step 7)
6. Set the **recipient** email for Teams notifications
7. Click **Start** to activate the agent

#### Step 7: Configure Power Automate Flow (⚠️ MANUAL)

See [quickstart.md](specs/002-operations-agent/quickstart.md) Step 6 for detailed instructions.

The actual flow uses the native **Invoke Agent** connector (not a raw HTTP POST):

```
When an activator rule is triggered     ← Fabric Activator trigger (5 params)
  ↓
Invoke Agent (SG-FoundryAgent)          ← AI Foundry connector (formats alert as prompt)
  ↓
AgentOutput (variable)                  ← Capture agent response
  ↓
Apply to each → Condition               ← Loop over output items
  ↓ True
  Send an email (V2)                    ← Email analysis to operations team
```

1. Create flow with **"When an activator rule is triggered"** trigger (Fabric Activator)
2. Add **"Invoke Agent"** action (Azure AI Foundry connector) → select `SG-FoundryAgent`
3. Format the input using `triggerBody()?['inputFields']?['EquipmentId']` etc.
4. Add **"Initialize variable"** `AgentOutput` to capture response
5. Add **"Apply to each"** → **Condition** (check non-empty) → **Send email (V2)** in True branch
6. Save the flow → go back to Operations Agent portal → connect this flow to the action
7. Test

#### Step 8: Test End-to-End

```bash
# Verify Operations Agent is active with playbook rules
python tests/quick_check.py

# Inject anomalies across all 4 rule types using real ontology IDs
python tests/inject_anomalies.py

# Wait 1-5 minutes, then check:
# ✅ Teams notification from Operations Agent
# ✅ Power Automate flow run history (make.powerautomate.com)
# ✅ Foundry Agent trace (AI Foundry portal → Tracing)
```

**Alternative: Inject specific anomalies manually via Python:**

```python
# Inline injection example (run from repo root)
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
        return resp.status == 200

now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

# Sensor temperature exceedance (Bath Temp on Float Bath, max=1120)
ingest(f'.ingest inline into table SensorTelemetry <|\nSG-SN-001,{now},1250,Celsius,Good')

# Equipment fault (Magnetron Sputter Coater)
ingest(f'.ingest inline into table EquipmentStatus <|\nSG-EQ-004,{now},Fault,8520.5,45230')

# Low OEE (Float Line 1, threshold=75%)
ingest(f'.ingest inline into table ProductionMetrics <|\nSG-LN-001,{now},320,4.2,48.0')

# Equipment in maintenance (Autoclave Unit)
ingest(f'.ingest inline into table EquipmentStatus <|\nSG-EQ-008,{now},Maintenance,16900.0,98450')
"
```

**Valid Ontology IDs for Testing:**

| Type | ID Range | Examples |
|------|----------|---------|
| Sensors | SG-SN-001 to SG-SN-020 | **SG-SN-015 (Autoclave Temp) ✓ recommended**, SG-SN-014 (Autoclave Pressure) |
| Equipment | SG-EQ-001 to SG-EQ-018 | SG-EQ-001 (Float Bath), SG-EQ-004 (Sputter Coater), SG-EQ-008 (Autoclave) |
| Lines | SG-LN-001 to SG-LN-012 | SG-LN-001 (Float Line 1), SG-LN-002 (Coating Line) |

> **Note**: Use **SG-SN-015** (Autoclave Temperature) for temperature tests — it is confirmed to resolve correctly via the Fabric Data Agent. Other sensors (SG-SN-001, SG-SN-003, SG-SN-005) may have hierarchy resolution issues.

See `ontologies/SaintGobain/data/sensors.csv` and `equipment.csv` for the full list with thresholds.

---

## 🚛 Sales & Logistics Domain Extension (Feature 004) — Cross-Domain Business Impact

Extends the manufacturing ontology with **sales, customers, shipments, and fleet tracking** to demonstrate automated business impact assessment when manufacturing anomalies occur.

**Status**: ✅ Deployed & E2E Demo-Validated (2026-04-14)

### What V2 Adds

| Component | V1 (Manufacturing) | V2 (+ Sales & Logistics) |
|-----------|--------------------|-----------------------|
| Entity Types | 6 (Plant, Line, Equipment, Sensor, Product, WorkOrder) | **11** (+Customer, SalesOrder, SalesOrderLine, Shipment, Truck) |
| Relationships | 5 | **11** (+Places, Contains, For_Product, Shipped_Via, Departs_From, Carried_By) |
| Cross-Domain Bridges | 0 | **2** (SalesOrderLine→Product, Shipment→Plant) |
| Lakehouse Tables | 9 | **14** (+DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT) |
| KQL Tables | 4 | **5** (+TruckTelemetry with GPS streaming) |
| KB Articles | 8 | **10** (+KB-009 Supply Chain Impact, KB-010 Customer Escalation) |

### E2E Demo Flow

![E2E Demo Flow](docs/diagrams/e2e-demo-flow.png)

### Deploy V2 (Step by Step)

**Prerequisite**: Complete V1 deployment (001-ontology-e2e + 002-operations-agent) first.

#### Step 1: Ingest Sales Data

```bash
python deploy/ingest_sales_data.py
# Creates 5 Lakehouse tables + TruckTelemetry KQL table
```

#### Step 2: Deploy V2 Ontology

```bash
# Note: The ontology deploy is complex due to Fabric ID remapping.
# Use the incremental approach via tools/complete_v2_ontology.py
# and tools/complete_v2_ctx.py for cross-domain relationships.
# See specs/004-sales-domain-logistics/plan.md for details.
```

#### Step 3: Deploy Data Agent V2

```bash
python deploy/deploy_data_agent_v2.py
# Then publish manually in Fabric portal: open SG_ManufacturingAgent_V2 → Publish
```

#### Step 4: Deploy Foundry Agent V2

```bash
azd auth login  # Foundry needs azd auth
python deploy/deploy_foundry_agent_v2.py
# Then in Foundry portal: connect Fabric Data Agent tool (Connected Resources → Microsoft Fabric)
```

#### Step 5: Deploy Operations Agent V2

```bash
python deploy/deploy_operations_agent_v2.py
# Then in Fabric portal:
# 1. Open SG-OperationsAgent-V2
# 2. Paste V1-style instructions (with "Trigger Foundry Agent V2" action name)
# 3. Add 6 parameters: EquipmentId, AnomalyType, Value, Threshold, Severity, PlantContext
# 4. Generate playbook → Start
```

#### Step 6: Configure Power Automate Flow V2 (⚠️ MANUAL)

Create flow with:
- **Trigger**: "When an activator rule is triggered" → connection string from V2 Operations Agent
- **Invoke Agent**: SG-FoundryAgent-V2 with this prompt:

```
concat('MANUFACTURING ALERT — BUSINESS IMPACT ASSESSMENT REQUIRED.
Equipment: ', triggerBody()?['inputFields']?['EquipmentId'], '
Anomaly: ', triggerBody()?['inputFields']?['AnomalyType'], '
Value: ', triggerBody()?['inputFields']?['Value'], '
Threshold: ', triggerBody()?['inputFields']?['Threshold'], '
Severity: ', triggerBody()?['inputFields']?['Severity'], '

Analyze this alert. Provide:
1. MANUFACTURING IMPACT: Equipment hierarchy, root cause, corrective actions.
2. BUSINESS IMPACT: Find the plant, then all customers with orders shipping from it. Show revenue at risk.
3. CUSTOMER ESCALATION: Platinum-tier actions per KB-010.
4. LOGISTICS IMPACT: Trucks carrying shipments from affected plant. Recommend Recall/Hold/Continue.
5. INCIDENT SUMMARY: One-line summary with adjusted severity.')
```

- **Email**: V2 styled alert with `SG-OperationsAgent-V2 → SG-FoundryAgent-V2` credit line

#### Step 7: Start Truck Simulator

```bash
python deploy/start_truck_simulator.py --duration 600 --interval 15
# 6 trucks on 5 European routes, GPS telemetry every 15 seconds
```

#### Step 8: Test E2E

```bash
# Inject anomaly and poll flow
python tests/e2e_v2_demo.py

# Or inject manually and check Teams:
python tests/inject_anomalies.py temperature
```

### Data Agent V2 Demo Script

A 24-question progressive demo is available at [specs/004-sales-domain-logistics/demo-script-data-agent.md](specs/004-sales-domain-logistics/demo-script-data-agent.md):

| Act | Theme | Key Queries |
|-----|-------|-------------|
| 1 | Situational Awareness | List plants, customers, order summary |
| 2 | Anomaly Hits Aachen | Orders, customers, products from Aachen |
| 3 | Logistics Impact | Trucks, InTransit shipments, delays |
| 4 | Customer Deep Dives | Bouygues orders, products, shipments |
| 5 | Revenue at Risk | Total exposure, full order trace, Platinum customers |
| 6 | Fleet Overview | All trucks, assignments, Aachen-specific |
| 7 | **E2E Anomaly → €** | Sensor → Equipment → Plant → Customers → Revenue → Trucks |

### GQL Query Tips

```
# Reserved words need backtick escaping:
MATCH (pr:`Product`) ...
MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) ...
MATCH (sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) ...

# Plant impact queries — always start from SalesOrder, not Plant:
MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
WHERE p.Name = "Saint-Gobain Aachen Flat Glass"
RETURN so.OrderId, so.TotalValue, sh.ShipmentId
```

### Key Deployment Learnings (004)

| Issue | Resolution |
|-------|-----------|
| Fabric remaps entity IDs on deploy | Cross-domain relationships must use deployed IDs (see `tools/v1_definition_dump.json`) |
| `Product`, `Contains` are GQL reserved | Must backtick-escape in all queries |
| Graph model takes 10-20 min to load | Wait after ontology creation before testing GQL |
| OneLake upload needs storage token | Use `storage.azure.com/.default` scope, not `api.fabric.microsoft.com` |
| Data Agent publish is portal-only | No API available — must click Publish in Fabric UI |
| PlantContext can't auto-populate | Operations Agent can't resolve sensor→plant from KQL — Foundry Agent discovers it |
| Fabric Activator auth issues | New reflexes may get "Unauthorized" — reuse V1 flow trigger or recreate connection |

### Documentation (004)

- **Spec**: [specs/004-sales-domain-logistics/spec.md](specs/004-sales-domain-logistics/spec.md)
- **Plan**: [specs/004-sales-domain-logistics/plan.md](specs/004-sales-domain-logistics/plan.md)
- **Tasks**: [specs/004-sales-domain-logistics/tasks.md](specs/004-sales-domain-logistics/tasks.md) (59/75 complete)
- **Demo Script**: [specs/004-sales-domain-logistics/demo-script-data-agent.md](specs/004-sales-domain-logistics/demo-script-data-agent.md)
- **Architecture Diagram**: [specs/004-sales-domain-logistics/e2e-diagram.drawio](specs/004-sales-domain-logistics/e2e-diagram.drawio)

### ⚠️ Key Gotchas

| Issue | Resolution |
|-------|-----------|
| API redeploy wipes playbook | **Never** re-run `deploy_operations_agent.py` after portal setup — use portal for updates |
| Empty parameter values in Teams | Ensure instructions explicitly map columns to parameters (e.g., "EquipmentId set to the SensorId column value") |
| Agent shows Inactive | Open portal → click Start; verify `shouldRun: true` via `tests/quick_check.py` |
| Power Automate not triggering | Check action connection in portal → reconnect if disconnected |
| No Teams notification | Verify recipient is set and Fabric Operations Agent Teams app is installed |

### Verify Individual Components

```bash
# Check Operations Agent state, playbook, action connection
python tests/quick_check.py

# Test Foundry Agent directly (bypasses Ops Agent + Power Automate)
python tests/test_foundry_agent.py

# Verify Operations Agent item exists in workspace
python tests/test_operations_agent.py

# Full E2E test (inject + wait + verify)
python tests/test_e2e_pipeline.py
```

### Documentation

- **Quickstart (E2E guide)**: [specs/002-operations-agent/quickstart.md](specs/002-operations-agent/quickstart.md)
- **Specification**: [specs/002-operations-agent/spec.md](specs/002-operations-agent/spec.md) — includes Implementation Learnings section
- **Architecture & Plan**: [specs/002-operations-agent/plan.md](specs/002-operations-agent/plan.md) — includes Critical Learnings
- **Tasks**: [specs/002-operations-agent/tasks.md](specs/002-operations-agent/tasks.md) — T001-T035, Phases 1-10

---

## 🛠️ Option 2: Deploy Using Spec-Kit (Agent-Assisted)

A fully agent-driven workflow: install tooling, review specs, plan, and deploy — all via VS Code Copilot Chat prompts.

### Step 0: Install Prerequisites (one-time)

Open a terminal and install the required tools:

```powershell
# Install Python dependencies
pip install azure-identity

# Login to Azure
az login
```

### Step 1: Install Spec-Kit

In VS Code Copilot Chat, run:

```
Install spec-kit for this project. Run the command:
pip install spec-kit
Then run: specify init --here --integration copilot --script ps
This will scaffold the .specify/ folder, .github/agents/, and .github/prompts/ folders.
```

> **Note**: This repository already ships with spec-kit configured (`.specify/`, `.github/agents/`, `.github/prompts/`). If the folders exist, skip this step.

### Step 2: Enable Fabric Agent Mode

Switch to the Fabric agent for Fabric-specific operations. In VS Code Copilot Chat, click the agent selector (or type `@`) and select **Fabric**:

```
@Fabric Hello! Verify you can access my Fabric workspaces.
List all workspaces I have access to.
```

> **Tip**: The `@Fabric` agent has built-in knowledge of Fabric APIs, OneLake, KQL, and ontologies. Use it for workspace operations, item creation, and data queries.

### Step 3: Install Fabric MCP Server (enhanced capabilities)

The Fabric MCP Server provides additional tools for direct API access. In VS Code Copilot Chat:

```
@Fabric Install the Fabric MCP Server VS Code extension.
Run: code --install-extension fabric.vscode-fabric-mcp-server
Then verify it's running via Command Palette → "MCP: List Servers".
```

### Step 4: Install Semantic Model MCP Server (optional — for Power BI)

```
Install the Power BI semantic model MCP extension.
Run: code --install-extension analysis-services-tabular.powerbi-model
Then verify via Command Palette → "MCP: List Servers".
```

### Step 5: Configure Capacity

Use the Fabric agent to update your capacity:

```
@Fabric Read ontologies/SaintGobain/config.json and update the capacity.name 
to match my Fabric capacity. My capacity name is: [YOUR-CAPACITY-NAME]
```

### Step 6: Review the Constitution

```
@speckit.constitution Review the existing constitution at .specify/memory/constitution.md and confirm 
it reflects our current architecture: Fabric RTI Ontology with Lakehouse master data, KQL telemetry, 
and ontology-centric Data Agent.
```

### Step 7: Review the Specification

```
@speckit.specify Review the existing specification at specs/001-ontology-e2e/spec.md. 
Summarize the 9 user stories and confirm they cover: infrastructure, master data, KQL tables, 
ontology deployment, semantic model, telemetry ingestion, and Data Agent configuration.
```

### Step 8: Generate Implementation Plan

```
@speckit.plan Based on specs/001-ontology-e2e/spec.md, create or update the implementation plan 
at specs/001-ontology-e2e/plan.md. Include all deployment phases from infrastructure to Data Agent.
```

### Step 9: Generate Implementation Tasks

```
@speckit.tasks Based on specs/001-ontology-e2e/plan.md, generate implementation tasks at 
specs/001-ontology-e2e/tasks.md. Each task should map to a deployment script or Python command.
```

### Step 10: Execute the Tasks

```
@speckit.implement Execute the tasks in specs/001-ontology-e2e/tasks.md. 
Start with T101 (infrastructure) and proceed through all phases.
Run the PowerShell and Python deployment scripts via terminal.
Confirm each step completes before moving to the next.
```

### Step 11: Verify with Fabric Agent

Use the Fabric agent to verify deployed resources:

```
@Fabric List all items in my workspace "SG-Manufacturing-Ontology". 
Show me the lakehouse tables, KQL tables, and ontology item.
```

You can also query KQL data directly:

```
@Fabric Query my KQL database "SG_ManufacturingEventhouse":
SensorTelemetry | summarize count() by SensorId | top 10 by count_
```

### Step 12: Validate the Deployment

```
@speckit.analyze Perform a cross-artifact consistency check. Verify that all tasks in tasks.md 
are marked complete, all acceptance criteria in spec.md are satisfied, and the deployed resources 
match the plan.md design decisions.
```

### Step 13: Test the Data Agent

Open the **Data Agent** in Fabric Portal and test with the queries from [Step 3 in Option 1](#step-3-test-the-deployment).

### Step 14: Deploy Operations Agent (Agent-Assisted)

After the ontology + Data Agent are working, deploy the three-tier Operations Agent pipeline. Use these Copilot Chat prompts:

#### 14a — Deploy Foundry Agent

```
Read ontologies/SaintGobain/config.json and run:
python deploy/deploy_foundry_agent.py

This will create the Foundry Agent with the Data Agent tool and KB articles vector store.
Verify it completes successfully and saves agentId + vectorStoreId to config.json.
```

#### 14b — Deploy Operations Agent (initial creation only)

```
Run: python deploy/deploy_operations_agent.py

⚠️ IMPORTANT: This script should only be used for INITIAL creation. 
After this, all Operations Agent updates must be done in the Fabric portal 
because the API wipes the playbook and action connections.
```

#### 14c — Configure Operations Agent in Portal (manual)

```
I need to configure the Operations Agent in the Fabric portal. 
The script created the item but I need to:
1. Open the Operations Agent in Fabric Portal
2. Review the monitoring instructions
3. Click "Generate Playbook" (should produce 4 rules: Sensor Temperature, 
   Equipment Fault, Production Line OEE, Maintenance Status)
4. Verify Action Parameters: confirm EquipmentId, AnomalyType, Value, 
   Threshold, Severity are all defined in the action. If missing, add them.
   The instructions must explicitly map KQL columns to parameters.
5. Create the Power Automate flow:
   - Trigger: "When an activator rule is triggered" (Fabric Activator)
   - Action: "Invoke Agent" (AI Foundry connector, select SG-FoundryAgent)
   - Variable: AgentOutput to capture response
   - Loop: Apply to each → Condition → Send email (V2) in True branch
6. Connect the flow back to the Operations Agent action
7. Set the recipient email
8. Start the agent

Can you show me the quickstart instructions for the Power Automate flow setup?
Read specs/002-operations-agent/quickstart.md Step 6 and summarize the flow configuration.
```

#### 14d — Test the Operations Agent E2E

```
Verify the Operations Agent is active and test the full pipeline:
1. Run: python tests/quick_check.py — check agent state, playbook rules, action connection
2. Run: python tests/inject_anomalies.py — inject anomalies across all 4 rule types
3. Wait 1-5 minutes for the Operations Agent evaluation cycle
4. Check Teams for notifications
5. Check Power Automate run history at make.powerautomate.com
6. Check the Foundry Agent traces in the AI Foundry portal

Use only real ontology IDs from ontologies/SaintGobain/data/sensors.csv and equipment.csv.
```

#### 14e — Troubleshoot (if needed)

```
The Operations Agent is not triggering. Run: python tests/quick_check.py
and tell me what the output shows for:
- Agent state (should be "Active")
- shouldRun (should be True)
- Playbook rules (should be 4)
- Action connection (should be connected)

If any of these are wrong, guide me through fixing it in the portal.
Do NOT re-run deploy_operations_agent.py — it will wipe the playbook and action connection.
```

---

## 🆕 Option 3: Create a New Ontology Project from Scratch

A complete agent-driven workflow to create a new ontology for **your own domain**, using the SaintGobain example as a reference. Every step is a Copilot Chat prompt.

### Phase 0: Environment Setup

#### 0.1 — Install Spec-Kit

```
Install spec-kit for this project. Run the following commands:
pip install spec-kit
specify init --here --integration copilot --script ps
This will create the .specify/ folder, .github/agents/ and .github/prompts/ folders 
with all the spec-kit agent definitions.
```

#### 0.2 — Enable Fabric Agent Mode

Switch to the Fabric agent for Fabric-specific operations:

```
@Fabric Hello! Verify you can access my Fabric workspaces.
List all workspaces I have access to.
```

> **Tip**: The `@Fabric` agent has built-in knowledge of Fabric APIs, OneLake, KQL, and ontologies. Use it for workspace operations, item creation, and data queries throughout this workflow.

#### 0.3 — Install Fabric MCP Server (enhanced capabilities)

```
@Fabric Install the Fabric MCP Server extension for VS Code.
Run: code --install-extension fabric.vscode-fabric-mcp-server
Then open Command Palette → "MCP: List Servers" to verify it's running.
```

#### 0.4 — Install Semantic Model MCP (optional — for Power BI)

```
Install the Power BI semantic model MCP extension for VS Code.
Run: code --install-extension analysis-services-tabular.powerbi-model
```

#### 0.5 — Azure Login

```
Run in terminal: az login
Verify I'm authenticated and have access to my Fabric capacity.
```

### Phase 1: Foundation — Create Constitution

```
@speckit.constitution Create a new constitution for my [YOUR DOMAIN] ontology project. 
It should follow the same architecture as the SaintGobain example in this repository:
- Fabric RTI Ontology with entity types and relationships
- Lakehouse for master data (dimension tables)
- Eventhouse/KQL for real-time telemetry
- Data Agent with ontology-only source
- PowerShell + Python scripts for deployment
- DefaultAzureCredential for authentication

Domain: [DESCRIBE YOUR DOMAIN]
Examples: "Healthcare hospital equipment monitoring",
          "Smart building HVAC and energy management",
          "Supply chain logistics and fleet tracking",
          "Retail store operations and inventory"

Key entities: [LIST YOUR ENTITIES]
Examples: "Hospital, Wing, Room, Bed, MedicalDevice, Sensor"
          "Building, Floor, Room, HVACUnit, EnergyMeter, Sensor"
```

### Phase 2: Specification — Define User Stories

```
@speckit.specify Create a feature specification for my [YOUR DOMAIN] ontology.
Model it after specs/001-ontology-e2e/spec.md in this repository.

Include these user stories (adapt names to my domain):
- US1: Deploy Fabric infrastructure (workspace, lakehouse, eventhouse)
- US2: Load master data from CSV into Lakehouse Delta tables  
- US3: Create KQL telemetry tables for real-time data
- US4: Deploy ontology with entity types, relationships, and data bindings
- US5: Deploy Power BI DirectLake semantic model (optional)
- US6: Ingest sample telemetry data into KQL (24h of test data)
- US7: Configure Data Agent with ontology-only source and AI instructions
- US8: Start telemetry simulator (optional, for live demos)

Domain specifics:
- Entities: [YOUR ENTITY LIST with properties]
- Relationships: [YOUR RELATIONSHIPS]
  Examples: "Hospital CONTAINS Wing, Wing CONTAINS Room, Room HAS Bed"
- Telemetry streams: [YOUR TELEMETRY]
  Examples: "HeartRateMonitor, BloodPressure, RoomTemperature, OccupancySensor"
- Dimension tables: [YOUR DIMENSIONS]
  Examples: "DIM_HOSPITAL, DIM_WING, DIM_ROOM, DIM_BED, DIM_DEVICE"
- Fact tables: [YOUR FACTS]
  Examples: "FACT_PATIENT_METRICS, FACT_DEVICE_STATUS"
```

### Phase 3: Clarification — Refine the Spec

```
@speckit.clarify Review the specification and ask clarification questions about:
- Entity properties and their data types (String, Int, DateTime, Boolean, Double)
- Relationship cardinalities (1:N or N:N)
- KQL table schemas for each telemetry stream
- Sample data requirements (how many rows per table, what value ranges)
- Which entity types need TimeSeries data bindings vs NonTimeSeries only
```

### Phase 4: Planning — Design the Architecture

```
@speckit.plan Create an implementation plan based on the specification.
Reference the SaintGobain ontology in ontologies/SaintGobain/ as the architectural template.
Include phases for:
1. Infrastructure provisioning (workspace, lakehouse, eventhouse, KQL DB)
2. Data model design (CSV schemas, Delta table definitions)
3. Sample data generation (CSV files with realistic test data)
4. KQL table creation (telemetry table schemas with retention policies)
5. Ontology definition creation (entity types JSON, relationships JSON, bindings JSON, contextualizations JSON)
6. Deployment scripts (PowerShell orchestrator + Python API scripts)
7. Semantic model creation (model.bim with DirectLake, star schema, DAX measures)
8. Data Agent configuration (ontology source, GQL instructions, entity name resolution)
9. Telemetry ingestion (sample data via Python inline ingest)
10. Validation and testing
```

### Phase 5: Task Generation

```
@speckit.tasks Generate implementation tasks from the plan.
Each task should be atomic, testable, and map to a concrete file or command.
Include tasks for:
- Creating ontologies/[YOUR-DOMAIN]/config.json
- Creating CSV data files in ontologies/[YOUR-DOMAIN]/data/
- Creating ontology JSON files in ontologies/[YOUR-DOMAIN]/ontology/entity-types/
- Creating relationship JSON files in ontologies/[YOUR-DOMAIN]/ontology/relationships/
- Creating binding JSON files in ontologies/[YOUR-DOMAIN]/ontology/bindings/
- Creating contextualization JSON files in ontologies/[YOUR-DOMAIN]/ontology/contextualizations/
- Creating KQL table definitions in ontologies/[YOUR-DOMAIN]/kql/
- Creating model.bim in ontologies/[YOUR-DOMAIN]/semantic-model/
- Running Deploy-Ontology.ps1 -OntologyPath ontologies/[YOUR-DOMAIN] with each step switch
- Running python deploy/ingest_sample_telemetry.py
- Running python deploy/deploy_data_agent.py
- Validation queries
```

### Phase 6: Implementation

```
@speckit.implement Execute the implementation tasks.
Create the ontology folder structure under ontologies/[YOUR-DOMAIN]/ following the same 
pattern as ontologies/SaintGobain/:
  ontologies/[YOUR-DOMAIN]/
  ├── config.json
  ├── data/                  (CSV files)
  ├── ontology/
  │   ├── entity-types/      (one JSON per entity type)
  │   ├── relationships/     (one JSON per relationship)
  │   ├── bindings/          (NonTimeSeries + TimeSeries bindings)
  │   └── contextualizations/
  ├── kql/                   (table creation KQL scripts)
  ├── semantic-model/        (model.bim)
  └── simulator/             (telemetry generator config)

Use the SaintGobain files as reference for JSON structure and naming conventions.
Run each deployment step via terminal and confirm success before proceeding.
```

### Phase 7: Verify with Fabric Agent

After deployment, use the Fabric agent to verify everything is in place:

```
@Fabric List all items in my workspace "[YOUR-WORKSPACE-NAME]".
Show me the lakehouse tables, eventhouse, KQL database, and ontology.
Verify that all expected items were created.
```

You can also query KQL data directly:

```
@Fabric Query my KQL database "[YOUR-DATABASE-NAME]":
[YOUR-TELEMETRY-TABLE] | summarize count() by [ID-COLUMN] | top 10 by count_
```

### Phase 8: Validation

```
@speckit.analyze Analyze the completed implementation. Verify:
- All files in ontologies/[YOUR-DOMAIN]/ match the specification
- All tasks in tasks.md are marked complete
- Deployment scripts ran successfully for all steps
- config.json has all resource IDs populated
- Data Agent can answer domain-specific questions
```

### Phase 9: Test the Data Agent

Open the **Data Agent** in Fabric Portal and test with domain-specific questions:

```
"How many [ENTITIES] are in [PARENT]?"
"Show all [CHILD ENTITIES] connected to [PARENT ENTITY NAME]."
"Which [ENTITIES] had [TELEMETRY METRIC] above [THRESHOLD] in the last 24 hours?"
"List all [SENSORS/DEVICES] attached to [EQUIPMENT NAME]."
```

### Tips for Creating New Ontologies

| Topic | Guidance |
|-------|---------|
| **Fabric Agent** | Use `@Fabric` in Copilot Chat for workspace operations, KQL queries, and item discovery |
| **Entity IDs** | Use deterministic 64-bit integers (the deploy script generates them from entity names) |
| **Relationships** | Model physical containment hierarchy (CONTAINS) and logical associations (ATTACHED_TO, PRODUCES) |
| **Data Bindings** | Use NonTimeSeries for master data (Lakehouse) and TimeSeries for telemetry (KQL) |
| **KQL Values** | Never use single quotes in `.ingest inline` CSV values — they become embedded in the data |
| **Agent Instructions** | Include entity model, relationships, GQL patterns, time-series selectors, and entity name resolution |
| **Semantic Model** | Dim-to-dim relationships must be `isActive: false` to prevent ambiguous filter paths |

---

## 📁 Project Structure

```
Fabric-Ontology-Manufacturing-and-Sales-Demo-End-2-End/
├── Deploy-Ontology.ps1              # Main orchestrator script
├── deploy/                          # Core deployment scripts
│   ├── Deploy-Infrastructure.ps1    # Create workspace, lakehouse, eventhouse
│   ├── Deploy-KqlTables.ps1         # Create KQL telemetry tables
│   ├── Deploy-OntologyModel.ps1     # Deploy ontology (calls Python)
│   ├── Deploy-SemanticModel.ps1     # Deploy Power BI semantic model
│   ├── Deploy-DataAgent.ps1         # Deploy Data Agent (calls Python)
│   ├── Deploy-GraphModel.ps1        # Deploy graph model
│   ├── deploy_data_agent.py         # Configure Data Agent with ontology source
│   ├── deploy_ontology_definition.py# Push ontology via Item Definition API
│   ├── deploy_semantic_model.py     # Create DirectLake semantic model
│   ├── deploy_foundry_agent.py      # Deploy Foundry Agent + KB vector store (002)
│   ├── deploy_operations_agent.py   # Deploy Fabric Operations Agent item (002, initial only!)
│   ├── deploy_data_agent_v2.py     # Deploy Data Agent V2 → V2 ontology (004)
│   ├── deploy_foundry_agent_v2.py  # Deploy Foundry Agent V2 + 10 KB articles (004)
│   ├── deploy_operations_agent_v2.py # Deploy Operations Agent V2 (004)
│   ├── ingest_sales_data.py        # Ingest 5 sales CSVs + create TruckTelemetry KQL (004)
│   ├── start_truck_simulator.py    # GPS telemetry simulator for 6 trucks (004)
│   ├── Deploy-OperationsAgent.ps1   # Orchestrates Foundry + Ops Agent deploy (002)
│   ├── ingest_sample_telemetry.py   # Populate KQL with 24h sample data
│   ├── Load-SampleData.ps1          # Load CSV master data into Lakehouse
│   ├── Start-TelemetrySimulator.ps1 # Real-time telemetry generator
│   ├── FabricHelpers.psm1           # Shared PowerShell helpers
│   └── archive/                     # One-time fix scripts (historical)
├── tools/                           # Utility & inspection scripts
│   ├── check_timestamps.py          # Verify KQL data freshness
│   ├── explore_kql_data.py          # Explore KQL data distributions
│   ├── inspect_agent.py             # Inspect deployed agent definition
│   ├── list_items.py                # List all workspace items
│   ├── sync_from_deployed.py        # Sync local files from deployed ontology
│   ├── validate_deployment.py       # End-to-end deployment validation
│   └── archive/                     # V2 ontology debugging scripts (historical)
├── docs/
│   └── diagrams/                    # Architecture diagrams (PNG + Mermaid source)
│       ├── dependency-graph.png     # Feature dependency graph
│       ├── ops-agent-pipeline.png   # Three-tier Operations Agent pipeline
│       └── e2e-demo-flow.png        # E2E anomaly → business impact flow
├── ontologies/
│   └── SaintGobain/                 # Sample ontology (Saint-Gobain Manufacturing)
│       ├── config.json              # Resource IDs (auto-populated)
│       ├── data/                    # Sample CSV master data
│       ├── ontology/                # Ontology definition JSON files
│       │   ├── entity-types/        # Plant, Line, Equipment, Sensor, etc.
│       │   ├── relationships/       # CONTAINS, ATTACHED_TO, etc.
│       │   ├── bindings/            # Lakehouse + KQL data bindings
│       │   └── contextualizations/  # Join mappings for relationships
│       ├── kql/                     # KQL table creation scripts
│       ├── semantic-model/          # Power BI model.bim definition
│       ├── simulator/               # Real-time telemetry generator
│       ├── foundry-agent/           # Foundry Agent artifacts (002 + 004)
│       │   ├── system-prompt.md     # Agent system prompt (V2: + business impact sections)
│       │   └── knowledge/           # 10 KB articles (KB-001..KB-010)
│       │       ├── KB-001..KB-008   # Manufacturing domain (002)
│       │       ├── KB-009-supply-chain-impact-assessment.md  # Supply chain (004)
│       │       └── KB-010-customer-escalation-procedures.md  # Customer escalation (004)
│       └── ontology-v2/            # V2 ontology (004 — 11 entities, 11 relationships)
│           ├── entity-types/        # 6 V1 + 5 V2 (Customer, SalesOrder, etc.)
│           ├── relationships/       # 5 V1 + 6 V2 (Places, Contains, For_Product, etc.)
│           ├── bindings/            # 11 NTS + 4 TS bindings
│           └── contextualizations/  # 11 relationship contextualizations
├── tests/                           # Validation & test suites
│   ├── quick_check.py               # Operations Agent state check (playbook, action, recipient)
│   ├── inject_anomalies.py          # Inject test anomalies across all 4 rule types
│   ├── test_operations_agent.py     # Verify Operations Agent item in workspace
│   ├── test_foundry_agent.py        # Test Foundry Agent via direct REST invocation
│   ├── test_e2e_pipeline.py         # Full E2E pipeline test
│   ├── e2e_validation.py            # End-to-end validation
│   ├── test_gql_query.py            # GQL query tests
│   ├── test_graph_query.py          # Graph query tests
│   ├── validate_ontology_definition.py
│   ├── validate_semantic_model.py
│   └── ...                          # Diagnostic & health check scripts
├── specs/                           # Spec-kit specifications
│   ├── 001-ontology-e2e/            # Main feature spec (ontology deployment)
│   │   ├── spec.md                  # User stories & acceptance criteria
│   │   ├── plan.md                  # Implementation plan
│   │   ├── tasks.md                 # Implementation tasks
│   │   ├── quickstart.md            # Quick deployment guide
│   │   └── contracts/               # Schema contracts (KQL tables, etc.)
│   ├── 002-operations-agent/        # Operations Agent three-tier pipeline
│   │   ├── spec.md                  # User stories US1-US6 + Implementation Learnings
│   │   ├── plan.md                  # Architecture + Critical Learnings
│   │   ├── tasks.md                 # T001-T035 (Phases 1-10)
│   │   ├── quickstart.md            # Step-by-step E2E deployment guide
│   │   ├── research.md              # Technology decisions & rationale
│   │   ├── data-model.md            # Entity definitions & data flow
│   │   └── contracts/               # Alert payload, agent API, config schemas
│   ├── 003-rti-dashboard-simulator/ # KQL Dashboard + Telemetry Simulator
│   │   ├── spec.md                  # Dashboard panels, simulator requirements
│   │   ├── plan.md                  # Implementation phases
│   │   ├── tasks.md                 # Implementation tasks
│   │   ├── quickstart.md            # Deployment guide
│   │   ├── research.md              # Technology decisions
│   │   ├── data-model.md            # KQL table schemas
│   │   └── contracts/               # Schema contracts
│   ├── 004-sales-domain-logistics/  # Sales & Logistics domain extension
│   │   ├── spec.md                  # US1-US11 (Ontology, Data, Agents, Dashboard, E2E)
│   │   ├── plan.md                  # 11 phases + implementation status
│   │   ├── tasks.md                 # T001-T075 (59/75 complete)
│   │   ├── quickstart.md            # Deployment guide
│   │   ├── data-model.md            # V2 entity definitions + cross-domain bridges
│   │   ├── demo-script-data-agent.md # 24-question progressive demo (7 acts)
│   │   ├── e2e-diagram.drawio       # Architecture diagram (draw.io)
│   │   ├── e2e-diagram.png          # Architecture diagram (PNG)
│   │   ├── research.md              # Technology decisions
│   │   └── contracts/               # Schema contracts (ontology, data, agents)
│   └── main/
│       └── plan.md                  # Project-wide plan
├── .github/                         # GitHub & Copilot configuration
│   ├── copilot-instructions.md      # Copilot coding guidelines
│   ├── agents/                      # Spec-kit agent definitions
│   └── prompts/                     # Spec-kit prompt definitions
├── .specify/                        # Spec-kit configuration
│   ├── memory/
│   │   └── constitution.md          # Project constitution & principles
│   └── templates/                   # Spec-kit templates
└── .gitignore
```

---

## 🔧 Configuration

All resource IDs are stored in `ontologies/[DOMAIN]/config.json`:

| Key | Description | Populated By |
|-----|-------------|--------------|
| `workspace.id` | Fabric workspace GUID | Deploy-Infrastructure.ps1 |
| `lakehouse.id` | Lakehouse item GUID | Deploy-Infrastructure.ps1 |
| `eventhouse.id` | Eventhouse item GUID | Deploy-Infrastructure.ps1 |
| `kqlDatabase.id` | KQL Database GUID | Deploy-Infrastructure.ps1 |
| `ontology.id` | Ontology item GUID | Deploy-OntologyModel.ps1 |
| `semanticModel.id` | Semantic model GUID | deploy_semantic_model.py |
| `operationsAgent.id` | Operations Agent item GUID | deploy_operations_agent.py |
| `operationsAgent.thresholds` | Alert thresholds (temp, OEE, etc.) | Manual config |
| `foundryAgent.projectEndpoint` | Azure AI Foundry project URL | Manual config |
| `foundryAgent.agentId` | Foundry Agent ID | deploy_foundry_agent.py |
| `foundryAgent.vectorStoreId` | KB articles vector store ID | deploy_foundry_agent.py |
| `foundryAgent.fabricConnectionId` | Foundry-Fabric connection ID | Manual (portal) |
| `ontologyV2.id` | V2 Ontology item GUID | tools/complete_v2_ontology.py |
| `dataAgentV2.id` | V2 Data Agent item GUID | deploy_data_agent_v2.py |
| `foundryAgentV2.agentName` | V2 Foundry Agent name | deploy_foundry_agent_v2.py |
| `foundryAgentV2.vectorStoreId` | V2 KB vector store ID | deploy_foundry_agent_v2.py |
| `operationsAgentV2.id` | V2 Operations Agent GUID | deploy_operations_agent_v2.py |
| `truckSimulator.interval_seconds` | Truck GPS update interval | Manual config |

---

## 🐛 Troubleshooting

| Issue | Resolution |
|-------|-----------|
| `az login` fails | Ensure Azure CLI is installed and you have Fabric access |
| Capacity not found | Update `config.json` capacity name to match your Fabric capacity |
| KQL Database timeout | Eventhouse auto-creates KQL DB; script polls for up to 2 minutes |
| Table load fails | Ensure CSV files exist in `data/` folder and match expected schemas |
| KQL data has quotes in IDs | Re-run `ingest_sample_telemetry.py` — never quote strings in `.ingest inline` CSV |
| Data Agent can't find data | Verify KQL values have no embedded quotes; run `python deploy/check_timestamps.py` |
| Agent shows stale sources | Re-run `deploy_data_agent.py` — `updateDefinition` replaces entirely |
| **Ops Agent inactive** | Open Fabric portal → Operations Agent → click Start; verify with `python tests/quick_check.py` |
| **Ops Agent playbook gone** | **NEVER re-run `deploy_operations_agent.py`** after portal setup — API wipes playbook. Regenerate in portal. |
| **Empty Teams notification params** | Update instructions to explicitly map columns to parameters (e.g., "EquipmentId set to the SensorId column value") |
| **Power Automate not triggering** | Check action connection in portal → reconnect flow; verify with `quick_check.py` |
| **Foundry Agent not responding** | Check Foundry project endpoint URL in config.json; test directly with `python tests/test_foundry_agent.py` |
| **No anomaly detection** | Verify KQL data has recent timestamps (within Operations Agent lookback window); use `tests/inject_anomalies.py` |

---

## 📚 Learn More

- [Microsoft Fabric Ontology Documentation](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/ontology-overview)
- [Fabric Data Agent](https://learn.microsoft.com/en-us/fabric/data-agent/overview)
- [KQL (Kusto Query Language)](https://learn.microsoft.com/en-us/azure/data-explorer/kusto/query/)
- [Spec-Kit Workflow](https://github.com/YOUR-ORG/spec-kit)

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 🎬 Run the E2E Demo (After Full Deployment)

Once all 4 features are deployed, run the complete demo showcasing sensor anomaly → business impact.

### Pre-Demo Checklist

- [ ] V1 Ontology + Data Agent deployed and published (001)
- [ ] Operations Agent V2 running with playbook generated (004)
- [ ] Foundry Agent V2 deployed with Fabric Data Agent tool connected (004)
- [ ] Power Automate Flow V2 configured and ON (004)
- [ ] Sales data ingested (5 Lakehouse tables) (004)
- [ ] TruckTelemetry KQL table exists (004)

### Demo Script

**Part 1: Start truck simulator (show live fleet map)**
```bash
python deploy/start_truck_simulator.py --duration 600 --interval 15
```
Open the Fabric Geo Map tileset pointing to `TruckLatestPosition` materialized view.

**Part 2: Query the Data Agent V2 (24 progressive questions)**

Follow [specs/004-sales-domain-logistics/demo-script-data-agent.md](specs/004-sales-domain-logistics/demo-script-data-agent.md):
- Acts 1-6: Manufacturing awareness → Sales queries → Cross-domain bridges
- Act 7 (THE WOW): Sensor → Equipment → Plant → Customers → Revenue → Trucks

**Part 3: Trigger E2E anomaly pipeline**
```bash
python tests/e2e_v2_demo.py
```
This injects a temperature anomaly → Operations Agent detects → Teams notification → User validates → Foundry Agent analyzes → Email with business impact (€943K, 4 customers, 4 trucks).

**Part 4: Show the email**

Email arrives with:
- Manufacturing impact (equipment hierarchy, root cause, corrective actions)
- Business impact (revenue at risk, affected customers with priority tiers)
- Customer escalation (Platinum-tier SLA actions per KB-010)
- Logistics impact (truck IDs, carriers, recommend Recall/Hold/Continue)

### Quick Commands Reference

| Action | Command |
|--------|---------|
| Inject temperature anomaly | `python tests/inject_anomalies.py temperature` |
| Inject equipment fault | `python tests/inject_anomalies.py fault` |
| Inject low OEE | `python tests/inject_anomalies.py oee` |
| Start truck simulator | `python deploy/start_truck_simulator.py --duration 600 --interval 15` |
| Run E2E demo test | `python tests/e2e_v2_demo.py` |
| Run GQL test suite (24/24) | `python tests/test_v2_comprehensive.py` |
| Test Data Agent V2 NL queries | `python tests/test_data_agent_v2.py` |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-ontology`)
3. Use spec-kit agents to plan and implement (`@speckit.specify`, `@speckit.plan`, etc.)
4. Submit a pull request

---

**Built with ❤️ using Microsoft Fabric and VS Code Copilot**

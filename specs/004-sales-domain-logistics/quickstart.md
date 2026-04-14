# Quickstart: Sales & Logistics Domain Extension

**Feature**: 004-sales-domain-logistics | **Date**: 2026-04-12

## Prerequisites

- Features 001 (Ontology E2E), 002 (Operations Agent), and 003 (RTI Dashboard + Simulator) fully deployed
- Azure CLI logged in (`az login`)
- Python 3.11+ with `azure-identity`, `azure-ai-projects`, `azure-kusto-data`, `azure-kusto-ingest`
- PowerShell 7+
- Access to SG-Manufacturing-Ontology Fabric workspace

## Deployment Order

### Step 1: Verify V1 State

```powershell
# Confirm all V1 components are operational before V2 deployment
python tests/validate_deployment.py
```

Expected: all existing validation checks pass.

### Step 2: Deploy Full V2 Stack (Orchestrated)

```powershell
# Single command deploys everything in correct order
./deploy/Deploy-SalesDomain.ps1
```

This orchestrates:
1. Adds V2 config sections to `config.json`
2. Ingests 5 new CSV datasets → Lakehouse Delta tables
3. Creates TruckTelemetry KQL table
4. Deploys V2 Ontology (`SG_ManufacturingOntology_V2`)
5. Deploys V2 Data Agent (`SG_ManufacturingAgent_V2`)
6. Deploys V2 Foundry Agent (`SG-FoundryAgent-V2`)
7. Deploys V2 Semantic Model (`SG-Manufacturing-V2`)
8. Deploys V2 RTI Dashboard (`SG-Dashboard-RTI-V2`)
9. Runs validation

### Step 3: Manual — Power Automate Flow 2

1. Open [Power Automate](https://make.powerautomate.com/)
2. Create a new **Automated cloud flow**
3. Trigger: **Fabric Activator** → same trigger as Flow 1 (Operations Agent alert)
4. Action: **HTTP** → POST to Foundry Agent V2 endpoint:
   - URL: `{foundryAgentV2.projectEndpoint}/agents/{foundryAgentV2.agentId}/runs`
   - Headers: `Authorization: Bearer {token}`, `Content-Type: application/json`
   - Body: Pass through the alert payload from the trigger
5. Save and enable flow
6. Verify: Flow 1 (V1) and Flow 2 (V2) both active on the same trigger

### Step 4: Start Truck Simulator

```powershell
# Start truck GPS telemetry generation (runs alongside existing sensor simulator)
python ontologies/SaintGobain/simulator/truck_simulator.py
```

Or alongside the existing sensor simulator:

```powershell
# Start both simulators
./deploy/Start-TelemetrySimulator.ps1  # Existing sensor telemetry
python ontologies/SaintGobain/simulator/truck_simulator.py  # Truck GPS (separate terminal)
```

### Step 5: Validate V2 Deployment

```powershell
# Comprehensive V2 validation
python tests/validate_v2_deployment.py

# Sales domain specific tests
python tests/test_sales_domain.py
```

### Step 6: Verify V1 Unchanged

```powershell
# Re-run V1 validation — must produce identical results
python tests/validate_deployment.py
```

## Demo Flow

### Autonomous Cycle

1. **Sensor simulator** (003) generates normal telemetry every 30s
2. **Truck simulator** (004) generates GPS positions every 30s
3. **Dashboard V2** shows 5 panels: 4 manufacturing + fleet map
4. **Sensor simulator** injects anomaly (temperature exceedance at Aachen plant)
5. **Operations Agent** detects anomaly, triggers Fabric Activator
6. **Flow 1** → Foundry Agent V1 → manufacturing-only response
7. **Flow 2** → Foundry Agent V2 → cross-domain response with:
   - Manufacturing Impact (same as V1)
   - Business Impact: €XXX,XXX revenue at risk from affected products
   - Customer Impact: [Customer X] (Platinum), [Customer Y] (Gold)
   - Logistics Impact: TRK-003 InTransit with affected cargo → Recommend: Recall
8. **(P3)** Truck TRK-003 status changes to "Recalled" → map dot turns red

### Side-by-Side Comparison

Open V1 and V2 dashboards simultaneously to show:
- V1: 4 manufacturing panels (sensor data, equipment health, alerts, OEE)
- V2: Same 4 panels + fleet map with moving trucks
- V1 Agent: "Temperature exceedance on Float Line 1. Recommend shutdown."
- V2 Agent: Same + "€127,500 revenue at risk across 3 customers. 2 active shipments affected."

## Troubleshooting

| Issue | Solution |
|-------|----------|
| V2 ontology deploy fails | Verify V1 ontology ID in config.json matches deployed item |
| Cross-domain GQL query returns empty | Check FK integrity — run `python tests/test_sales_domain.py` |
| Fleet map shows no trucks | Verify truck simulator is running and TruckTelemetry KQL table has recent rows |
| Foundry Agent V2 missing revenue figures | Verify sample data loaded, V2 Data Agent deployed, vector store has KB-009/KB-010 |
| Flow 2 doesn't fire | Check Power Automate flow is enabled and trigger matches Flow 1 |

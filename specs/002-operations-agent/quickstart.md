# Quickstart: Fabric Operations Agent Deployment

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Prerequisites

1. **001-ontology-e2e deployed**: Workspace, Lakehouse, Eventhouse, KQL tables, ontology, semantic model, and data agent must all be operational.
2. **KQL telemetry data exists**: Either from `deploy/ingest_sample_telemetry.py` or the live simulator.
3. **Azure AI Foundry project**: A Foundry project must exist in the same Azure region as the Fabric workspace. You need the project endpoint URL.
4. **Model deployment**: A `gpt-4o` model (or equivalent) must be deployed in the Foundry project.
5. **Python packages**: `azure-identity`, `azure-ai-projects` installed (`pip install azure-identity azure-ai-projects`).
6. **Azure CLI authenticated**: `az login` with permissions to the Fabric workspace and Foundry project.

## Step 1: Configure config.json

Add the Foundry Agent configuration to `ontologies/SaintGobain/config.json`:

```json
{
  "foundryAgent": {
    "projectEndpoint": "https://<region>.api.azureml.ms/agents/v1.0/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.MachineLearningServices/workspaces/<project>",
    "agentId": null,
    "agentName": "SG-OperationsAgent",
    "model": "gpt-4o"
  },
  "monitoring": {
    "enabled": true,
    "scheduleMinutes": 5,
    "evaluationWindow": "10m",
    "thresholds": {
      "temperature_max": 1100,
      "downtime_max_minutes": 150,
      "oee_min": 0.75,
      "yield_min": 0.85,
      "fault_statuses": ["Fault", "Maintenance"]
    }
  }
}
```

Replace `<region>`, `<sub>`, `<rg>`, `<project>` with your Azure AI Foundry project details.

## Step 2: Deploy (Full Stack)

Run the single orchestration script:

```powershell
.\deploy\Deploy-OperationsAgent.ps1 -OntologyPath "ontologies/SaintGobain"
```

This runs the following in order:

| Step | Script | What It Does |
|------|--------|-------------|
| 1 | `deploy_foundry_agent.py` | Creates/updates the Foundry Agent with system prompt + tools |
| 2 | `deploy_monitoring.py` | Deploys anomaly rule definitions & creates FACT_INCIDENTS table |
| 3 | `deploy_trigger.py` | Creates Fabric Notebook + Data Pipeline for scheduled execution |

## Step 3: Verify Deployment

```bash
# Check agent was created
python tools/validate_deployment.py --check foundry-agent

# Run anomaly detection manually (one-shot, no scheduling)
python deploy/deploy_monitoring.py --test-run

# Invoke agent with a sample alert
python tests/test_foundry_agent.py
```

## Step 4: Test End-to-End

Inject anomalous telemetry and verify the full pipeline:

```bash
# This ingests a temperature reading of 1200°C (exceeds 1100 threshold)
python tests/test_e2e_pipeline.py
```

Expected output:
1. KQL anomaly query detects temperature exceedance
2. AlertPayload constructed with equipment context
3. Foundry Agent invoked → returns incident analysis
4. IncidentReport persisted to FACT_INCIDENTS table
5. Test queries FACT_INCIDENTS to verify the row exists

## Individual Deployments

Deploy components independently:

```bash
# Foundry Agent only
python deploy/deploy_foundry_agent.py

# Monitoring rules + FACT_INCIDENTS table only
python deploy/deploy_monitoring.py

# Trigger pipeline only (requires agent + monitoring already deployed)
python deploy/deploy_trigger.py
```

## Configuration Tuning

### Adjust thresholds

Edit `config.json` `monitoring.thresholds` and re-deploy:
```bash
python deploy/deploy_monitoring.py  # Updates anomaly rule definitions
```

### Change schedule

Edit `config.json` `monitoring.scheduleMinutes` and re-deploy:
```bash
python deploy/deploy_trigger.py  # Updates Data Pipeline schedule
```

### Disable monitoring

Set `monitoring.enabled` to `false` in `config.json`:
```bash
python deploy/deploy_trigger.py  # Pauses the Data Pipeline
```

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Agent not responding | Verify `foundryAgent.projectEndpoint` is correct; run `az login` to refresh credentials |
| No anomalies detected | Check KQL tables have recent data (`SensorTelemetry \| count`); verify thresholds aren't too permissive |
| Pipeline not running | Check `monitoring.pipelineId` in config.json; verify Fabric capacity is not paused |
| FACT_INCIDENTS not populated | Check Pipeline run history in Fabric portal; verify Lakehouse write permissions |
| Agent returns generic responses | Verify ontology is deployed and GQL queries work; check system prompt includes domain context |

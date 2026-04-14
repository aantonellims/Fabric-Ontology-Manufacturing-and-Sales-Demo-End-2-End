# Ontology-Manuf Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-04-12

## Active Technologies
- Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), Fabric REST API (`/workspaces/`, `/items/`, KQL Management API), Ontology GQL API (002-operations-agent)
- Fabric Eventhouse/KQL (read — anomaly source), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table) (002-operations-agent)
- Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`), Ontology GQL API, Power Automate (Fabric Activator connector + HTTP action) (002-operations-agent)
- Fabric Eventhouse/KQL (read — monitored by Operations Agent), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table) (002-operations-agent)
- Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), `azure-functions` (Azure Functions runtime v4 Python), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`, KQL Management API), Ontology GQL API (002-operations-agent)
- Fabric Eventhouse/KQL (read — anomaly source, telemetry queries), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table) (002-operations-agent)
- Fabric Eventhouse/KQL (read — monitored by Operations Agent), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table, P3) (002-operations-agent)
- Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-identity` (DefaultAzureCredential), `azure-kusto-data` + `azure-kusto-ingest` (simulator), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`) (003-rti-dashboard-simulator)
- Fabric Eventhouse/KQL (read+write — SensorTelemetry, EquipmentStatus, ProductionMetrics, Alerts tables), Fabric Lakehouse (read-only — FACT_INCIDENTS for optional P2 panel) (003-rti-dashboard-simulator)
- Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-identity` (DefaultAzureCredential), `azure-ai-projects` (Foundry Agent SDK), `azure-kusto-data` + `azure-kusto-ingest` (truck simulator), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`, KQL Management API), Ontology GQL API (004-sales-domain-logistics)
- Fabric Lakehouse (5 new Delta tables, additive), Fabric Eventhouse/KQL (1 new TruckTelemetry table, additive) (004-sales-domain-logistics)

- PowerShell 7+, Python 3.11+ + Microsoft Fabric REST API, `az cli`, `azure-identity`, Fabric Lakehouse API, KQL Management API, Ontology API, Data Agent API (main)

## Project Structure

```text
deploy/          # Core deployment scripts (PowerShell + Python)
deploy/archive/  # One-time fix scripts (historical)
tools/           # Utility & inspection scripts
ontologies/      # SaintGobain ontology config, data, definitions
tests/           # Validation & test suites
specs/           # Feature specifications, plans, tasks
.specify/        # Spec-kit configuration & templates
.github/         # Copilot agents, prompts, instructions
```

## Commands

python deploy/deploy_data_agent.py; python deploy/ingest_sample_telemetry.py; python tools/inspect_agent.py; python tools/validate_deployment.py

## Code Style

PowerShell 7+, Python 3.11+: Follow standard conventions. Use DefaultAzureCredential for auth. No single quotes in KQL inline ingest CSV values.

## Recent Changes
- 004-sales-domain-logistics: Added Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-identity` (DefaultAzureCredential), `azure-ai-projects` (Foundry Agent SDK), `azure-kusto-data` + `azure-kusto-ingest` (truck simulator), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`, KQL Management API), Ontology GQL API
- 003-rti-dashboard-simulator: Added Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-identity` (DefaultAzureCredential), `azure-kusto-data` + `azure-kusto-ingest` (simulator), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`)
- 002-operations-agent: Added Python 3.11+ (primary), PowerShell 7+ (orchestration) + `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`)



<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->

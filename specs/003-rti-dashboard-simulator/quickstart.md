# Quickstart: Real-Time Operations Dashboard + Live Telemetry Simulator

**Feature**: 003-rti-dashboard-simulator | **Date**: 2026-04-10

## Prerequisites

1. **Feature 001 deployed**: KQL Database (`SG_ManufacturingEventhouse`) with all tables (SensorTelemetry, EquipmentStatus, ProductionMetrics, Alerts) created and ingestion working.
2. **Python 3.11+** with packages:
   ```
   pip install azure-identity azure-kusto-data azure-kusto-ingest
   ```
3. **Azure CLI authenticated**: `az login` (for DefaultAzureCredential)
4. **Fabric workspace access**: Contributor role on `SG-Manufacturing-Ontology` workspace
5. **Config populated**: `ontologies/SaintGobain/config.json` has `workspace.id`, `kqlDatabase.queryServiceUri`, `kqlDatabase.name`

## Step 1: Deploy the KQL Dashboard

### Option A: PowerShell Wrapper (Recommended)

```powershell
.\deploy\Deploy-RTIDashboard.ps1
```

### Option B: Python Script Directly

```bash
python deploy/deploy_rti_dashboard.py
```

**What happens**:
- Reads dashboard definition from `ontologies/SaintGobain/dashboard/dashboard-definition.json`
- Checks if `SG-RTI-Dashboard` already exists in the workspace
- Creates or updates the KQL Dashboard item via Fabric REST API
- Saves the dashboard item ID to `config.json` → `dashboard.id`

**Verify**:
- Open the Fabric portal → workspace `SG-Manufacturing-Ontology`
- The `SG-RTI-Dashboard` item should appear
- Open it — if sample data exists from 001, panels should render data

## Step 2: Start the Telemetry Simulator

### Option A: PowerShell Wrapper

```powershell
.\deploy\Start-TelemetrySimulator.ps1 -OntologyPath "ontologies\SaintGobain"
```

### Option B: Python Script Directly

```bash
python ontologies/SaintGobain/simulator/telemetry_simulator.py
```

The simulator reads all configuration from `config.json` by default. CLI overrides are available:

```bash
# Custom config path
python ontologies/SaintGobain/simulator/telemetry_simulator.py --config ontologies/SaintGobain/config.json

# Override interval for faster demo
python ontologies/SaintGobain/simulator/telemetry_simulator.py --interval 10 --anomaly-interval 5
```

**What happens**:
- Loads sensor/equipment metadata from CSV files
- Generates telemetry for 20 sensors every 30 seconds (default)
- Generates equipment status for 18 equipment items
- Generates production metrics for 12 lines
- Injects one anomaly every 10 minutes, cycling: temperature → fault → OEE → maintenance
- Writes an Alert row for each anomaly

**Log output** (example):
```
=== SG Manufacturing Telemetry Simulator ===
  Cluster:  https://trd-avnf7am1q6yqb4mnwk.z2.kusto.fabric.microsoft.com
  Database: SG_ManufacturingEventhouse
  Interval: 30s (telemetry), 10min (anomaly)
  Sensors:  20 | Equipment: 18 | Lines: 12

[14:30:00] Tick 1: 20 sensor, 18 equip, 12 line rows ingested
[14:30:30] Tick 2: 20 sensor, 18 equip, 12 line rows ingested
...
[14:40:00] Tick 20: ANOMALY [1/4] temperature — SG-SN-015 = 1250°C (threshold: 1100)
[14:40:00] Tick 20: 20 sensor, 18 equip, 12 line rows ingested
...
[14:50:00] Tick 40: ANOMALY [2/4] fault — SG-EQ-004 = Fault
```

**Stop**: Press `Ctrl+C` for graceful shutdown.

## Step 3: View Dashboard

1. Open the Fabric portal: https://app.fabric.microsoft.com
2. Navigate to workspace `SG-Manufacturing-Ontology`
3. Open `SG-RTI-Dashboard`
4. Panels:
   - **Live Telemetry**: Time-series chart of sensor readings (select time range: 1h, 6h, 24h)
   - **Equipment Health Scorecard**: Color-coded grid (green=Operating, red=Fault, amber=Maintenance)
   - **Alert Timeline**: Chronological list of anomaly alerts with severity
   - **OEE Benchmarking**: Bar chart of OEE per production line with 75% threshold line

Dashboard auto-refreshes approximately every 60 seconds.

## Step 4: Validate (Optional)

### Run Dashboard Validation

```bash
python tests/test_dashboard.py
```

Verifies: dashboard exists in workspace, tile queries return valid results.

### Run Simulator Validation

```bash
python tests/test_simulator.py
```

Verifies: config parsing, value generation ranges, anomaly cycle rotation.

### End-to-End Check

With the simulator running for at least 10 minutes:

```bash
# Check for recent telemetry
python tests/test_dashboard.py --check-data

# Check for anomaly alerts
python tests/test_dashboard.py --check-alerts
```

## Step 5: Integration with Operations Agent (Optional)

If feature 002-operations-agent is deployed:

1. Start the simulator (Step 2)
2. Wait for the first anomaly at the 10-minute mark
3. The Operations Agent should detect the anomaly within its evaluation cycle (1-5 minutes)
4. Check the Operations Agent logs or Power Automate run history for the triggered action
5. The Foundry Agent (if wired) should produce an analysis response

**Note**: The simulator and dashboard work independently of the Operations Agent. The Operations Agent integration is optional bonus functionality.

## Configuration Reference

All configuration is in `ontologies/SaintGobain/config.json`. New sections added by this feature:

```json
{
    "simulator": {
        "telemetry_interval_seconds": 30,
        "anomaly_interval_minutes": 10,
        "sensor_ids": null,
        "enabled_anomaly_types": ["temperature", "fault", "oee", "maintenance"],
        "anomaly_targets": {
            "temperature": { "sensorId": "SG-SN-015", "value": 1250 },
            "fault": { "equipmentId": "SG-EQ-004" },
            "oee": { "lineId": "SG-LN-001", "value": 0.48 },
            "maintenance": { "equipmentId": "SG-EQ-008" }
        }
    },
    "dashboard": {
        "id": null,
        "displayName": "SG-RTI-Dashboard"
    }
}
```

| Setting | Default | Description |
|---------|---------|-------------|
| `simulator.telemetry_interval_seconds` | 30 | Seconds between normal telemetry batches |
| `simulator.anomaly_interval_minutes` | 10 | Minutes between anomaly injections |
| `simulator.sensor_ids` | null (all 20) | Restrict to subset of sensor IDs |
| `simulator.enabled_anomaly_types` | all 4 | Which anomaly types to cycle |
| `simulator.anomaly_targets.*` | see above | Target entities for each anomaly type |
| `dashboard.id` | null | Auto-populated after first deploy |
| `dashboard.displayName` | SG-RTI-Dashboard | Dashboard name in workspace |

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| "Authentication failed" on simulator start | Azure CLI session expired | Run `az login` |
| Dashboard panels show "No data" | No telemetry in KQL tables | Run simulator for 1+ minutes, then refresh dashboard |
| Dashboard not found in workspace | Deploy script not run | Run `deploy/deploy_rti_dashboard.py` |
| Anomalies not appearing on Alert Timeline | Anomaly interval not yet elapsed | Wait 10 minutes (default interval) |
| Simulator crashes with import error | Missing packages | `pip install -r ontologies/SaintGobain/simulator/requirements.txt` |
| "Streaming ingestion failed" warnings | Streaming not enabled or rate limited | Check Eventhouse streaming policy; reduce interval |

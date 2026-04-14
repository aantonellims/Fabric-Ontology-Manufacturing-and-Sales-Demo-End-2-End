# Operations Agent Critical Learnings

## DO NOT re-deploy Operations Agent via API
- `deploy/deploy_operations_agent.py` should only be used for **initial creation**
- Fabric REST API `updateDefinition` wipes: playbook, action connection, recipient, shouldRun
- After initial deploy, all updates must be done in Fabric portal

## Power Automate Parameter Mapping
- Parameters accessed via `triggerBody()?['inputFields']` (not top-level)
- Instructions must explicitly map columns to parameters
- Without explicit mapping, playbook sends empty values

## Testing - Recommended Sensor
**Use SG-SN-015 (Autoclave Temperature) for temperature tests** — it is confirmed to resolve correctly via the Fabric Data Agent.

Other sensors with hierarchy resolution issues:
- SG-SN-001 (Bath Temperature Top) — fails to resolve
- SG-SN-003 (Tin Level) — partial resolution
- SG-SN-005 (Lehr Zone 1 Temp) — fails to resolve

## Valid IDs
- Sensors: SG-SN-001 to SG-SN-020 (see `ontologies/SaintGobain/data/sensors.csv`)
- Equipment: SG-EQ-001 to SG-EQ-018 (see `ontologies/SaintGobain/data/equipment.csv`)
- Lines: SG-LN-001 to SG-LN-012
- Use `tests/inject_anomalies.py` for anomaly injection
- Use `tests/quick_check.py` to verify agent state
- Operations Agent eval cycle: 1-5 minutes

## KQL Inline Ingest Schemas
- SensorTelemetry: SensorId, Timestamp, Value, Unit, Quality
- EquipmentStatus: EquipmentId, Timestamp, Status, RunHours, CycleCount
- ProductionMetrics: LineId, Timestamp, OutputUnits, DefectRate, OEE

## Foundry Agent
- `fabric_dataagent_preview` resolves ontology hierarchy: Sensor → Equipment → Line → Plant
- 8 KB articles in vector store (KB-001 to KB-008)
- System prompt includes cost tables (€/hr) and cascading failure detection

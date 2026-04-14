"""Deploy Operations Agent V2 — monitors KQL + triggers V2 Foundry Agent with sales impact.

Extends the V1 Operations Agent with:
  - Same 3 monitoring rules (temperature, equipment fault, low OEE)
  - Extended alert action with business impact context
  - Goals that include sales/logistics impact assessment
  - Triggers V2 Foundry Agent which performs revenue-at-risk analysis

Creates SG-OperationsAgent-V2 alongside V1 (does NOT modify V1).

Usage:
    python deploy/deploy_operations_agent_v2.py
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fabric_helpers import (
    get_fabric_token,
    get_fabric_headers,
    b64_encode,
    create_or_update_item,
)
from config_validation import (
    get_thresholds_with_defaults,
)

CONFIG_PATH = "ontologies/SaintGobain/config.json"


def build_instructions_v2(thresholds):
    temp_max = thresholds["temperature_max"]
    oee_min = thresholds["oee_min"]
    fault_statuses = thresholds["fault_statuses"]
    fault_statuses_str = ", ".join(f"'{s}'" for s in fault_statuses)

    return f"""Monitor these 3 rules and trigger the Alert Foundry Agent V2 action for each.

Rule 1 - Temperature: When SensorTelemetry column Value exceeds {temp_max}, trigger Alert Foundry Agent V2 with EquipmentId set to the SensorId column value, AnomalyType set to temperature_exceedance, Value set to the Value column value, Threshold set to {temp_max}, Severity set to critical.

Rule 2 - Equipment Fault: When EquipmentStatus column OperatingStatus equals {fault_statuses_str}, trigger Alert Foundry Agent V2 with EquipmentId set to the EquipmentId column value, AnomalyType set to equipment_fault, Value set to the OperatingStatus column value, Threshold set to Operating, Severity set to high.

Rule 3 - Low OEE: When ProductionMetrics column Efficiency is below {oee_min}, trigger Alert Foundry Agent V2 with EquipmentId set to the LineId column value, AnomalyType set to oee_below_target, Value set to the Efficiency column value, Threshold set to {oee_min}, Severity set to high.

For every alert, include the PlantContext parameter with the plant name where the anomaly occurred. This allows the Foundry Agent V2 to immediately assess business impact (affected customers, revenue at risk, and active shipments/trucks)."""


def build_configurations_v2(config):
    thresholds = get_thresholds_with_defaults(config)
    kql_database_id = config["kqlDatabase"]["id"]
    workspace_id = config["workspace"]["id"]
    should_run = config.get("operationsAgentV2", {}).get("shouldRun", True)

    goals = """Minimize unplanned equipment downtime across all 5 Saint-Gobain manufacturing plants.
Prevent cascading failures by detecting early warning signals in sensor telemetry.
Maintain production quality standards with OEE above 75% and yield above 85%.
Alert operations teams immediately when equipment enters Fault or Maintenance status.
Monitor furnace and process temperatures to prevent thermal damage.
Assess business impact of anomalies including affected customers, revenue at risk, and active shipments.
Prioritize alerts affecting Platinum-tier customers or high-value orders.
Track logistics impact — identify trucks carrying shipments from affected plants."""

    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/operationsAgents/definition/1.0.0/schema.json",
        "configuration": {
            "goals": goals,
            "instructions": build_instructions_v2(thresholds),
            "dataSources": {
                "kqlTelemetry": {
                    "id": kql_database_id,
                    "type": "KustoDatabase",
                    "workspaceId": workspace_id,
                }
            },
            "actions": {
                "alertFoundryAgentV2": {
                    "kind": "PowerAutomateAction",
                    "displayName": "Alert Foundry Agent V2",
                    "description": "Triggers Power Automate flow to invoke Foundry Agent V2 for intelligent analysis with sales/logistics business impact assessment",
                    "parameters": [
                        {"name": "EquipmentId", "description": "ID of the affected equipment or sensor"},
                        {"name": "AnomalyType", "description": "Type of anomaly: temperature_exceedance, equipment_fault, oee_below_target"},
                        {"name": "Value", "description": "Current metric value that breached the threshold"},
                        {"name": "Threshold", "description": "Threshold that was breached"},
                        {"name": "Severity", "description": "Alert severity (low/medium/high/critical)"},
                        {"name": "PlantContext", "description": "Plant name where anomaly occurred, for business impact lookup"},
                    ],
                }
            },
        },
        "shouldRun": should_run,
    }


def main():
    print("=" * 60)
    print("Deploying Operations Agent V2 (Sales & Logistics Impact)")
    print("=" * 60)

    print("\n[1/4] Loading config...")
    config = json.load(open(CONFIG_PATH))
    thresholds = get_thresholds_with_defaults(config)
    print(f"  Thresholds: temp>{thresholds['temperature_max']}, OEE<{thresholds['oee_min']}")

    print("\n[2/4] Building V2 configuration...")
    configurations = build_configurations_v2(config)

    print("\n[3/4] Authenticating...")
    token = get_fabric_token()
    headers = get_fabric_headers(token)

    print("\n[4/4] Creating/updating Operations Agent V2...")
    workspace_id = config["workspace"]["id"]
    display_name = config.get("operationsAgentV2", {}).get("displayName", "SG-OperationsAgent-V2")
    api_base = config.get("apiBase", "https://api.fabric.microsoft.com/v1")

    definition_parts = [
        {
            "path": "Configurations.json",
            "payload": b64_encode(configurations),
            "payloadType": "InlineBase64",
        }
    ]

    item_id, was_created = create_or_update_item(
        workspace_id=workspace_id,
        item_type="OperationsAgent",
        display_name=display_name,
        definition_parts=definition_parts,
        headers=headers,
        api_base=api_base,
        description="V2 Operations Agent — monitors KQL telemetry, triggers Foundry Agent V2 with sales/logistics business impact analysis",
        definition_format="OperationsAgentV1",
        skip_inline_definition=True,
    )

    if item_id:
        config.setdefault("operationsAgentV2", {})["id"] = item_id
        config["operationsAgentV2"]["displayName"] = display_name
        with open(CONFIG_PATH, "w") as f:
            json.dump(config, f, indent=4)
        action = "Created" if was_created else "Updated"
        print(f"\n✓ {action}: {display_name} ({item_id})")
    else:
        print("\n✗ Failed")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("Operations Agent V2 Deployed")
    print("=" * 60)
    print(f"  Agent: {display_name}")
    print(f"  V2 additions:")
    print(f"    - PlantContext parameter for business impact lookup")
    print(f"    - Goals include revenue-at-risk and Platinum customer priority")
    print(f"    - Triggers V2 Foundry Agent (with KB-009 + KB-010)")
    print(f"\n  Next steps:")
    print(f"    1. Configure Power Automate Flow 2 → V2 Foundry Agent")
    print(f"    2. Publish Data Agent V2 in Fabric portal")
    print(f"    3. Connect Fabric tool in Foundry portal")


if __name__ == "__main__":
    main()

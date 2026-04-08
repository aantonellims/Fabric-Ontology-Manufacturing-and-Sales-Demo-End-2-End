"""Deploy Fabric Operations Agent to monitor KQL telemetry and trigger Power Automate actions.

This script is part of the three-tier agentic architecture:
  Tier 1: Fabric Operations Agent (this script) — monitors KQL, triggers Power Automate
  Tier 2: Power Automate flow — bridges to Foundry Agent via HTTP POST
  Tier 3: Foundry Agent — intelligent analysis with Data Agent + KB tools

The Operations Agent:
  - Monitors SensorTelemetry, EquipmentStatus, and ProductionMetrics tables in KQL
  - Detects 5 anomaly types: temperature_exceedance, excessive_downtime, oee_below_target,
    equipment_fault, yield_below_target
  - Triggers a PowerAutomateAction with alert parameters (EquipmentId, AnomalyType, Value,
    Threshold, Severity)
  - Optionally sends Teams notifications to a configured recipient

Usage:
    python deploy/deploy_operations_agent.py

Configuration:
    - Reads from ontologies/SaintGobain/config.json
    - Requires: workspace.id, kqlDatabase.id
    - Optional: operationsAgent.thresholds, operationsAgent.recipientUserId

Idempotent: Creates new agent if not found, updates existing agent if found by displayName.
"""

import json
import sys
from pathlib import Path

# Add deploy directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fabric_helpers import (
    get_fabric_token,
    get_fabric_headers,
    b64_encode,
    create_or_update_item,
)
from config_validation import (
    validate_for_operations_agent,
    get_thresholds_with_defaults,
    ConfigValidationError,
)


def load_config(config_path: str = "ontologies/SaintGobain/config.json") -> dict:
    """Load and return the config.json file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(config: dict, config_path: str = "ontologies/SaintGobain/config.json") -> None:
    """Save the config.json file."""
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)


def build_instructions(thresholds: dict) -> str:
    """Build the natural-language monitoring instructions with threshold values.
    
    Args:
        thresholds: Dict with temperature_max, downtime_max_minutes, oee_min, 
                   yield_min, fault_statuses
    
    Returns:
        Monitoring instructions string for Operations Agent
    """
    temp_max = thresholds["temperature_max"]
    downtime_max = thresholds["downtime_max_minutes"]
    oee_min = thresholds["oee_min"]
    yield_min = thresholds["yield_min"]
    fault_statuses = thresholds["fault_statuses"]
    fault_statuses_str = ", ".join(f"'{s}'" for s in fault_statuses)
    
    return f"""You are monitoring a Saint-Gobain glass and building materials manufacturing operation with 5 plants, 12 production lines, 18 pieces of equipment, and 20 sensors.

Monitor the following KQL tables in the connected database:

1. **SensorTelemetry** — columns: SensorId, Timestamp, Value, Unit, Quality
   Alert when Value > {temp_max} for temperature sensors.
   Temperature sensors: SG-SN-001, SG-SN-002, SG-SN-005, SG-SN-011, SG-SN-016, SG-SN-019.
   Severity: high if > {temp_max}, critical if > {int(temp_max * 1.1)}.

2. **EquipmentStatus** — columns: EquipmentId, Timestamp, Status, RunHours, CycleCount
   Alert when Status is {fault_statuses_str}.
   Alert when non-Operating duration exceeds {downtime_max} minutes.

3. **ProductionMetrics** — columns: LineId, Timestamp, OutputUnits, DefectRate, OEE
   Alert when OEE < {oee_min}.
   Alert when yield (1 - DefectRate) < {yield_min}.

When you detect an anomaly, trigger the Power Automate action with:
- EquipmentId (or SensorId/LineId mapped to its parent equipment)
- AnomalyType (one of: temperature_exceedance, excessive_downtime, oee_below_target, equipment_fault, yield_below_target)
- Value (the triggering metric value)
- Threshold (the configured threshold that was breached)
- Severity (low, medium, high, or critical based on deviation)

Also send a Teams notification to the configured recipient with a concise summary of the anomaly."""


def build_configurations_json(config: dict) -> dict:
    """Build the Configurations.json for the Operations Agent.

    Uses the flat schema format that the current Fabric REST API accepts:
      - goals: array of strings (business objectives)
      - instructions: string (monitoring rules)
      - dataSources: array of { type, databaseId }
      - actions: array of { kind, displayName, parameters }
      - shouldRun: boolean

    Note: The official item-definitions docs describe a nested 'configuration' wrapper
    with dictionary-based dataSources/actions, but the current API (April 2026) returns
    HTTP 500 with that format. The flat format is what the API accepts at create time.
    """
    thresholds = get_thresholds_with_defaults(config)
    kql_database_id = config["kqlDatabase"]["id"]
    ops_config = config.get("operationsAgent", {})
    recipient_user_id = ops_config.get("recipientUserId")
    should_run = ops_config.get("shouldRun", True)

    configurations = {
        "goals": [
            "Minimize unplanned equipment downtime across all 5 Saint-Gobain manufacturing plants",
            "Prevent cascading failures by detecting early warning signals in sensor telemetry",
            "Maintain production quality standards with OEE above 75% and yield above 85%",
            "Alert operations teams immediately when equipment enters Fault or Maintenance status",
            "Monitor furnace and process temperatures to prevent thermal damage"
        ],
        "instructions": build_instructions(thresholds),
        "dataSources": [
            {
                "type": "KustoDatabase",
                "databaseId": kql_database_id
            }
        ],
        "actions": [
            {
                "kind": "PowerAutomateAction",
                "displayName": "Alert Foundry Agent",
                "parameters": {
                    "EquipmentId": {"type": "string"},
                    "AnomalyType": {"type": "string"},
                    "Value": {"type": "number"},
                    "Threshold": {"type": "number"},
                    "Severity": {"type": "string"}
                }
            }
        ],
        "shouldRun": should_run
    }

    # Add recipient if configured (email or user ID)
    if recipient_user_id:
        configurations["recipient"] = recipient_user_id

    return configurations


def main():
    """Deploy the Fabric Operations Agent."""
    print("=" * 60)
    print("Deploying Fabric Operations Agent")
    print("=" * 60)
    
    # Load config
    config_path = "ontologies/SaintGobain/config.json"
    print(f"\n[1/5] Loading config from {config_path}...")
    config = load_config(config_path)
    
    # Validate config
    print("[2/5] Validating configuration...")
    try:
        validate_for_operations_agent(config)
        print("      ✓ Configuration valid")
    except ConfigValidationError as e:
        print(f"      ✗ Configuration error: {e}")
        sys.exit(1)
    
    # Build Configurations.json
    print("[3/5] Building Configurations.json...")
    configurations = build_configurations_json(config)
    thresholds = get_thresholds_with_defaults(config)
    print(f"      Thresholds: temperature_max={thresholds['temperature_max']}, "
          f"oee_min={thresholds['oee_min']}, yield_min={thresholds['yield_min']}")
    
    # Get Fabric token
    print("[4/5] Authenticating to Fabric REST API...")
    token = get_fabric_token()
    headers = get_fabric_headers(token)
    
    # Create or update Operations Agent
    print("[5/5] Creating/updating Operations Agent...")
    workspace_id = config["workspace"]["id"]
    ops_config = config.get("operationsAgent", {})
    display_name = ops_config.get("displayName", "SG-OperationsAgent")
    api_base = config.get("apiBase", "https://api.fabric.microsoft.com/v1")
    
    definition_parts = [
        {
            "path": "Configurations.json",
            "payload": b64_encode(configurations),
            "payloadType": "InlineBase64"
        }
    ]

    item_id, was_created = create_or_update_item(
        workspace_id=workspace_id,
        item_type="OperationsAgent",
        display_name=display_name,
        definition_parts=definition_parts,
        headers=headers,
        api_base=api_base,
        description="Monitors KQL telemetry for Saint-Gobain manufacturing anomalies and triggers Power Automate alerts.",
    )
    
    # Save item ID to config
    if item_id:
        config.setdefault("operationsAgent", {})["id"] = item_id
        save_config(config, config_path)
        action = "Created" if was_created else "Updated"
        print(f"\n✓ {action} Operations Agent: {display_name} ({item_id})")
        print(f"  Saved to config.json → operationsAgent.id")
    else:
        print("\n✗ Failed to get item ID from response")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Next steps:")
    print("  1. Configure Power Automate flow (see quickstart.md Step 6)")
    print("  2. Deploy Foundry Agent: python deploy/deploy_foundry_agent.py")
    print("  3. Verify: python tests/test_operations_agent.py")
    print("=" * 60)


if __name__ == "__main__":
    main()

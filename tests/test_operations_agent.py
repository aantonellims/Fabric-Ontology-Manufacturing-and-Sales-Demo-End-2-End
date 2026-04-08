"""Verify Fabric Operations Agent deployment.

This test script:
  1. Loads config.json for workspace ID and Operations Agent ID
  2. Verifies the item exists and type is OperationsAgent
  3. Retrieves and decodes Configurations.json
  4. Validates goals, dataSources, and actions structure
  5. Verifies threshold values appear in instructions

Usage:
    python tests/test_operations_agent.py
"""

import json
import sys
from pathlib import Path

# Add deploy directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "deploy"))

from fabric_helpers import (
    get_fabric_token,
    get_fabric_headers,
    fabric_get,
    get_item_definition,
    b64_decode,
)
from config_validation import get_thresholds_with_defaults


def load_config(config_path: str = "ontologies/SaintGobain/config.json") -> dict:
    """Load and return the config.json file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_operations_agent():
    """Run all Operations Agent verification tests."""
    print("=" * 60)
    print("Testing Fabric Operations Agent Deployment")
    print("=" * 60)
    
    results = []
    
    # Load config
    print("\n[1/4] Loading configuration...")
    config = load_config()
    
    workspace_id = config.get("workspace", {}).get("id")
    if not workspace_id:
        print("      ✗ Missing workspace.id in config.json")
        return False
    
    ops_config = config.get("operationsAgent", {})
    item_id = ops_config.get("id")
    if not item_id:
        print("      ✗ Missing operationsAgent.id in config.json")
        print("      → Run 'python deploy/deploy_operations_agent.py' first")
        return False
    
    print(f"      Workspace: {workspace_id}")
    print(f"      Operations Agent ID: {item_id}")
    
    # Get Fabric token
    print("\n[2/4] Authenticating...")
    token = get_fabric_token()
    headers = get_fabric_headers(token)
    api_base = config.get("apiBase", "https://api.fabric.microsoft.com/v1")
    
    # Verify item exists
    print("\n[3/4] Verifying item exists...")
    try:
        item_url = f"{api_base}/workspaces/{workspace_id}/items/{item_id}"
        item = fabric_get(item_url, headers)
        
        if item.get("type") == "OperationsAgent":
            print(f"      ✓ Item exists: {item.get('displayName')}")
            print(f"      ✓ Type: OperationsAgent")
            results.append(("Item exists", True))
        else:
            print(f"      ✗ Wrong item type: {item.get('type')}")
            results.append(("Item exists", False))
            return False
    except Exception as e:
        print(f"      ✗ Failed to get item: {e}")
        results.append(("Item exists", False))
        return False
    
    # Get and validate definition
    print("\n[4/4] Validating Configurations.json...")
    try:
        definition = get_item_definition(workspace_id, item_id, headers, api_base)
        parts = definition.get("definition", {}).get("parts", [])
        
        config_part = None
        for part in parts:
            if part.get("path") == "Configurations.json":
                config_part = part
                break
        
        if not config_part:
            print("      ✗ Configurations.json not found in definition")
            results.append(("Definition valid", False))
        else:
            payload = config_part.get("payload", "")
            configurations = b64_decode(payload)
            
            # Validate goals
            goals = configurations.get("goals", [])
            if len(goals) >= 1:
                print(f"      ✓ Goals: {len(goals)} objectives defined")
                results.append(("Goals defined", True))
            else:
                print("      ✗ No goals defined")
                results.append(("Goals defined", False))
            
            # Validate dataSources
            data_sources = configurations.get("dataSources", [])
            if len(data_sources) == 1 and data_sources[0].get("type") == "KustoDatabase":
                print(f"      ✓ Data source: KustoDatabase ({data_sources[0].get('databaseId')[:8]}...)")
                results.append(("Data source", True))
            else:
                print("      ✗ Invalid dataSources configuration")
                results.append(("Data source", False))
            
            # Validate actions
            actions = configurations.get("actions", [])
            if len(actions) >= 1 and actions[0].get("kind") == "PowerAutomateAction":
                params = actions[0].get("parameters", {})
                expected_params = ["EquipmentId", "AnomalyType", "Value", "Threshold", "Severity"]
                has_all_params = all(p in params for p in expected_params)
                if has_all_params:
                    print(f"      ✓ Action: PowerAutomateAction with 5 parameters")
                    results.append(("Action parameters", True))
                else:
                    print(f"      ✗ Missing action parameters")
                    results.append(("Action parameters", False))
            else:
                print("      ✗ Invalid actions configuration")
                results.append(("Action parameters", False))
            
            # Validate thresholds in instructions
            instructions = configurations.get("instructions", "")
            thresholds = get_thresholds_with_defaults(config)
            
            threshold_checks = [
                (str(thresholds["temperature_max"]), "temperature_max"),
                (str(thresholds["downtime_max_minutes"]), "downtime_max_minutes"),
                (str(thresholds["oee_min"]), "oee_min"),
                (str(thresholds["yield_min"]), "yield_min"),
            ]
            
            all_thresholds_present = True
            for value, name in threshold_checks:
                if value in instructions:
                    print(f"      ✓ Threshold {name}={value} in instructions")
                else:
                    print(f"      ✗ Threshold {name}={value} NOT in instructions")
                    all_thresholds_present = False
            
            results.append(("Thresholds in instructions", all_thresholds_present))
            
    except Exception as e:
        print(f"      ✗ Failed to validate definition: {e}")
        results.append(("Definition valid", False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")
    
    print(f"\nResult: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✓ Operations Agent deployment VERIFIED")
        return True
    else:
        print("\n✗ Operations Agent deployment has issues")
        return False


if __name__ == "__main__":
    success = test_operations_agent()
    sys.exit(0 if success else 1)

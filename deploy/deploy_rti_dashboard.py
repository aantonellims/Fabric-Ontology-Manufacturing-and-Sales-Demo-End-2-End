"""
Deploy RTI Dashboard to Microsoft Fabric workspace.

Creates or updates a KQL Dashboard item with 4 tiles:
  - Live Sensor Telemetry (time-series line chart)
  - Equipment Health Scorecard (multi-stat grid)
  - Alert Timeline (table with severity colors)
  - OEE by Production Line (column chart with threshold)

Usage:
    python deploy/deploy_rti_dashboard.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fabric_helpers import (
    get_fabric_token,
    get_fabric_headers,
    b64_encode,
    create_or_update_item,
)

CONFIG_PATH = "ontologies/SaintGobain/config.json"
DASHBOARD_DEF_PATH = "ontologies/SaintGobain/dashboard/dashboard-definition.json"


def main():
    print("=" * 60)
    print("Deploying RTI Dashboard")
    print("=" * 60)

    # Load config
    print("\n[1/4] Loading config...")
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    workspace_id = config["workspace"]["id"]
    kql_db_id = config["kqlDatabase"]["id"]
    query_uri = config["kqlDatabase"]["queryServiceUri"]
    db_name = config["kqlDatabase"]["name"]
    dashboard_cfg = config.get("dashboard", {})
    display_name = dashboard_cfg.get("displayName", "SG-RTI-Dashboard")
    existing_id = dashboard_cfg.get("id")

    print(f"      Workspace: {workspace_id}")
    print(f"      Dashboard: {display_name}")

    # Load and resolve dashboard definition
    print("\n[2/4] Loading dashboard definition...")
    with open(DASHBOARD_DEF_PATH, "r", encoding="utf-8") as f:
        definition_text = f.read()

    # Resolve template variables
    definition_text = definition_text.replace("{{kqlDatabaseId}}", kql_db_id)
    definition_text = definition_text.replace("{{queryServiceUri}}", query_uri)
    definition_text = definition_text.replace("{{databaseName}}", db_name)

    definition_json = json.loads(definition_text)
    tile_count = len(definition_json.get("pages", [{}])[0].get("tiles", []))
    print(f"      Tiles: {tile_count}")
    print(f"      Auto-refresh: {definition_json.get('autoRefresh', {}).get('defaultRefreshRate', 'N/A')}")

    # Authenticate
    print("\n[3/4] Authenticating...")
    token = get_fabric_token()
    headers = get_fabric_headers(token)

    # Build definition parts
    definition_parts = [
        {
            "path": "RealTimeDashboard.json",
            "payload": b64_encode(definition_json),
            "payloadType": "InlineBase64",
        }
    ]

    # Deploy
    print("\n[4/4] Deploying dashboard...")
    result = create_or_update_item(
        workspace_id=workspace_id,
        item_type="KQLDashboard",
        display_name=display_name,
        definition_parts=definition_parts,
        headers=headers,
    )
    # create_or_update_item returns (item_id, is_new)
    item_id = result[0] if isinstance(result, tuple) else result

    # Save dashboard ID to config
    if "dashboard" not in config:
        config["dashboard"] = {}
    config["dashboard"]["id"] = item_id
    config["dashboard"]["displayName"] = display_name
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

    print(f"\n✓ Dashboard deployed: {display_name} ({item_id})")
    print(f"  Saved to config.json → dashboard.id")
    print(f"\n  Open in Fabric Portal:")
    print(f"  https://app.fabric.microsoft.com/groups/{workspace_id}/dashboards/{item_id}")


if __name__ == "__main__":
    main()

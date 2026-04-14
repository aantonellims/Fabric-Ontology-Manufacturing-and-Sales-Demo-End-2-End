"""End-to-end pipeline validation: Telemetry → Operations Agent → Power Automate → Foundry Agent.

This test script:
  1. Ingests a high-temperature telemetry row to KQL (triggers the Operations Agent)
  2. Provides instructions to check Teams notification and Power Automate run history
  3. Optionally invokes the Foundry Agent directly as a shortcut validation
  4. Reports expected latency and next steps

Usage:
    python tests/test_e2e_pipeline.py

Full chain of events:
  1. SensorTelemetry row with Temperature=1200°C ingested
  2. Operations Agent detects anomaly in next evaluation cycle (1-5 min)
  3. Operations Agent sends Teams notification
  4. Operations Agent triggers Power Automate action
  5. Power Automate calls Foundry REST API
  6. Foundry Agent queries Data Agent + KB
  7. Foundry Agent returns structured response
  8. (Optional) Power Automate posts to Teams / logs incident

Note: End-to-end latency is dominated by the Operations Agent evaluation cycle.
"""

import json
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

# Add deploy directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "deploy"))

from azure.identity import DefaultAzureCredential


def load_config(config_path: str = "ontologies/SaintGobain/config.json") -> dict:
    """Load and return the config.json file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_kusto_token() -> str:
    """Get access token for Kusto/KQL."""
    credential = DefaultAzureCredential()
    token = credential.get_token("https://api.kusto.windows.net/.default")
    return token.token


def ingest_telemetry(
    query_uri: str,
    database_name: str,
    sensor_id: str,
    value: float,
    unit: str,
    token: str
) -> bool:
    """Ingest a telemetry row to KQL via inline ingest.
    
    Args:
        query_uri: KQL query service URI
        database_name: KQL database name
        sensor_id: Sensor ID (e.g., SG-SN-001)
        value: Sensor value (e.g., 1200 for temperature)
        unit: Unit (e.g., "Celsius")
        token: Kusto auth token
    
    Returns:
        True if successful
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # Use inline ingestion (same pattern as ingest_sample_telemetry.py)
    # Note: No single quotes in CSV values per constitution
    kql = f""".ingest inline into table SensorTelemetry <|
{sensor_id},{timestamp},{value},{unit},Good"""
    
    body = {
        "db": database_name,
        "csl": kql
    }
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    url = f"{query_uri}/v1/rest/mgmt"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status == 200
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        print(f"      KQL ingest failed: HTTP {e.code}")
        print(f"      {error_body[:200]}")
        return False


def invoke_foundry_agent_directly(config: dict) -> bool:
    """Shortcut: Invoke Foundry Agent directly without going through Ops Agent + Power Automate.
    
    This validates that the Foundry Agent is working, even if the full pipeline isn't wired.
    """
    foundry_config = config.get("foundryAgent", {})
    project_endpoint = foundry_config.get("projectEndpoint")
    agent_name = foundry_config.get("agentName", "SG-FoundryAgent")
    agent_version = foundry_config.get("agentVersion", "1")
    
    if not project_endpoint:
        print("      ⚠ No foundryAgent.projectEndpoint configured")
        return False
    
    # Get token and invoke
    credential = DefaultAzureCredential()
    token = credential.get_token("https://ai.azure.com/.default").token
    
    alert_input = """Manufacturing alert received.
Equipment: SG-SN-001
Anomaly: temperature_exceedance
Value: 1200
Threshold: 1100
Severity: critical
Timestamp: """ + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + """

Analyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions (immediate/short-term/long-term), and incident summary."""
    
    url = f"{project_endpoint}/openai/v1/responses"
    body = {
        "input": alert_input,
        "agent_reference": {
            "name": agent_name,
            "version": agent_version,
            "type": "agent_reference"
        },
        "tool_choice": "auto",
        "store": True
    }
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
            status = result.get("status", "unknown")
            if status == "completed":
                print("      ✓ Foundry Agent responded successfully")
                # Print trace details
                resp_id = result.get("id", "")
                usage = result.get("usage", {})
                print(f"      Response ID: {resp_id}")
                if usage:
                    print(f"      Tokens: input={usage.get('input_tokens',0)}, output={usage.get('output_tokens',0)}")
                # Print agent response text
                output = result.get("output", [])
                for item in output:
                    if item.get("type") == "message":
                        for c in item.get("content", []):
                            if c.get("type") == "output_text":
                                text = c.get("text", "")
                                print("\n" + "-" * 60)
                                print("Foundry Agent Response:")
                                print("-" * 60)
                                print(text[:3000])
                                if len(text) > 3000:
                                    print(f"\n... ({len(text) - 3000} more characters)")
                                print("-" * 60)
                return True
            else:
                print(f"      ⚠ Foundry Agent status: {status}")
                return False
    except Exception as e:
        if hasattr(e, 'read'):
            error_body = e.read().decode()
            print(f"      ✗ Foundry Agent error: {e}")
            print(f"      Response: {error_body[:500]}")
        else:
            print(f"      ✗ Foundry Agent error: {e}")
        return False


def main():
    """Run end-to-end pipeline validation."""
    print("=" * 60)
    print("End-to-End Pipeline Validation")
    print("=" * 60)
    
    # Load config
    print("\n[1/5] Loading configuration...")
    config = load_config()
    
    kql_config = config.get("kqlDatabase", {})
    ops_config = config.get("operationsAgent", {})
    
    query_uri = kql_config.get("queryServiceUri")
    database_name = kql_config.get("name")
    ops_agent_id = ops_config.get("id")
    
    if not query_uri or not database_name:
        print("      ✗ Missing kqlDatabase configuration")
        print("      → Deploy 001-ontology-e2e first")
        sys.exit(1)
    
    print(f"      KQL: {database_name}")
    print(f"      Operations Agent: {ops_agent_id[:20] if ops_agent_id else 'NOT DEPLOYED'}...")
    
    # Ingest anomalous telemetry
    print("\n[2/5] Ingesting anomalous telemetry...")
    print("      Sensor: SG-SN-001 (Float Bath Temperature)")
    print("      Value: 1200°C (threshold: 1100°C)")
    print("      Expected: temperature_exceedance alert")
    
    token = get_kusto_token()
    success = ingest_telemetry(
        query_uri=query_uri,
        database_name=database_name,
        sensor_id="SG-SN-001",
        value=1200.0,
        unit="Celsius",
        token=token
    )
    
    if success:
        print("      ✓ Telemetry ingested successfully")
    else:
        print("      ✗ Failed to ingest telemetry")
        print("      → Check KQL database connectivity")
    
    # Instructions for manual verification
    print("\n[3/5] Manual verification steps...")
    print("")
    print("      ┌─────────────────────────────────────────────────────────┐")
    print("      │  CHECK TEAMS NOTIFICATION (1-5 minutes)                 │")
    print("      │                                                         │")
    print("      │  The Operations Agent evaluates KQL data periodically.  │")
    print("      │  Once it detects the temperature exceedance:            │")
    print("      │    • It sends a Teams notification to the recipient     │")
    print("      │    • It triggers the Power Automate action              │")
    print("      │                                                         │")
    print("      │  Wait 1-5 minutes, then check:                          │")
    print("      │    1. Teams for notification from SG-OperationsAgent    │")
    print("      │    2. Power Automate run history                        │")
    print("      └─────────────────────────────────────────────────────────┘")
    print("")
    
    # Power Automate check
    print("\n[4/5] Power Automate verification...")
    print("")
    print("      ┌─────────────────────────────────────────────────────────┐")
    print("      │  CHECK POWER AUTOMATE RUN HISTORY                       │")
    print("      │                                                         │")
    print("      │  1. Go to: https://make.powerautomate.com               │")
    print("      │  2. Find your flow (connected to SG-OperationsAgent)    │")
    print("      │  3. Click 'Run history'                                 │")
    print("      │  4. Look for a recent run with status 'Succeeded'       │")
    print("      │  5. Expand the HTTP action to see Foundry Agent response│")
    print("      └─────────────────────────────────────────────────────────┘")
    print("")
    
    # Shortcut: Direct Foundry Agent invocation
    print("\n[5/5] Shortcut validation: Invoke Foundry Agent directly...")
    print("      (Bypasses Operations Agent + Power Automate)")
    
    foundry_success = invoke_foundry_agent_directly(config)
    
    # Summary
    print("\n" + "=" * 60)
    print("Validation Summary")
    print("=" * 60)
    print(f"\n  Telemetry ingested:     {'✓' if success else '✗'}")
    print(f"  Foundry Agent direct:   {'✓' if foundry_success else '✗'}")
    print(f"  Full pipeline:          Check Teams + Power Automate manually")
    
    print("\n" + "-" * 60)
    print("Expected E2E Latency")
    print("-" * 60)
    print("  • Telemetry → Operations Agent detection: 1-5 minutes")
    print("  • Operations Agent → Power Automate: < 10 seconds")
    print("  • Power Automate → Foundry Agent: 10-30 seconds")
    print("  • Total E2E: ~5 minutes (dominated by evaluation cycle)")
    print("-" * 60)
    
    if success and foundry_success:
        print("\n✓ Pipeline components verified")
        print("  → Complete E2E validation requires manual Teams/Power Automate check")
        return True
    else:
        print("\n⚠ Some components need attention")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

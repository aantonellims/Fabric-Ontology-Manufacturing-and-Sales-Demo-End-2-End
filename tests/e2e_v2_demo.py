"""E2E V2 Demo Test — Inject anomaly and monitor the full pipeline.

Injects a temperature anomaly on SG-SN-015 (Autoclave at Aachen),
then polls the Power Automate flow for a successful run.

E2E Flow:
  1. Inject 1250°C on SG-SN-015 → KQL SensorTelemetry
  2. Operations Agent V2 detects anomaly (1-5 min)
  3. Teams notification + Power Automate flow triggered
  4. Foundry Agent V2 analyzes with KB + Data Agent V2
  5. Email sent with Manufacturing + Business Impact

Usage:
    python tests/e2e_v2_demo.py
"""
import json, time, urllib.request, urllib.error
from datetime import datetime, timezone
from azure.identity import DefaultAzureCredential

# Config
config = json.load(open("ontologies/SaintGobain/config.json"))
query_uri = config["kqlDatabase"]["queryServiceUri"]
db_name = config["kqlDatabase"]["name"]
ENV_ID = "Default-bd87d1c7-540b-4037-9451-8c6708dc9233"
FLOW_ID = "10abc6d1-2d82-45dc-a1a2-f03a403b4bff"

credential = DefaultAzureCredential()


def get_kusto_token():
    return credential.get_token("https://api.kusto.windows.net/.default").token


def get_flow_token():
    return credential.get_token("https://service.flow.microsoft.com/.default").token


def inject_anomaly():
    """Inject temperature anomaly on SG-SN-015 with slight variance."""
    import random
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Add small random variance so repeated injections aren't deduplicated
    value = 1250 + random.randint(1, 50)
    kql = f".ingest inline into table SensorTelemetry <| SG-SN-015,{now},{value},Celsius,Good"
    body = json.dumps({"db": db_name, "csl": kql}).encode()
    token = get_kusto_token()
    req = urllib.request.Request(
        f"{query_uri}/v1/rest/mgmt",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(req)
    return now, value


def poll_flow(max_minutes=7):
    """Poll Power Automate flow run history."""
    token = get_flow_token()
    h = {"Authorization": f"Bearer {token}"}
    url = f"https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/{ENV_ID}/flows/{FLOW_ID}/runs"

    for i in range(max_minutes * 2):
        req = urllib.request.Request(url, headers=h)
        try:
            runs = json.loads(urllib.request.urlopen(req).read()).get("value", [])
            if runs:
                latest = runs[0]
                status = latest.get("properties", {}).get("status", "?")
                start = latest.get("properties", {}).get("startTime", "?")
                return status, start
        except Exception:
            pass
        time.sleep(30)
    return None, None


def main():
    print("=" * 60)
    print("  E2E V2 Demo Test")
    print("  Anomaly → Ops Agent V2 → Power Automate → Foundry Agent V2")
    print("=" * 60)

    # Step 1: Inject
    print("\n[1/3] Injecting temperature anomaly...")
    print("  Sensor: SG-SN-015 (Autoclave Temperature)")
    ts, value = inject_anomaly()
    print(f"  Value:  {value}°C (threshold: 1100°C)")
    print(f"  Time:   {ts}")
    print("  ✓ Injected into SensorTelemetry")

    # Step 2: Wait for Operations Agent
    print("\n[2/3] Waiting for Operations Agent V2 to detect...")
    print("  ┌─────────────────────────────────────────────────┐")
    print("  │  ACTION REQUIRED: When Teams notification       │")
    print("  │  appears, fill PlantContext = N/A → Confirm     │")
    print("  └─────────────────────────────────────────────────┘")
    print("  Polling Power Automate flow run history (up to 10 min)...")

    status, start = poll_flow(max_minutes=10)

    # Step 3: Result
    print(f"\n[3/3] Result")
    if status:
        icon = "✓" if status == "Succeeded" else "✗"
        print(f"  {icon} Flow run: {status} (started: {start})")
        if status == "Succeeded":
            print("\n  ✓ E2E V2 DEMO COMPLETE!")
            print("  Check your email for the Manufacturing & Business Impact Alert")
    else:
        print("  ⚠ No flow run detected in 7 minutes")
        print("  Check:")
        print("    - SG-OperationsAgent-V2 is Running (toggle ON)")
        print("    - Power Automate flow is ON")
        print("    - Teams notification appeared (click Confirm)")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()

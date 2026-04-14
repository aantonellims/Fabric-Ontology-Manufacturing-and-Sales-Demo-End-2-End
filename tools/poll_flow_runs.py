"""Poll Power Automate flow run history to check if anomaly triggered it."""
import json, time, urllib.request
from azure.identity import DefaultAzureCredential

ENV_ID = "Default-bd87d1c7-540b-4037-9451-8c6708dc9233"
FLOW_ID = "10abc6d1-2d82-45dc-a1a2-f03a403b4bff"

token = DefaultAzureCredential().get_token("https://service.flow.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}"}
API = f"https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/{ENV_ID}/flows/{FLOW_ID}"

print("Polling flow run history (checking every 30s for 5 min)...")
for i in range(10):
    runs_url = f"{API}/runs"
    req = urllib.request.Request(runs_url, headers=h)
    try:
        resp = urllib.request.urlopen(req)
        runs = json.loads(resp.read())
        recent = runs.get("value", [])
        if recent:
            print(f"\n[{i}] Found {len(recent)} run(s)!")
            for run in recent[:3]:
                run_id = run.get("name", "?")
                status = run.get("properties", {}).get("status", "?")
                start = run.get("properties", {}).get("startTime", "?")
                trigger = run.get("properties", {}).get("trigger", {}).get("name", "?")
                print(f"  Run {run_id[:12]}: {status} at {start} (trigger: {trigger})")
            break
        else:
            print(f"  [{i}] No runs yet... waiting 30s")
    except Exception as e:
        print(f"  [{i}] Error: {e}")
    time.sleep(30)
else:
    print("\nNo runs after 5 minutes. The Operations Agent may not have evaluated yet.")
    print("Check in Fabric portal: SG-OperationsAgent-V2 → Activity tab")

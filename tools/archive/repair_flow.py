"""Try to repair the Fabric Activator connection and re-save the flow."""
import json, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

ENV_ID = "Default-bd87d1c7-540b-4037-9451-8c6708dc9233"
FLOW_ID = "10abc6d1-2d82-45dc-a1a2-f03a403b4bff"

token = DefaultAzureCredential().get_token("https://service.flow.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Get current flow
API = f"https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/{ENV_ID}/flows/{FLOW_ID}"
flow = json.loads(urllib.request.urlopen(urllib.request.Request(API, headers=h)).read())
print(f"Flow: {flow['properties']['displayName']}")
print(f"State: {flow['properties']['state']}")

# Try to stop and restart the flow to refresh connections
print("\nStopping flow...")
stop_url = f"{API}/stop"
req = urllib.request.Request(stop_url, data=b"{}", headers=h, method="POST")
try:
    resp = urllib.request.urlopen(req)
    print(f"  Stopped: {resp.status}")
except urllib.error.HTTPError as e:
    print(f"  Stop error: {e.code} {e.read().decode()[:200]}")

import time
time.sleep(5)

print("Starting flow...")
start_url = f"{API}/start"
req = urllib.request.Request(start_url, data=b"{}", headers=h, method="POST")
try:
    resp = urllib.request.urlopen(req)
    print(f"  Started: {resp.status}")
except urllib.error.HTTPError as e:
    print(f"  Start error: {e.code} {e.read().decode()[:200]}")

# Check state again
time.sleep(3)
flow2 = json.loads(urllib.request.urlopen(urllib.request.Request(API, headers=h)).read())
print(f"\nFinal state: {flow2['properties']['state']}")

# Also check flow run history
runs_url = f"{API}/runs?api-version=2016-11-01"
req = urllib.request.Request(runs_url, headers=h)
try:
    resp = urllib.request.urlopen(req)
    runs = json.loads(resp.read())
    recent = runs.get("value", [])[:5]
    print(f"\nRecent runs: {len(recent)}")
    for run in recent:
        status = run.get("properties", {}).get("status", "?")
        start = run.get("properties", {}).get("startTime", "?")
        trigger = run.get("properties", {}).get("trigger", {}).get("name", "?")
        print(f"  {start}: {status} (trigger: {trigger})")
except urllib.error.HTTPError as e:
    print(f"Runs error: {e.code}")

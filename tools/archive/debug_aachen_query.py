"""Debug: send the exact Aachen shipment query and inspect the full response."""
import json, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
da_v2_id = config["dataAgentV2"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Create FRESH session (to pick up new instructions)
print("Creating fresh session...")
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/sessions",
    data=json.dumps({}).encode(), headers=h, method="POST"
)
resp = urllib.request.urlopen(req)
session = json.loads(resp.read())
session_id = session.get("sessionId", session.get("id", ""))
print(f"Session: {session_id}")

# Send the query
query = "For each shipment from Aachen, show the destination and the order total value"
print(f"\nQuery: {query}")

msg_url = f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/sessions/{session_id}/messages"
req = urllib.request.Request(msg_url, data=json.dumps({"content": query}).encode(), headers=h, method="POST")

try:
    resp = urllib.request.urlopen(req)
    raw = resp.read()
    status_code = resp.status
    location = resp.headers.get("Location", "")
    retry_after = int(resp.headers.get("Retry-After", "5"))
except urllib.error.HTTPError as exc:
    raw = exc.read().decode() if exc.fp else ""
    status_code = exc.code
    location = exc.headers.get("Location", "")
    retry_after = int(exc.headers.get("Retry-After", "5"))

print(f"Status: {status_code}, Location: {location[:80] if location else 'none'}")

if status_code == 202 and location:
    time.sleep(retry_after)
    for i in range(40):
        poll_req = urllib.request.Request(location, headers=h)
        try:
            op = json.loads(urllib.request.urlopen(poll_req).read())
        except urllib.error.HTTPError:
            time.sleep(3)
            continue
        status = op.get("status", "")
        if status == "Succeeded":
            # Get result
            try:
                result_req = urllib.request.Request(location + "/result", headers=h)
                result = json.loads(urllib.request.urlopen(result_req).read())
                # Dump FULL response for inspection
                print(f"\n{'='*60}")
                print("FULL RESPONSE:")
                print(json.dumps(result, indent=2)[:3000])
                break
            except urllib.error.HTTPError as e:
                print(f"Result fetch error: {e.code}")
                print(json.dumps(op, indent=2)[:2000])
                break
        if status == "Failed":
            print(f"\nFAILED:")
            print(json.dumps(op, indent=2)[:2000])
            break
        print(f"  [{i}] {status}...")
        time.sleep(3)

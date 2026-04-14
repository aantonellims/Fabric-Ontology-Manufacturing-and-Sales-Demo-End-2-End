"""Test Foundry Agent and display full trace + response."""
import json
import urllib.request
from datetime import datetime, timezone
from azure.identity import DefaultAzureCredential

config = json.load(open("ontologies/SaintGobain/config.json"))
foundry = config["foundryAgent"]
endpoint = foundry["projectEndpoint"]
agent_name = foundry["agentName"]
agent_version = foundry.get("agentVersion", "2")

credential = DefaultAzureCredential()
token = credential.get_token("https://ai.azure.com/.default").token

url = f"{endpoint}/openai/v1/responses"

alert = f"""Manufacturing alert received.
Equipment: SG-SN-020
Anomaly: temperature_exceedance
Value: 1500
Threshold: 1100
Severity: critical
Timestamp: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}

Analyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions, and incident summary."""

body = json.dumps({
    "input": alert,
    "agent_reference": {"name": agent_name, "version": agent_version, "type": "agent_reference"},
    "tool_choice": "auto",
    "store": True
}).encode("utf-8")

req = urllib.request.Request(url, data=body, headers={
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}, method="POST")

print("Invoking Foundry Agent...")
print(f"Agent: {agent_name} v{agent_version}")
print(f"Endpoint: {endpoint}")
print()

with urllib.request.urlopen(req, timeout=180) as resp:
    result = json.loads(resp.read())

print("=" * 70)
print("TRACE INFO")
print("=" * 70)
print(f"Response ID: {result.get('id', 'N/A')}")
print(f"Status: {result.get('status', 'N/A')}")
usage = result.get("usage", {})
print(f"Tokens: input={usage.get('input_tokens', 0)}, output={usage.get('output_tokens', 0)}")
print(f"Model: {result.get('model', 'N/A')}")

# Check for tool calls
output = result.get("output", [])
tool_calls = [item for item in output if item.get("type") in ("function_call", "tool_use")]
if tool_calls:
    print(f"Tool calls: {len(tool_calls)}")
    for tc in tool_calls:
        print(f"  - {tc.get('name', tc.get('type', 'unknown'))}")

print()
print("=" * 70)
print("FULL RESPONSE TEXT")
print("=" * 70)
for item in output:
    if item.get("type") == "message":
        for c in item.get("content", []):
            if c.get("type") == "output_text":
                print(c.get("text", ""))

print()
print("=" * 70)
print("VIEW TRACES IN AZURE AI FOUNDRY:")
print("=" * 70)
print("1. Go to: https://ai.azure.com")
print("2. Select project: project-eastus-nextgen-001")
print("3. Click 'Tracing' in left menu (under Build & customize)")
print(f"4. Find trace ID: {result.get('id', 'N/A')}")

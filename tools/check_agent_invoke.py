"""Check agent version status and test the correct invocation via REST."""
import json
import urllib.request
import urllib.error
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

project_endpoint = config["foundryAgentV2"]["projectEndpoint"]
credential = DefaultAzureCredential()
project = AIProjectClient(endpoint=project_endpoint, credential=credential)

# Get version details with status
for agent_name in ["SG-FoundryAgent-V2", "SG-FoundryAgent"]:
    print(f"\n=== {agent_name} ===")
    for v in project.agents.list_versions(agent_name):
        d = v.as_dict()
        ver = d.get("version", "?")
        vid = d.get("id", "?")
        status = d.get("status", "?")
        defn = d.get("definition", {})
        model = defn.get("model", "?")
        tools = defn.get("tools", [])
        tool_types = [t.get("type", "?") for t in tools]
        print(f"  version={ver}, id={vid}, model={model}, status={status}")
        print(f"  tools: {tool_types}")

# Check available model deployments
print("\n=== Checking model deployments ===")
token = credential.get_token("https://ai.azure.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Try listing deployments
for path in ["/openai/deployments", "/openai/models"]:
    url = f"{project_endpoint}{path}?api-version=2024-12-01-preview"
    try:
        req = urllib.request.Request(url, headers=h)
        resp = urllib.request.urlopen(req)
        result = json.loads(resp.read())
        print(f"\n{path}:")
        data = result.get("data", result.get("value", []))
        for item in data:
            iid = item.get("id", item.get("name", "?"))
            imodel = item.get("model", "?")
            print(f"  {iid}: {imodel}")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"\n{path}: HTTP {exc.code}: {err[:200]}")

# Try invoking agent with the Foundry Agents run API (not OpenAI)
print("\n=== Testing Foundry Agent Run API ===")
# POST /agents/{agentId}/runs
for agent_id_try in ["SG-FoundryAgent-V2", "SG-FoundryAgent-V2:1"]:
    url = f"{project_endpoint}/agents/{agent_id_try}/runs?api-version=2025-05-01-preview"
    body = {"input": "List all plants", "stream": False}
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=h, method="POST")
        resp = urllib.request.urlopen(req, timeout=120)
        result = json.loads(resp.read())
        print(f"  {agent_id_try}: {json.dumps(result, indent=2)[:500]}")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  {agent_id_try}: HTTP {exc.code}: {err[:300]}")
    except Exception as e:
        print(f"  {agent_id_try}: {type(e).__name__}: {e}")

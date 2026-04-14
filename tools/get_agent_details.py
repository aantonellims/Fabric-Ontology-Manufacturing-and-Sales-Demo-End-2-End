"""Get raw details of Foundry Agent V2."""
import json
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

project_endpoint = config["foundryAgentV2"]["projectEndpoint"]
credential = DefaultAzureCredential()
project = AIProjectClient(endpoint=project_endpoint, credential=credential)

# Get agent raw
agent = project.agents.get("SG-FoundryAgent-V2")
print("Agent:")
if hasattr(agent, "as_dict"):
    d = agent.as_dict()
    print(json.dumps(d, indent=2, default=str)[:2000])
else:
    for k, v in vars(agent).items():
        print(f"  {k}: {str(v)[:200]}")

# List versions raw
print("\nVersions:")
for v in project.agents.list_versions("SG-FoundryAgent-V2"):
    if hasattr(v, "as_dict"):
        d = v.as_dict()
        ver = d.get("version", "?")
        vid = d.get("id", "?")
        print(f"  version={ver}, id={vid}")
        print(f"  keys: {list(d.keys())}")
    else:
        for k, val in vars(v).items():
            print(f"  {k}: {str(val)[:200]}")
    print()

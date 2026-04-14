"""Check Fabric connection details to understand what Data Agent it points to."""
import json
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

project_endpoint = config["foundryAgentV2"]["projectEndpoint"]
credential = DefaultAzureCredential()
project = AIProjectClient(endpoint=project_endpoint, credential=credential)

print("=== All Connections ===")
for c in project.connections.list():
    name = getattr(c, "name", "?")
    cid = getattr(c, "id", "?")
    ctype = str(getattr(c, "type", "?"))
    print(f"\n  Name: {name}")
    print(f"  Type: {ctype}")
    print(f"  ID:   {cid}")
    
    # Get full details
    try:
        full = project.connections.get(name)
        if hasattr(full, "as_dict"):
            d = full.as_dict()
            props = d.get("properties", {})
            target = props.get("target", "?")
            print(f"  Target: {target}")
            metadata = props.get("metadata", {})
            if metadata:
                for k, v in metadata.items():
                    print(f"  metadata.{k}: {v}")
        else:
            for k, v in vars(full).items():
                if not k.startswith("_"):
                    print(f"  {k}: {str(v)[:200]}")
    except Exception as e:
        print(f"  Details error: {e}")

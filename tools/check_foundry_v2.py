"""Check Fabric connection and test agent invocation via Foundry SDK."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "deploy"))

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

project_endpoint = config["foundryAgentV2"]["projectEndpoint"]
credential = DefaultAzureCredential()
project = AIProjectClient(endpoint=project_endpoint, credential=credential)

# List all connections
print("=== Available Connections ===")
try:
    for c in project.connections.list():
        name = getattr(c, "name", "?")
        ctype = str(getattr(c, "type", "?"))
        cid = getattr(c, "id", "?")
        print(f"  {name:30s} type={ctype:30s} id={cid}")
except Exception as e:
    print(f"  Error listing: {e}")

# List agents
print("\n=== Available Agents ===")
try:
    for a in project.agents.list():
        aname = getattr(a, "name", "?")
        aid = getattr(a, "id", "?")
        amodel = getattr(a, "model", "?")
        aversion = getattr(a, "version", "?")
        print(f"  {aname:30s} v{aversion} model={amodel} id={aid}")
except Exception as e:
    print(f"  Error listing: {e}")

# Try to invoke agent via SDK (correct method)
print("\n=== Testing V2 Agent Invocation via SDK ===")
agent_id = config["foundryAgentV2"]["agentId"]
agent_name = config["foundryAgentV2"]["agentName"]
print(f"Agent ID: {agent_id}")
print(f"Agent Name: {agent_name}")

try:
    # Create thread and run
    thread = project.agents.threads.create()
    print(f"Thread created: {thread.id}")
    
    # Add message
    msg = project.agents.messages.create(
        thread_id=thread.id,
        role="user",
        content="List all plants"
    )
    print(f"Message sent: {msg.id}")
    
    # Run agent
    run = project.agents.runs.create_and_process(
        thread_id=thread.id,
        agent_id=agent_id,
    )
    print(f"Run status: {run.status}")
    
    if run.status == "completed":
        # Get messages
        messages = project.agents.messages.list(thread_id=thread.id)
        for m in messages:
            if m.role == "assistant":
                for c in m.content:
                    if hasattr(c, "text"):
                        print(f"\nResponse:\n{c.text.value[:1000]}")
                break
    else:
        print(f"Run failed: {run.last_error}")

except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    
    # Try alternative: get the agent first
    print("\n--- Trying to retrieve agent directly ---")
    try:
        agent = project.agents.get(agent_id)
        print(f"  Agent found: {agent.name} (model={agent.model})")
        tools = getattr(agent, "tools", [])
        print(f"  Tools: {[type(t).__name__ for t in tools]}")
    except Exception as e2:
        print(f"  Also failed: {e2}")
        
    # Try with name:version format
    print(f"\n--- Trying with agent_name as ID ---")
    try:
        run = project.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=f"{agent_name}:1",
        )
        print(f"  Run status: {run.status}")
    except Exception as e3:
        print(f"  Also failed: {e3}")

"""Deploy Foundry Agent with Fabric Data Agent tool and Knowledge Base file_search.

This script is part of the three-tier agentic architecture:
  Tier 1: Fabric Operations Agent — monitors KQL, triggers Power Automate
  Tier 2: Power Automate flow — bridges to Foundry Agent via HTTP POST
  Tier 3: Foundry Agent (this script) — intelligent analysis with:
          - fabric_dataagent_preview tool → existing Fabric Data Agent (ontology/KQL/SM)
          - file_search tool → KB articles vector store

The Foundry Agent:
  - Receives manufacturing alerts from Power Automate
  - Queries the Fabric Data Agent for equipment hierarchy and operational context
  - Searches KB articles for resolution procedures and historical patterns
  - Returns structured analysis: root cause, corrective actions, incident summary

Usage:
    python deploy/deploy_foundry_agent.py

Configuration:
    - Reads from ontologies/SaintGobain/config.json
    - Requires: foundryAgent.projectEndpoint, foundryAgent.model, foundryAgent.fabricConnectionId
    - KB articles: ontologies/SaintGobain/foundry-agent/knowledge/*.md
    - System prompt: ontologies/SaintGobain/foundry-agent/system-prompt.md

Idempotent: Creates new agent if not found, updates existing agent if found by name.

Prerequisites:
    - Azure AI Foundry project with deployed model (gpt-4o)
    - Foundry-Fabric connection created in portal (Connected Resources → Microsoft Fabric)
    - Fabric Data Agent (SG_ManufacturingAgent) published
"""

import json
import sys
import time
from pathlib import Path

# Add deploy directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import (
    FileSearchToolResource,
    FileSearchToolDefinition,
    MicrosoftFabricToolDefinition,
    ToolResources,
    FabricTool,
    FilePurpose,
)

from config_validation import (
    ConfigValidationError,
)


def load_config(config_path: str = "ontologies/SaintGobain/config.json") -> dict:
    """Load and return the config.json file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(config: dict, config_path: str = "ontologies/SaintGobain/config.json") -> None:
    """Save the config.json file."""
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)


def load_system_prompt(prompt_path: str = "ontologies/SaintGobain/foundry-agent/system-prompt.md") -> str:
    """Load the system prompt from file."""
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


def get_kb_files(kb_dir: str = "ontologies/SaintGobain/foundry-agent/knowledge") -> list[Path]:
    """Get list of KB article files."""
    kb_path = Path(kb_dir)
    return sorted(kb_path.glob("*.md"))


def main():
    """Deploy the Foundry Agent with tools."""
    print("=" * 60)
    print("Deploying Microsoft Foundry Agent")
    print("=" * 60)
    
    # Load config
    config_path = "ontologies/SaintGobain/config.json"
    print(f"\n[1/8] Loading config from {config_path}...")
    config = load_config(config_path)
    
    foundry_config = config["foundryAgent"]
    project_endpoint = foundry_config["projectEndpoint"]
    model_name = foundry_config["model"]
    agent_name = foundry_config.get("agentName", "SG-FoundryAgent")
    
    print(f"      Project: {project_endpoint[:60]}...")
    print(f"      Model: {model_name}")
    print(f"      Agent name: {agent_name}")
    
    # Create Foundry client
    print("[2/8] Authenticating to Azure AI Foundry...")
    credential = DefaultAzureCredential()
    client = AIProjectClient(endpoint=project_endpoint, credential=credential)
    print("      ✓ Client created")
    
    # Discover or use existing Fabric connection
    print("[3/8] Finding Fabric connection...")
    fabric_connection_id = foundry_config.get("fabricConnectionId")
    if not fabric_connection_id:
        # Search existing connections for a Fabric one
        for c in client.connections.list():
            ctype = str(getattr(c, "type", ""))
            if "fabric" in ctype.lower() or "fabric" in c.name.lower():
                fabric_connection_id = c.id
                print(f"      ✓ Found Fabric connection: {c.name}")
                break
        
        if not fabric_connection_id:
            # Try creating via Management API
            import requests
            mgmt_token = credential.get_token("https://management.azure.com/.default").token
            
            # Extract ARM base from existing connection
            existing_conns = list(client.connections.list())
            arm_base = None
            if existing_conns:
                # Parse ARM path: everything before /connections/
                arm_base = existing_conns[0].id.rsplit("/connections/", 1)[0]
            
            if arm_base:
                conn_name = "SG-ManufacturingFabric"
                conn_url = f"https://management.azure.com{arm_base}/connections/{conn_name}?api-version=2024-10-01"
                ws_id = config["workspace"]["id"]
                
                conn_body = {
                    "properties": {
                        "category": "MicrosoftFabric",
                        "target": f"https://api.fabric.microsoft.com/v1/workspaces/{ws_id}",
                        "authType": "AAD",
                        "metadata": {
                            "workspaceId": ws_id,
                            "artifactName": "SG_ManufacturingAgent",
                            "artifactType": "DataAgent"
                        }
                    }
                }
                
                print(f"      Creating Fabric connection via Management API...")
                r = requests.put(
                    conn_url, json=conn_body,
                    headers={"Authorization": f"Bearer {mgmt_token}", "Content-Type": "application/json"},
                    timeout=60
                )
                
                if r.status_code in (200, 201):
                    result = r.json()
                    fabric_connection_id = result.get("id", f"{arm_base}/connections/{conn_name}")
                    print(f"      ✓ Created Fabric connection: {conn_name}")
                else:
                    print(f"      ⚠ Management API returned {r.status_code}: {r.text[:200]}")
    
    if fabric_connection_id:
        print(f"      ✓ Fabric connection: ...{str(fabric_connection_id)[-40:]}")
        config["foundryAgent"]["fabricConnectionId"] = fabric_connection_id
        save_config(config, config_path)
    else:
        print("      ⚠ No Fabric connection available — deploying WITHOUT Microsoft Fabric tool")
        print("        To add it later: create a Fabric connection in the Foundry portal")
        print("        → Connected Resources → + New → Microsoft Fabric")
    
    # Load system prompt
    print("[4/8] Loading system prompt...")
    system_prompt = load_system_prompt()
    print(f"      ✓ Loaded {len(system_prompt)} characters")
    
    # Get KB files
    print("[5/8] Finding KB articles...")
    kb_files = get_kb_files()
    print(f"      ✓ Found {len(kb_files)} KB articles")
    for kb_file in kb_files:
        print(f"        - {kb_file.name}")
    
    # Create vector store and upload files
    print("[6/8] Creating vector store and uploading KB files...")
    
    existing_vs_id = foundry_config.get("vectorStoreId")
    vector_store = None
    
    if existing_vs_id:
        try:
            vector_store = client.agents.vector_stores.get(existing_vs_id)
            print(f"      ✓ Using existing vector store: {existing_vs_id}")
        except Exception:
            print(f"      → Existing vector store not found, creating new one")
    
    if not vector_store:
        vector_store = client.agents.vector_stores.create(
            name="SG-KnowledgeBase",
            metadata={"feature": "002-operations-agent"}
        )
        print(f"      ✓ Created vector store: {vector_store.id}")
    
    # Upload files to vector store
    uploaded_file_ids = []
    for kb_file in kb_files:
        print(f"      Uploading {kb_file.name}...")
        with open(kb_file, "rb") as f:
            uploaded = client.agents.files.upload(
                file=f,
                purpose=FilePurpose.AGENTS,
            )
        uploaded_file_ids.append(uploaded.id)
        print(f"        → File ID: {uploaded.id}")
    
    # Attach files to vector store
    if uploaded_file_ids:
        batch = client.agents.vector_store_file_batches.create(
            vector_store_id=vector_store.id,
            file_ids=uploaded_file_ids
        )
        
        print("      Waiting for file processing...")
        while batch.status in ("in_progress", "queued"):
            time.sleep(2)
            batch = client.agents.vector_store_file_batches.get(
                vector_store_id=vector_store.id,
                batch_id=batch.id
            )
            completed = getattr(batch.file_counts, "completed", 0)
            total = getattr(batch.file_counts, "total", len(uploaded_file_ids))
            print(f"        Status: {batch.status} ({completed}/{total})")
        
        if batch.status == "completed":
            print(f"      ✓ All {len(uploaded_file_ids)} files processed")
        else:
            print(f"      ⚠ Batch status: {batch.status}")
    
    # Create or update agent
    print("[7/8] Creating/updating Foundry Agent...")
    
    # Build tools list
    tools = [FileSearchToolDefinition()]
    
    # Build tool resources
    tool_resources = ToolResources(
        file_search=FileSearchToolResource(
            vector_store_ids=[vector_store.id]
        )
    )
    
    # Add Fabric Data Agent tool if connection is available
    if fabric_connection_id:
        tools.append(MicrosoftFabricToolDefinition())
        tool_resources.microsoft_fabric = FabricTool(connection_id=fabric_connection_id)
        print(f"      Tools: file_search, microsoft_fabric")
    else:
        print(f"      Tools: file_search (Fabric tool skipped — no connection)")
    
    # Check for existing agent
    existing_agent_id = foundry_config.get("agentId")
    agent = None
    
    if existing_agent_id:
        try:
            agent = client.agents.get_agent(existing_agent_id)
            agent = client.agents.update_agent(
                agent_id=existing_agent_id,
                model=model_name,
                name=agent_name,
                instructions=system_prompt,
                tools=tools,
                tool_resources=tool_resources
            )
            print(f"      ✓ Updated existing agent: {agent.id}")
        except Exception:
            print(f"      → Existing agent not found, creating new one")
            agent = None
    
    if not agent:
        agent = client.agents.create_agent(
            model=model_name,
            name=agent_name,
            instructions=system_prompt,
            tools=tools,
            tool_resources=tool_resources
        )
        print(f"      ✓ Created new agent: {agent.id}")
    
    # Save to config
    print("[8/8] Saving to config.json...")
    config["foundryAgent"]["agentId"] = agent.id
    config["foundryAgent"]["vectorStoreId"] = vector_store.id
    save_config(config, config_path)
    print(f"      ✓ Saved agentId: {agent.id}")
    print(f"      ✓ Saved vectorStoreId: {vector_store.id}")
    
    print("\n" + "=" * 60)
    print("Foundry Agent Deployment Complete")
    print("=" * 60)
    print(f"\nAgent: {agent_name} ({agent.id})")
    print(f"Model: {model_name}")
    tool_list = "file_search" + (", microsoft_fabric" if fabric_connection_id else "")
    print(f"Tools: {tool_list}")
    print(f"Vector Store: {vector_store.id} ({len(kb_files)} KB articles)")
    if not fabric_connection_id:
        print("\n⚠ Fabric Data Agent tool NOT connected.")
        print("  To add it later:")
        print("  1. Foundry portal → Connected Resources → + New → Microsoft Fabric")
        print("  2. Select workspace SG-Manufacturing-Ontology, artifact SG_ManufacturingAgent")
        print("  3. Set fabricConnectionId in config.json → re-run this script")
    print("\nNext steps:")
    print("  1. Test: python tests/test_foundry_agent.py")
    print("  2. Verify Operations Agent wired to Power Automate")
    print("=" * 60)


if __name__ == "__main__":
    main()

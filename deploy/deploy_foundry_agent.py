"""Deploy Foundry Agent with Fabric Data Agent tool and Knowledge Base file_search.

Uses the NEW Foundry Agents API (azure-ai-projects>=2.0.0) which creates agents
visible in the new Foundry portal. The classic Assistants API (1.x) created
"classic agents" that only appear under "View classic agents".

This script is part of the three-tier agentic architecture:
  Tier 1: Fabric Operations Agent — monitors KQL, triggers Power Automate
  Tier 2: Power Automate flow — bridges to Foundry Agent via HTTP POST
  Tier 3: Foundry Agent (this script) — intelligent analysis with:
          - fabric_dataagent_preview tool → existing Fabric Data Agent (ontology/KQL/SM)
          - file_search tool → KB articles vector store

Usage:
    python deploy/deploy_foundry_agent.py

Configuration:
    - Reads from ontologies/SaintGobain/config.json
    - Requires: foundryAgent.projectEndpoint, foundryAgent.model
    - KB articles: ontologies/SaintGobain/foundry-agent/knowledge/*.md
    - System prompt: ontologies/SaintGobain/foundry-agent/system-prompt.md

Idempotent: Creates new version if agent exists, or creates new agent.

Prerequisites:
    - Azure AI Foundry project with deployed model (gpt-4.1)
    - azure-ai-projects>=2.0.0 (new Foundry API)
    - For Fabric Data Agent tool: Fabric connection in portal (Connected Resources → Microsoft Fabric)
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
from azure.ai.projects.models import (
    PromptAgentDefinition,
    FileSearchTool,
    MicrosoftFabricPreviewTool,
    FabricDataAgentToolParameters,
    ToolProjectConnection,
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
    """Deploy the Foundry Agent with tools using the new Foundry Agents API (v2)."""
    print("=" * 60)
    print("Deploying Microsoft Foundry Agent (New API)")
    print("=" * 60)
    
    # Load config
    config_path = "ontologies/SaintGobain/config.json"
    print(f"\n[1/7] Loading config from {config_path}...")
    config = load_config(config_path)
    
    foundry_config = config["foundryAgent"]
    project_endpoint = foundry_config["projectEndpoint"]
    model_name = foundry_config["model"]
    agent_name = foundry_config.get("agentName", "SG-FoundryAgent")
    
    print(f"      Project: {project_endpoint[:60]}...")
    print(f"      Model: {model_name}")
    print(f"      Agent name: {agent_name}")
    
    # Create Foundry client (v2 API)
    print("[2/7] Authenticating to Azure AI Foundry...")
    credential = DefaultAzureCredential()
    project = AIProjectClient(endpoint=project_endpoint, credential=credential)
    openai = project.get_openai_client()
    print("      ✓ Project client created (v2 API)")
    
    # Load system prompt
    print("[3/7] Loading system prompt...")
    system_prompt = load_system_prompt()
    print(f"      ✓ Loaded {len(system_prompt)} characters")
    
    # Get KB files
    print("[4/7] Finding KB articles...")
    kb_files = get_kb_files()
    print(f"      ✓ Found {len(kb_files)} KB articles")
    for kb_file in kb_files:
        print(f"        - {kb_file.name}")
    
    # Create vector store and upload files via OpenAI client
    print("[5/7] Creating vector store and uploading KB files...")
    
    existing_vs_id = foundry_config.get("vectorStoreId")
    vector_store = None
    
    if existing_vs_id:
        try:
            vector_store = openai.vector_stores.retrieve(existing_vs_id)
            print(f"      ✓ Using existing vector store: {existing_vs_id}")
        except Exception:
            print(f"      → Existing vector store not found, creating new one")
    
    if not vector_store:
        vector_store = openai.vector_stores.create(name="SG-KnowledgeBase")
        print(f"      ✓ Created vector store: {vector_store.id}")
        # Upload files to new vector store
        for kb_file in kb_files:
            print(f"      Uploading {kb_file.name}...")
            with open(kb_file, "rb") as f:
                openai.vector_stores.files.upload_and_poll(
                    vector_store_id=vector_store.id,
                    file=f,
                )
        print(f"      ✓ All {len(kb_files)} files uploaded and indexed")
    else:
        print(f"      ✓ Vector store already has files, skipping re-upload")
    
    # Build tools list
    print("[6/7] Creating/updating Foundry Agent...")
    tools = [FileSearchTool(vector_store_ids=[vector_store.id])]
    
    # Add Fabric Data Agent tool if connection is available
    fabric_connection_name = foundry_config.get("fabricConnectionName")
    fabric_connection_id = foundry_config.get("fabricConnectionId")
    
    if fabric_connection_name:
        try:
            fc = project.connections.get(fabric_connection_name)
            fabric_connection_id = fc.id
            print(f"      ✓ Found Fabric connection: {fabric_connection_name}")
        except Exception as e:
            print(f"      ⚠ Fabric connection '{fabric_connection_name}' not found: {e}")
    
    if not fabric_connection_id:
        # Try scanning existing connections
        try:
            for c in project.connections.list():
                cname = getattr(c, "name", "")
                ctype = str(getattr(c, "type", ""))
                if "fabric" in ctype.lower() or "fabric" in cname.lower():
                    fabric_connection_id = c.id
                    fabric_connection_name = cname
                    print(f"      ✓ Discovered Fabric connection: {cname}")
                    break
        except Exception:
            pass
    
    if fabric_connection_id:
        tools.append(
            MicrosoftFabricPreviewTool(
                fabric_dataagent_preview=FabricDataAgentToolParameters(
                    project_connections=[
                        ToolProjectConnection(project_connection_id=fabric_connection_id)
                    ]
                )
            )
        )
        config["foundryAgent"]["fabricConnectionId"] = fabric_connection_id
        if fabric_connection_name:
            config["foundryAgent"]["fabricConnectionName"] = fabric_connection_name
        print(f"      Tools: file_search, microsoft_fabric")
    else:
        print(f"      Tools: file_search (Fabric tool skipped — no connection)")
        print("        To add it later: Foundry portal → Management center → Connected resources")
        print("        → + New → Microsoft Fabric → enter workspace_id and artifact_id")
    
    # Create agent version using new API
    agent = project.agents.create_version(
        agent_name=agent_name,
        definition=PromptAgentDefinition(
            model=model_name,
            instructions=system_prompt,
            tools=tools,
        ),
        description="Manufacturing operations analysis agent with KB articles and Fabric Data Agent",
    )
    print(f"      ✓ Created agent: {agent.name} (version {agent.version})")
    
    # Save to config
    print("[7/7] Saving to config.json...")
    config["foundryAgent"]["agentId"] = agent.id
    config["foundryAgent"]["agentName"] = agent.name
    config["foundryAgent"]["agentVersion"] = str(agent.version)
    config["foundryAgent"]["vectorStoreId"] = vector_store.id
    save_config(config, config_path)
    print(f"      ✓ Saved agentName: {agent.name}")
    print(f"      ✓ Saved agentVersion: {agent.version}")
    print(f"      ✓ Saved vectorStoreId: {vector_store.id}")
    
    print("\n" + "=" * 60)
    print("Foundry Agent Deployment Complete")
    print("=" * 60)
    print(f"\nAgent: {agent.name} (version {agent.version})")
    print(f"Model: {model_name}")
    tool_list = "file_search" + (", microsoft_fabric" if fabric_connection_id else "")
    print(f"Tools: {tool_list}")
    print(f"Vector Store: {vector_store.id} ({len(kb_files)} KB articles)")
    if not fabric_connection_id:
        print("\n⚠ Fabric Data Agent tool NOT connected.")
        print("  To add it:")
        print("  1. Foundry portal → Management center → Connected resources → + New → Microsoft Fabric")
        print("  2. Enter workspace_id and artifact_id from Data Agent URL")
        print("  3. Set fabricConnectionName in config.json → re-run this script")
    
    # Invocation example
    print("\n📋 Power Automate Invoke Agent parameters:")
    print(f"  Body/agent/name = {agent.name}")
    print(f"  Body/agent/version = {agent.version}")
    print(f"  Body/agent/type = agent_reference")
    
    print("\nNext steps:")
    print("  1. Test: python tests/test_foundry_agent.py")
    print("  2. Configure Power Automate Invoke Agent action")
    print("=" * 60)


if __name__ == "__main__":
    main()

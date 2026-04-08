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
from azure.ai.projects.models import (
    FileSearchTool,
    FabricDataAgentsTool,
    ToolResources,
    FileSearchToolResource,
    FabricDataAgentsToolResource,
    FabricDataAgent,
)

from config_validation import (
    validate_for_foundry_agent,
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
    
    # Validate config
    print("[2/8] Validating configuration...")
    try:
        validate_for_foundry_agent(config)
        print("      ✓ Configuration valid")
    except ConfigValidationError as e:
        print(f"      ✗ Configuration error: {e}")
        sys.exit(1)
    
    foundry_config = config["foundryAgent"]
    project_endpoint = foundry_config["projectEndpoint"]
    model_name = foundry_config["model"]
    agent_name = foundry_config.get("agentName", "SG-FoundryAgent")
    fabric_connection_id = foundry_config["fabricConnectionId"]
    
    print(f"      Project: {project_endpoint[:60]}...")
    print(f"      Model: {model_name}")
    print(f"      Agent name: {agent_name}")
    
    # Create Foundry client
    print("[3/8] Authenticating to Azure AI Foundry...")
    credential = DefaultAzureCredential()
    client = AIProjectClient(endpoint=project_endpoint, credential=credential)
    print("      ✓ Client created")
    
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
    
    # Check for existing vector store
    existing_vs_id = foundry_config.get("vectorStoreId")
    vector_store = None
    
    if existing_vs_id:
        try:
            vector_store = client.agents.get_vector_store(existing_vs_id)
            print(f"      ✓ Using existing vector store: {existing_vs_id}")
        except Exception:
            print(f"      → Existing vector store not found, creating new one")
            vector_store = None
    
    if not vector_store:
        vector_store = client.agents.create_vector_store(
            name="SG-KnowledgeBase",
            metadata={"feature": "002-operations-agent"}
        )
        print(f"      ✓ Created vector store: {vector_store.id}")
    
    # Upload files to vector store
    uploaded_files = []
    for kb_file in kb_files:
        print(f"      Uploading {kb_file.name}...")
        
        # Upload file
        with open(kb_file, "rb") as f:
            uploaded = client.agents.upload_file(
                file=f,
                purpose="agents",
                file_name=kb_file.name
            )
        uploaded_files.append(uploaded)
        print(f"        → File ID: {uploaded.id}")
    
    # Attach files to vector store
    if uploaded_files:
        file_ids = [f.id for f in uploaded_files]
        batch = client.agents.create_vector_store_file_batch(
            vector_store_id=vector_store.id,
            file_ids=file_ids
        )
        
        # Wait for processing
        print("      Waiting for file processing...")
        while batch.status in ("in_progress", "queued"):
            time.sleep(2)
            batch = client.agents.get_vector_store_file_batch(
                vector_store_id=vector_store.id,
                batch_id=batch.id
            )
            print(f"        Status: {batch.status} ({batch.file_counts.completed}/{batch.file_counts.total})")
        
        if batch.status == "completed":
            print(f"      ✓ All {len(uploaded_files)} files processed")
        else:
            print(f"      ⚠ Batch status: {batch.status}")
    
    # Create or update agent
    print("[7/8] Creating/updating Foundry Agent...")
    
    # Check for existing agent
    existing_agent_id = foundry_config.get("agentId")
    agent = None
    
    # Build tools list
    tools = [
        FileSearchTool(),
        FabricDataAgentsTool()
    ]
    
    # Build tool resources
    tool_resources = ToolResources(
        file_search=FileSearchToolResource(
            vector_store_ids=[vector_store.id]
        ),
        fabric_dataagents=FabricDataAgentsToolResource(
            connections={
                fabric_connection_id: FabricDataAgent(
                    data_agents=["SG_ManufacturingAgent"]
                )
            }
        )
    )
    
    if existing_agent_id:
        try:
            agent = client.agents.get_agent(existing_agent_id)
            # Update existing agent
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
    print(f"Tools: fabric_dataagent_preview, file_search")
    print(f"Vector Store: {vector_store.id} ({len(kb_files)} KB articles)")
    print("\nNext steps:")
    print("  1. Deploy Operations Agent: python deploy/deploy_operations_agent.py")
    print("  2. Configure Power Automate flow (see quickstart.md Step 6)")
    print("  3. Verify: python tests/test_foundry_agent.py")
    print("=" * 60)


if __name__ == "__main__":
    main()

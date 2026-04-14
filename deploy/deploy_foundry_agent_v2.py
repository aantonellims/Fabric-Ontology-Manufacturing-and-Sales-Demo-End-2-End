"""Deploy Foundry Agent V2 with V2 Data Agent tool and extended KB (10 articles).

Creates SG-FoundryAgent-V2 — a new Foundry Agent version that uses:
  - V2 Data Agent (manufacturing + sales/logistics ontology)
  - 10 KB articles (8 manufacturing + KB-009 supply chain + KB-010 customer escalation)
  - V2 system prompt with Business Impact, Customer Impact, Logistics Impact sections

Does NOT modify the existing V1 Foundry Agent.

Usage:
    python deploy/deploy_foundry_agent_v2.py
"""

import json
import sys
from pathlib import Path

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


CONFIG_PATH = "ontologies/SaintGobain/config.json"
KB_DIR = Path("ontologies/SaintGobain/foundry-agent/knowledge")
PROMPT_PATH = Path("ontologies/SaintGobain/foundry-agent/system-prompt.md")


def main():
    print("=" * 60)
    print("Deploying Foundry Agent V2 (Sales & Logistics Impact)")
    print("=" * 60)

    # Load config
    print("\n[1/7] Loading config...")
    config = json.load(open(CONFIG_PATH))
    v2_config = config["foundryAgentV2"]
    project_endpoint = v2_config["projectEndpoint"]
    model_name = v2_config["model"]
    agent_name = v2_config.get("agentName", "SG-FoundryAgent-V2")
    print(f"  Project: {project_endpoint[:60]}...")
    print(f"  Model: {model_name}")
    print(f"  Agent: {agent_name}")

    # Authenticate
    print("\n[2/7] Authenticating to Azure AI Foundry...")
    credential = DefaultAzureCredential()
    project = AIProjectClient(endpoint=project_endpoint, credential=credential)
    openai = project.get_openai_client()
    print("  ✓ Connected")

    # Load system prompt (V2 with business impact sections)
    print("\n[3/7] Loading V2 system prompt...")
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    print(f"  ✓ {len(system_prompt)} chars")

    # Find KB articles (all 10)
    print("\n[4/7] Finding KB articles...")
    kb_files = sorted(KB_DIR.glob("*.md"))
    print(f"  ✓ {len(kb_files)} articles:")
    for f in kb_files:
        print(f"    {f.name}")

    # Create vector store and upload
    print("\n[5/7] Creating vector store...")
    existing_vs_id = v2_config.get("vectorStoreId")
    vector_store = None

    if existing_vs_id:
        try:
            vector_store = openai.vector_stores.retrieve(existing_vs_id)
            print(f"  ✓ Reusing vector store: {existing_vs_id}")
        except Exception:
            print(f"  → Existing VS not found, creating new")

    if not vector_store:
        vector_store = openai.vector_stores.create(name="SG-KnowledgeBase-V2")
        print(f"  ✓ Created: {vector_store.id}")
        for kb_file in kb_files:
            print(f"    Uploading {kb_file.name}...")
            with open(kb_file, "rb") as f:
                openai.vector_stores.files.upload_and_poll(
                    vector_store_id=vector_store.id, file=f
                )
        print(f"  ✓ {len(kb_files)} files indexed")

    # Build tools
    print("\n[6/7] Creating/updating agent...")
    tools = [FileSearchTool(vector_store_ids=[vector_store.id])]

    # Try to find Fabric connection for Data Agent V2 tool
    fabric_connection_id = v2_config.get("fabricConnectionId")
    fabric_connection_name = v2_config.get("fabricConnectionName")

    if not fabric_connection_id:
        # Try V1's connection (same Fabric workspace)
        v1_fc_id = config.get("foundryAgent", {}).get("fabricConnectionId")
        v1_fc_name = config.get("foundryAgent", {}).get("fabricConnectionName")
        if v1_fc_id:
            fabric_connection_id = v1_fc_id
            fabric_connection_name = v1_fc_name
            print(f"  ✓ Reusing V1 Fabric connection: {fabric_connection_name or fabric_connection_id}")

    if not fabric_connection_id:
        # Scan connections
        try:
            for c in project.connections.list():
                cname = getattr(c, "name", "")
                ctype = str(getattr(c, "type", ""))
                if "fabric" in ctype.lower() or "fabric" in cname.lower():
                    fabric_connection_id = c.id
                    fabric_connection_name = cname
                    print(f"  ✓ Discovered Fabric connection: {cname}")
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
        print(f"  Tools: file_search, microsoft_fabric")
    else:
        print(f"  Tools: file_search (Fabric tool skipped — no connection)")

    # Create agent version
    agent = project.agents.create_version(
        agent_name=agent_name,
        definition=PromptAgentDefinition(
            model=model_name,
            instructions=system_prompt,
            tools=tools,
        ),
        description="V2 Manufacturing + Sales/Logistics impact analysis agent with anomaly→revenue tracing",
    )
    print(f"  ✓ Agent: {agent.name} (version {agent.version})")

    # Save config
    print("\n[7/7] Saving config...")
    config["foundryAgentV2"]["agentId"] = agent.id
    config["foundryAgentV2"]["agentName"] = agent.name
    config["foundryAgentV2"]["agentVersion"] = str(agent.version)
    config["foundryAgentV2"]["vectorStoreId"] = vector_store.id
    if fabric_connection_id:
        config["foundryAgentV2"]["fabricConnectionId"] = fabric_connection_id
    if fabric_connection_name:
        config["foundryAgentV2"]["fabricConnectionName"] = fabric_connection_name
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)
    print(f"  ✓ Saved to config.json")

    print("\n" + "=" * 60)
    print("Foundry Agent V2 Deployed")
    print("=" * 60)
    print(f"  Agent: {agent.name} v{agent.version}")
    print(f"  Model: {model_name}")
    print(f"  KB: {len(kb_files)} articles (inc. KB-009 Supply Chain, KB-010 Customer Escalation)")
    print(f"  Vector Store: {vector_store.id}")
    tool_str = "file_search" + (", microsoft_fabric" if fabric_connection_id else "")
    print(f"  Tools: {tool_str}")
    print(f"\n  V2 additions:")
    print(f"    - Business Impact Assessment (anomaly → revenue at risk)")
    print(f"    - Customer Impact (priority tiers, escalation per KB-010)")
    print(f"    - Logistics Impact (active shipments, truck actions)")


if __name__ == "__main__":
    main()

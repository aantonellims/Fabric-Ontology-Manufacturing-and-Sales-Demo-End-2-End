"""Test Foundry Agent V2 invocation with correct agent ID and SDK API."""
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

# Get OpenAI client for Responses API approach
openai = project.get_openai_client()

# The agent ID is "SG-FoundryAgent-V2" (without :1)
agent_name = "SG-FoundryAgent-V2"


def test_query(query, label=""):
    """Test a query using the Responses API."""
    print(f"\n{'='*60}")
    print(f"[{label}] {query}")
    print(f"{'='*60}")
    
    try:
        response = openai.responses.create(
            model=agent_name,
            input=query,
        )
        
        status = getattr(response, "status", "unknown")
        print(f"Status: {status}")
        
        # Extract text
        output = getattr(response, "output", [])
        for item in output:
            item_type = getattr(item, "type", "")
            if item_type == "message":
                content = getattr(item, "content", [])
                for c in content:
                    if getattr(c, "type", "") == "output_text":
                        text = getattr(c, "text", "")
                        print(f"\nResponse ({len(text)} chars):")
                        print("-" * 40)
                        print(text[:2000])
                        if len(text) > 2000:
                            print(f"\n... ({len(text) - 2000} more chars)")
                        print("-" * 40)
                        return text
        
        # If no text found, show raw
        print(f"Raw response: {str(response)[:500]}")
        return ""
        
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}")
        return None


# Test 1: Simple query
r1 = test_query("List all plants", "Baseline: Plants")

# Test 2: Cross-domain query
r2 = test_query("Which customers order products from the Aachen plant?", "CROSS-DOMAIN")

if r2:
    expected = ["Bouygues", "Skanska", "Velux", "Vinci"]
    found = [c for c in expected if c.lower() in r2.lower()]
    if found:
        print(f"\n✓ CROSS-DOMAIN SUCCESS: Found {len(found)} customers: {', '.join(found)}")
    elif "error" in r2.lower() or "technical" in r2.lower() or "unable" in r2.lower():
        print(f"\n✗ CROSS-DOMAIN STILL FAILING: Response mentions errors")
    else:
        print(f"\n⚠ Response received but expected customers not found")

print(f"\n{'='*60}")
print("DONE")
print(f"{'='*60}")

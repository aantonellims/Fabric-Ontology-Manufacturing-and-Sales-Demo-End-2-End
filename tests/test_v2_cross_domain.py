"""Test V2 Foundry Agent cross-domain query after DIM_WORKORDER fix.

Sends the exact failing query "Which customers order products from the Aachen plant?"
to the V2 Foundry Agent via Azure AI Foundry REST API.
"""
import json
import sys
import urllib.request
import urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential


def load_config():
    with open("ontologies/SaintGobain/config.json") as f:
        return json.load(f)


def invoke_agent(project_endpoint, agent_name, input_text, token):
    """Invoke the Foundry Agent via REST API."""
    url = f"{project_endpoint}/openai/v1/responses"
    body = {
        "input": input_text,
        "agent_reference": {"name": agent_name, "type": "agent_reference"},
        "tool_choice": "auto",
        "store": True
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def extract_text(response):
    for item in response.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    return c.get("text", "")
    return ""


def main():
    config = load_config()
    foundry_v2 = config.get("foundryAgentV2", {})
    project_endpoint = foundry_v2.get("projectEndpoint")
    agent_name = foundry_v2.get("agentName", "SG-FoundryAgent-V2")
    agent_id = foundry_v2.get("agentId")

    if not project_endpoint or not agent_id:
        print("ERROR: foundryAgentV2 not configured in config.json")
        sys.exit(1)

    print(f"Agent: {agent_name} ({agent_id})")
    print(f"Endpoint: {project_endpoint}")

    # Authenticate
    print("\n[1] Authenticating...")
    cred = DefaultAzureCredential()
    token = cred.get_token("https://ai.azure.com/.default").token
    print("    Token acquired")

    # Queries to test
    queries = [
        ("Baseline: Plants", "List all plants"),
        ("Baseline: Customers", "List all customers with their priority tiers"),
        ("WorkOrder dependency", "List all work orders with their assigned production lines and products"),
        ("CROSS-DOMAIN", "Which customers order products from the Aachen plant?"),
        ("Revenue at risk", "What is the total revenue at risk from products manufactured at the Aachen plant? Show affected customers and their priority tiers."),
    ]

    for label, query in queries:
        print(f"\n{'='*60}")
        print(f"[{label}]")
        print(f"Query: {query}")
        print(f"{'='*60}")

        try:
            resp = invoke_agent(project_endpoint, agent_name, query, token)
            status = resp.get("status", "unknown")
            text = extract_text(resp)
            print(f"Status: {status}")
            if text:
                print(f"\nResponse ({len(text)} chars):")
                print("-" * 40)
                print(text[:2000])
                if len(text) > 2000:
                    print(f"\n... ({len(text) - 2000} more chars)")
                print("-" * 40)

                # Validate cross-domain query
                if label == "CROSS-DOMAIN":
                    expected_customers = ["Bouygues", "Skanska", "Velux", "Vinci"]
                    found = [c for c in expected_customers if c.lower() in text.lower()]
                    if found:
                        print(f"\n✓ CROSS-DOMAIN SUCCESS: Found customers: {', '.join(found)}")
                    else:
                        print(f"\n⚠ CROSS-DOMAIN: None of expected customers found in response")
                    if "error" in text.lower() or "technical" in text.lower():
                        print("✗ Response still mentions errors — fix may not be fully propagated")
            else:
                print("  No text in response")
                print(f"  Raw: {json.dumps(resp, indent=2)[:500]}")

        except urllib.error.HTTPError as exc:
            err = exc.read().decode() if exc.fp else ""
            print(f"  HTTP {exc.code}: {err[:500]}")
        except Exception as exc:
            print(f"  Error: {type(exc).__name__}: {exc}")

    print(f"\n{'='*60}")
    print("VALIDATION COMPLETE")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()

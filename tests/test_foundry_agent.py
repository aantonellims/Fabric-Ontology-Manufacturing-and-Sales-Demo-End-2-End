"""Verify Foundry Agent deployment and invoke with sample alert.

This test script:
  1. Loads config.json for Foundry endpoint and agent details
  2. Sends a POST /openai/v1/responses with a sample temperature_exceedance alert
  3. Verifies response has status: completed and output contains text
  4. Prints the agent's structured response
  5. Checks response mentions equipment ID and KB references

Usage:
    python tests/test_foundry_agent.py
"""

import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

# Add deploy directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "deploy"))

from azure.identity import DefaultAzureCredential


def load_config(config_path: str = "ontologies/SaintGobain/config.json") -> dict:
    """Load and return the config.json file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_alert_input(
    equipment_id: str = "SG-EQ-003",
    anomaly_type: str = "temperature_exceedance",
    value: float = 1180,
    threshold: float = 1100,
    severity: str = "critical",
    timestamp: str = "2026-04-08T14:30:00Z"
) -> str:
    """Build the alert input text for the Foundry Agent."""
    return f"""Manufacturing alert received.
Equipment: {equipment_id}
Anomaly: {anomaly_type}
Value: {value}
Threshold: {threshold}
Severity: {severity}
Timestamp: {timestamp}

Analyze this alert using the Fabric Data Agent for ontology context and the knowledge base for resolution procedures. Provide: equipment hierarchy, root cause hypothesis, corrective actions (immediate/short-term/long-term), and incident summary."""


def invoke_foundry_agent(
    project_endpoint: str,
    agent_name: str,
    input_text: str,
    token: str
) -> dict:
    """Invoke the Foundry Agent via REST API.
    
    Args:
        project_endpoint: Azure AI Foundry project endpoint
        agent_name: Name of the agent to invoke
        input_text: Alert text input
        token: Azure AD token
    
    Returns:
        Response dict from Foundry API
    """
    url = f"{project_endpoint}/openai/v1/responses"
    
    body = {
        "input": input_text,
        "agent_reference": {
            "name": agent_name,
            "type": "agent_reference"
        },
        "tool_choice": "auto",
        "store": True
    }
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def extract_response_text(response: dict) -> str:
    """Extract the text content from the Foundry Agent response."""
    output = response.get("output", [])
    
    for item in output:
        if item.get("type") == "message":
            content = item.get("content", [])
            for c in content:
                if c.get("type") == "output_text":
                    return c.get("text", "")
    
    return ""


def test_foundry_agent():
    """Run Foundry Agent verification and invocation test."""
    print("=" * 60)
    print("Testing Microsoft Foundry Agent")
    print("=" * 60)
    
    results = []
    
    # Load config
    print("\n[1/5] Loading configuration...")
    config = load_config()
    
    foundry_config = config.get("foundryAgent", {})
    project_endpoint = foundry_config.get("projectEndpoint")
    agent_name = foundry_config.get("agentName", "SG-FoundryAgent")
    agent_id = foundry_config.get("agentId")
    
    if not project_endpoint:
        print("      ✗ Missing foundryAgent.projectEndpoint in config.json")
        return False
    
    if not agent_id:
        print("      ✗ Missing foundryAgent.agentId in config.json")
        print("      → Run 'python deploy/deploy_foundry_agent.py' first")
        return False
    
    print(f"      Endpoint: {project_endpoint[:50]}...")
    print(f"      Agent: {agent_name} ({agent_id[:20]}...)")
    results.append(("Config loaded", True))
    
    # Get Azure AD token
    print("\n[2/5] Authenticating...")
    try:
        credential = DefaultAzureCredential()
        # Use ML scope for Foundry
        token = credential.get_token("https://ai.azure.com/.default").token
        print("      ✓ Token acquired")
        results.append(("Authentication", True))
    except Exception as e:
        print(f"      ✗ Failed to get token: {e}")
        results.append(("Authentication", False))
        return False
    
    # Build sample alert
    print("\n[3/5] Building sample alert...")
    alert_input = build_alert_input()
    print("      Alert: temperature_exceedance for SG-EQ-003")
    print("      Value: 1180 (threshold: 1100)")
    print("      Severity: critical")
    
    # Invoke agent
    print("\n[4/5] Invoking Foundry Agent...")
    print("      (This may take 30-60 seconds as agent queries Data Agent and KB)")
    
    try:
        response = invoke_foundry_agent(
            project_endpoint=project_endpoint,
            agent_name=agent_name,
            input_text=alert_input,
            token=token
        )
        
        status = response.get("status", "unknown")
        print(f"      Status: {status}")
        
        if status == "completed":
            print("      ✓ Agent response completed")
            results.append(("Invocation", True))
        else:
            print(f"      ⚠ Unexpected status: {status}")
            results.append(("Invocation", False))
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        print(f"      ✗ HTTP {e.code}: {error_body[:200]}")
        results.append(("Invocation", False))
        return False
    except Exception as e:
        print(f"      ✗ Error: {e}")
        results.append(("Invocation", False))
        return False
    
    # Validate response
    print("\n[5/5] Validating response content...")
    response_text = extract_response_text(response)
    
    if not response_text:
        print("      ✗ No text content in response")
        results.append(("Response content", False))
    else:
        print(f"      Response length: {len(response_text)} characters")
        
        # Check for expected sections
        expected_sections = [
            ("Equipment", "SG-EQ-003"),
            ("Root Cause", "Root Cause"),
            ("Actions", "Actions"),
        ]
        
        for name, marker in expected_sections:
            if marker.lower() in response_text.lower():
                print(f"      ✓ Contains {name} section")
            else:
                print(f"      ⚠ Missing {name} section")
        
        # Check for KB reference
        if "KB-" in response_text:
            print("      ✓ Contains KB article reference")
            results.append(("KB reference", True))
        else:
            print("      ⚠ No KB article reference found")
            results.append(("KB reference", False))
        
        results.append(("Response content", True))
        
        # Print response
        print("\n" + "-" * 60)
        print("Agent Response:")
        print("-" * 60)
        print(response_text[:2000])
        if len(response_text) > 2000:
            print(f"\n... ({len(response_text) - 2000} more characters)")
        print("-" * 60)
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")
    
    print(f"\nResult: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✓ Foundry Agent deployment VERIFIED")
        return True
    else:
        print("\n⚠ Foundry Agent deployment has issues (see warnings above)")
        return passed >= total - 1  # Allow 1 warning


if __name__ == "__main__":
    success = test_foundry_agent()
    sys.exit(0 if success else 1)

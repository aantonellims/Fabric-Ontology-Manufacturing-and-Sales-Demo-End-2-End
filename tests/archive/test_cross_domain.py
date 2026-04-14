"""Test cross-domain GQL query that previously failed.

Validates the fix: DIM_WORKORDER table now exists, enabling the
Plant → ProductionLine → WorkOrder → Product → SalesOrderLine → SalesOrder → Customer
traversal path.

Tests the V2 Data Agent by sending the exact query that was failing:
"Which customers order products from the Aachen plant?"
"""
import json
import time
import urllib.request
import urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
da_v2_id = config["dataAgentV2"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def send_query(session_id, query, timeout_rounds=30):
    """Send a query to the Data Agent and wait for the response."""
    print(f"\n{'='*60}")
    print(f"QUERY: {query}")
    print(f"{'='*60}")

    msg_url = f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/sessions/{session_id}/messages"
    msg_body = {"content": query}
    req = urllib.request.Request(msg_url, data=json.dumps(msg_body).encode(), headers=h, method="POST")

    try:
        resp = urllib.request.urlopen(req)
        raw = resp.read()
        status_code = resp.status
        location = resp.headers.get("Location", "")
        retry_after = int(resp.headers.get("Retry-After", "5"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode() if exc.fp else ""
        status_code = exc.code
        location = exc.headers.get("Location", "")
        retry_after = int(exc.headers.get("Retry-After", "5"))

    if status_code == 202 and location:
        time.sleep(retry_after)
        for i in range(timeout_rounds):
            poll_req = urllib.request.Request(location, headers=h)
            try:
                op = json.loads(urllib.request.urlopen(poll_req).read())
            except urllib.error.HTTPError as exc:
                print(f"  Poll error {exc.code}: {exc.read().decode()[:200] if exc.fp else ''}")
                time.sleep(3)
                continue
            status = op.get("status", "")
            print(f"  [{i}] Status: {status}")
            if status == "Succeeded":
                # Try to get result
                try:
                    result_req = urllib.request.Request(location + "/result", headers=h)
                    result = json.loads(urllib.request.urlopen(result_req).read())
                    return result
                except urllib.error.HTTPError:
                    return op
            if status == "Failed":
                print(f"  FAILED: {json.dumps(op, indent=2)[:500]}")
                return op
            time.sleep(3)
        print("  TIMEOUT waiting for response")
        return None
    else:
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return {"raw": str(raw)[:500]}


def main():
    # Step 1: Create session
    print("=== Creating Data Agent V2 session ===")
    session_url = f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/sessions"
    req = urllib.request.Request(session_url, data=json.dumps({}).encode(), headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        session = json.loads(resp.read())
        session_id = session.get("sessionId", session.get("id", ""))
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"Session creation failed HTTP {exc.code}: {err[:500]}")
        return
    print(f"Session ID: {session_id}")

    # Test 1: Simple plant query (baseline — should always work)
    r1 = send_query(session_id, "List all plants with their names and locations")
    if r1:
        print(f"\nResponse preview: {json.dumps(r1, indent=2)[:800]}")

    # Test 2: Simple customer query (baseline for sales domain)
    r2 = send_query(session_id, "List all customers with their priority tier")
    if r2:
        print(f"\nResponse preview: {json.dumps(r2, indent=2)[:800]}")

    # Test 3: WorkOrder query (this depends on DIM_WORKORDER — the fix)
    r3 = send_query(session_id, "List all work orders with their product and line assignments")
    if r3:
        print(f"\nResponse preview: {json.dumps(r3, indent=2)[:800]}")

    # Test 4: THE CRITICAL CROSS-DOMAIN QUERY
    r4 = send_query(session_id, "Which customers order products from the Aachen plant?")
    if r4:
        print(f"\nResponse preview: {json.dumps(r4, indent=2)[:1500]}")

    # Test 5: Revenue at risk variant
    r5 = send_query(session_id,
        "What is the revenue at risk from products manufactured at Saint-Gobain Aachen Flat Glass? "
        "Show the affected customers, their priority tiers, and the revenue amounts.")
    if r5:
        print(f"\nResponse preview: {json.dumps(r5, indent=2)[:1500]}")

    print("\n" + "=" * 60)
    print("CROSS-DOMAIN VALIDATION COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()

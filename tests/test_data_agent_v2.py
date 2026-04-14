"""Test Data Agent V2 with natural language queries — simple to complex.

Creates a session and sends progressive queries to validate the agent
can translate natural language into GQL and return structured answers.

Levels:
  L1: Simple entity lookups
  L2: Single-hop relationship queries
  L3: Cross-domain bridge queries
  L4: Business intelligence queries
  L5: Complex multi-hop + analytical queries
"""
import json, time, urllib.request, urllib.error, sys
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
da_v2_id = config["dataAgentV2"]["id"]
if not da_v2_id:
    print("ERROR: dataAgentV2.id is null in config.json"); sys.exit(1)

token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def send_query(session_id, query, timeout_rounds=40):
    """Send a natural language query to the Data Agent, wait for response."""
    msg_url = f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/sessions/{session_id}/messages"
    req = urllib.request.Request(msg_url, data=json.dumps({"content": query}).encode(), headers=h, method="POST")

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
        if status_code not in (200, 202):
            return {"error": f"HTTP {status_code}: {raw[:300]}"}

    if status_code == 202 and location:
        time.sleep(retry_after)
        for i in range(timeout_rounds):
            try:
                poll_req = urllib.request.Request(location, headers=h)
                op = json.loads(urllib.request.urlopen(poll_req).read())
            except urllib.error.HTTPError:
                time.sleep(3)
                continue
            status = op.get("status", "")
            if status == "Succeeded":
                try:
                    result_req = urllib.request.Request(location + "/result", headers=h)
                    return json.loads(urllib.request.urlopen(result_req).read())
                except urllib.error.HTTPError:
                    return op
            if status == "Failed":
                return {"error": f"LRO failed: {json.dumps(op.get('error', {}))[:300]}"}
            time.sleep(3)
        return {"error": "TIMEOUT"}
    else:
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return {"raw": str(raw)[:500]}


def extract_answer(result):
    """Extract the agent's text answer from the API response."""
    if not result:
        return "[No response]"
    if "error" in result:
        return f"[ERROR: {result['error']}]"
    # The response structure varies — try common patterns
    if isinstance(result, dict):
        # Direct message content
        if "content" in result:
            return result["content"]
        # Messages array
        messages = result.get("messages", [])
        if messages:
            last = messages[-1] if isinstance(messages, list) else messages
            if isinstance(last, dict):
                return last.get("content", last.get("text", str(last)[:500]))
        # Value field
        if "value" in result:
            val = result["value"]
            if isinstance(val, list) and val:
                last = val[-1]
                if isinstance(last, dict):
                    return last.get("content", last.get("text", str(last)[:500]))
            return str(val)[:500]
    return str(result)[:500]


# ═══════════════════════════════════════════════════════════════
# QUERIES — Simple to Complex
# ═══════════════════════════════════════════════════════════════

queries = [
    # ── L1: Simple entity lookups ─────────────────────────────
    ("L1", "List all plants",
     "List all manufacturing plants with their names and countries"),

    ("L1", "List all customers",
     "List all customers with their name, country, and priority tier"),

    ("L1", "List all trucks",
     "List all trucks with their ID, carrier, and capacity in tons"),

    # ── L2: Single-hop relationship queries ───────────────────
    ("L2", "Bouygues orders",
     "What orders has Bouygues Construction placed? Show order IDs, status, and total value"),

    ("L2", "Delayed shipments",
     "Which shipments are currently delayed? Show the shipment ID, destination, and truck ID"),

    ("L2", "Aachen shipments",
     "What shipments depart from the Saint-Gobain Aachen Flat Glass plant?"),

    # ── L3: Cross-domain bridge queries ───────────────────────
    ("L3", "Products in order SG-SO-001",
     "What products are in sales order SG-SO-001? Show the product names and quantities"),

    ("L3", "Shipment origins",
     "For each shipment, show which plant it departs from and the destination city"),

    ("L3", "VW products",
     "What products does Volkswagen AG order? List the product names and quantities"),

    # ── L4: Business intelligence ─────────────────────────────
    ("L4", "Platinum customer revenue",
     "List all Platinum-tier customers and their total order values"),

    ("L4", "Truck fleet status",
     "Show each truck and the shipments it is carrying, including shipment status"),

    ("L4", "Aachen supply chain",
     "What customers receive shipments from the Aachen plant? Show customer names and shipment details"),

    # ── L5: Complex analytical ────────────────────────────────
    ("L5", "Revenue at risk",
     "If the Saint-Gobain Aachen Flat Glass plant has a production stoppage, "
     "what is the revenue at risk? Show affected customers, their priority tiers, "
     "and the order values that would be impacted"),

    ("L5", "Full supply chain trace",
     "Trace the full supply chain for order SG-SO-004: "
     "who is the customer, what products are ordered, "
     "which shipment carries it, what truck, and from which plant?"),

    ("L5", "Cross-domain impact",
     "Which Platinum-tier customers have orders with products manufactured at plants "
     "that currently have InTransit shipments? Show the customer name, order ID, "
     "and shipment status"),
]

# ═══════════════════════════════════════════════════════════════
# EXECUTE
# ═══════════════════════════════════════════════════════════════

print(f"Data Agent V2: {da_v2_id}")
print(f"Creating session...")

session_url = f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/sessions"
req = urllib.request.Request(session_url, data=json.dumps({}).encode(), headers=h, method="POST")
try:
    resp = urllib.request.urlopen(req)
    session = json.loads(resp.read())
    session_id = session.get("sessionId", session.get("id", ""))
except urllib.error.HTTPError as exc:
    err = exc.read().decode() if exc.fp else ""
    print(f"Session creation failed HTTP {exc.code}: {err[:500]}")
    sys.exit(1)

print(f"Session: {session_id}\n")

results = {"L1": [0,0], "L2": [0,0], "L3": [0,0], "L4": [0,0], "L5": [0,0]}
current_level = ""

for level, label, query in queries:
    if level != current_level:
        current_level = level
        level_titles = {
            "L1": "SIMPLE ENTITY LOOKUPS",
            "L2": "SINGLE-HOP RELATIONSHIPS", 
            "L3": "CROSS-DOMAIN BRIDGES",
            "L4": "BUSINESS INTELLIGENCE",
            "L5": "COMPLEX ANALYTICAL",
        }
        print(f"\n{'═'*70}")
        print(f"  {level}: {level_titles[level]}")
        print(f"{'═'*70}")

    print(f"\n  [{level}] {label}")
    print(f"  Q: {query[:90]}{'...' if len(query)>90 else ''}")
    
    result = send_query(session_id, query)
    answer = extract_answer(result)
    
    if "[ERROR" in answer or "[No response]" in answer:
        print(f"  ✗ {answer[:200]}")
        results[level][1] += 1
    else:
        # Truncate long answers for display
        lines = answer.split("\n")
        preview = "\n    ".join(lines[:8])
        if len(lines) > 8:
            preview += f"\n    ... ({len(lines)-8} more lines)"
        print(f"  ✓ Agent responded ({len(answer)} chars)")
        print(f"    {preview[:600]}")
        results[level][0] += 1

# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════

print(f"\n{'═'*70}")
print(f"  DATA AGENT V2 TEST SUMMARY")
print(f"{'═'*70}")
total_pass = sum(r[0] for r in results.values())
total_fail = sum(r[1] for r in results.values())
for level in ("L1", "L2", "L3", "L4", "L5"):
    p, f = results[level]
    icon = "✓" if f == 0 else "✗" if p == 0 else "◐"
    level_titles = {"L1": "Entity Lookups", "L2": "Relationships",
                    "L3": "Cross-Domain", "L4": "Business Intel", "L5": "Complex Analytical"}
    print(f"  {icon} {level} {level_titles[level]:20s}: {p}/{p+f} passed")
print(f"\n  TOTAL: {total_pass}/{total_pass+total_fail} responded")
print(f"{'═'*70}")

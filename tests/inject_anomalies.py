"""Inject a single anomaly to trigger one Operations Agent rule.

Usage:
  python tests/inject_anomalies.py              # default: temperature exceedance on SG-SN-015
  python tests/inject_anomalies.py temperature   # SG-SN-015 Autoclave Temp = 1250 C (threshold 1100)
  python tests/inject_anomalies.py fault          # SG-EQ-004 Magnetron Sputter Coater = Fault
  python tests/inject_anomalies.py oee            # SG-LN-001 Float Line 1 OEE = 48%
  python tests/inject_anomalies.py maintenance    # SG-EQ-008 Autoclave Unit = Maintenance

Note: SG-SN-015 (Autoclave Temperature) is confirmed to resolve correctly via the Fabric Data Agent.
      Other sensors (SG-SN-001, SG-SN-003, SG-SN-005) have hierarchy resolution issues.
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from azure.identity import DefaultAzureCredential

config = json.load(open("ontologies/SaintGobain/config.json"))
query_uri = config["kqlDatabase"]["queryServiceUri"]
db_name = config["kqlDatabase"]["name"]

credential = DefaultAzureCredential()
token = credential.get_token("https://api.kusto.windows.net/.default").token


def ingest(kql):
    body = json.dumps({"db": db_name, "csl": kql}).encode("utf-8")
    req = urllib.request.Request(
        f"{query_uri}/v1/rest/mgmt", data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status == 200


now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
choice = sys.argv[1] if len(sys.argv) > 1 else "temperature"

ANOMALIES = {
    "temperature": {
        "table": "SensorTelemetry",
        # Using SG-SN-015 (Autoclave Temperature on Autoclave Unit SG-EQ-008)
        # This sensor was confirmed to resolve correctly via Data Agent
        # Threshold in Operations Agent is 1100, so inject 1250
        "row": f"SG-SN-015,{now},1250,Celsius,Good",
        "desc": "SG-SN-015 Autoclave Temperature = 1250 C (threshold 1100)",
        "rule": "Sensor Temperature",
    },
    "fault": {
        "table": "EquipmentStatus",
        "row": f"SG-EQ-004,{now},Fault,8520.5,45230",
        "desc": "SG-EQ-004 Magnetron Sputter Coater = Fault",
        "rule": "Equipment Fault",
    },
    "oee": {
        "table": "ProductionMetrics",
        "row": f"SG-LN-001,{now},320,4.2,48.0",
        "desc": "SG-LN-001 Float Line 1 OEE = 48% (threshold 75%)",
        "rule": "Production Line OEE",
    },
    "maintenance": {
        "table": "EquipmentStatus",
        "row": f"SG-EQ-008,{now},Maintenance,16900.0,98450",
        "desc": "SG-EQ-008 Autoclave Unit = Maintenance",
        "rule": "Maintenance Status",
    },
}

if choice not in ANOMALIES:
    print(f"Unknown anomaly type: {choice}")
    print(f"Valid choices: {', '.join(ANOMALIES.keys())}")
    sys.exit(1)

a = ANOMALIES[choice]
print(f"Injecting single anomaly: {a['desc']}")
print(f"  Table: {a['table']}")
print(f"  Rule:  {a['rule']}")
print(f"  Time:  {now}")
print()

kql = f".ingest inline into table {a['table']} <|\n{a['row']}"
ok = ingest(kql)
print(f"  {'OK' if ok else 'FAILED'}")
print()
print("Wait 1-5 minutes for the Operations Agent evaluation cycle.")
print("Check: Teams notification + Power Automate run history")
print("Check: Teams notifications + Power Automate run history")

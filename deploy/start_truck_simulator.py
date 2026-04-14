"""Truck GPS telemetry simulator for Fabric Eventhouse.

Generates realistic GPS telemetry for trucks on European routes, interpolating
GPS positions between waypoints with speed, heading, and status variations.
Ingests data into the TruckTelemetry KQL table via streaming ingestion.

Usage:
    python deploy/start_truck_simulator.py [--duration 300] [--interval 30]
"""
import json, math, random, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from azure.identity import DefaultAzureCredential

CONFIG = "ontologies/SaintGobain/config.json"
ROUTES = "ontologies/SaintGobain/simulator/truck_routes.json"

with open(CONFIG) as f:
    config = json.load(f)
with open(ROUTES) as f:
    routes = json.load(f)

kql_uri = config["kqlDatabase"]["queryServiceUri"]
kql_db_name = config["kqlDatabase"]["name"]

token = DefaultAzureCredential().get_token("https://api.kusto.windows.net/.default").token

def kql_ingest(command):
    url = f"{kql_uri}/v1/rest/mgmt"
    body = {"csl": command, "db": kql_db_name}
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"KQL Error: {err[:300]}")
        return None

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def bearing(lat1, lon1, lat2, lon2):
    dlon = math.radians(lon2 - lon1)
    x = math.sin(dlon) * math.cos(math.radians(lat2))
    y = math.cos(math.radians(lat1)) * math.sin(math.radians(lat2)) - \
        math.sin(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.cos(dlon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360

def interpolate(lat1, lon1, lat2, lon2, fraction):
    return lat1 + (lat2 - lat1) * fraction, lon1 + (lon2 - lon1) * fraction

# Truck-to-route assignments
truck_routes = {
    "SG-TRK-001": "ROUTE-001",  # Aachen → Paris
    "SG-TRK-002": "ROUTE-005",  # Aniche → Lyon
    "SG-TRK-003": "ROUTE-002",  # Herzogenrath → Amsterdam
    "SG-TRK-004": "ROUTE-003",  # Chemillé → Brussels
    "SG-TRK-005": "ROUTE-004",  # Serémange → Munich
    "SG-TRK-006": "ROUTE-001",  # Also Aachen → Paris (staggered)
}

# Initialize truck positions along routes
truck_state = {}
route_map = {}
route_list = routes if isinstance(routes, list) else routes.get("routes", [])
for r in route_list:
    route_map[r["routeId"]] = r

for truck_id, route_id in truck_routes.items():
    route = route_map[route_id]
    truck_state[truck_id] = {
        "routeId": route_id,
        "progress": random.uniform(0, 0.3),  # start 0-30% along route
        "speed": random.uniform(70, 100),
        "status": "InTransit",
        "waypoints": route["waypoints"],
    }

def get_position(state):
    """Get current lat/lon from waypoints and progress."""
    wps = state["waypoints"]
    total_segments = len(wps) - 1
    raw_pos = state["progress"] * total_segments
    seg = min(int(raw_pos), total_segments - 1)
    frac = raw_pos - seg
    wp1, wp2 = wps[seg], wps[min(seg + 1, total_segments)]
    lat, lon = interpolate(wp1["lat"], wp1["lon"], wp2["lat"], wp2["lon"], frac)
    hdg = bearing(wp1["lat"], wp1["lon"], wp2["lat"], wp2["lon"])
    return lat, lon, hdg

def generate_telemetry(truck_id, state, ts):
    """Generate one telemetry row."""
    lat, lon, hdg = get_position(state)

    # Add realistic noise
    lat += random.gauss(0, 0.001)
    lon += random.gauss(0, 0.001)
    speed = state["speed"] + random.gauss(0, 5)
    speed = max(0, min(130, speed))
    hdg = (hdg + random.gauss(0, 3)) % 360

    # Determine status
    status = state["status"]
    if state["progress"] >= 0.98:
        status = "Arrived"
    elif random.random() < 0.02:
        status = "Stopped"  # traffic/rest stop
    else:
        status = "InTransit"

    # ETA
    remaining = (1.0 - state["progress"]) * sum(
        haversine(w1["lat"], w1["lon"], w2["lat"], w2["lon"])
        for w1, w2 in zip(state["waypoints"][:-1], state["waypoints"][1:])
    )
    hours_remaining = remaining / max(speed, 1)
    eta = ts + timedelta(hours=hours_remaining)

    return {
        "Timestamp": ts.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "TruckId": truck_id,
        "Latitude": round(lat, 6),
        "Longitude": round(lon, 6),
        "Speed": round(speed, 1),
        "Heading": round(hdg, 1),
        "TruckStatus": status,
        "ETA": eta.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "RouteId": state["routeId"],
        "ShipmentId": "",  # filled in production
    }


def advance_truck(state, interval_sec):
    """Advance truck along route by interval."""
    if state["status"] == "Arrived":
        # Reset — start new delivery
        state["progress"] = 0
        state["speed"] = random.uniform(70, 100)
        state["status"] = "InTransit"
        return

    # Speed variation
    state["speed"] += random.gauss(0, 2)
    state["speed"] = max(40, min(120, state["speed"]))

    # Progress based on speed
    total_dist = sum(
        haversine(w1["lat"], w1["lon"], w2["lat"], w2["lon"])
        for w1, w2 in zip(state["waypoints"][:-1], state["waypoints"][1:])
    )
    km_in_interval = state["speed"] * (interval_sec / 3600)
    state["progress"] += km_in_interval / max(total_dist, 1)
    state["progress"] = min(1.0, state["progress"])


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Truck telemetry simulator")
    parser.add_argument("--duration", type=int, default=300, help="Duration in seconds")
    parser.add_argument("--interval", type=int, default=30, help="Interval between readings (seconds)")
    parser.add_argument("--batch-size", type=int, default=6, help="Rows per ingest batch")
    args = parser.parse_args()

    print("=" * 60)
    print("Truck Telemetry Simulator")
    print("=" * 60)
    print(f"Duration: {args.duration}s | Interval: {args.interval}s | Trucks: {len(truck_routes)}")
    print(f"KQL DB: {kql_db_name}")
    print()

    start = time.time()
    total_rows = 0

    while time.time() - start < args.duration:
        ts = datetime.now(timezone.utc)
        rows = []

        for truck_id, state in truck_state.items():
            row = generate_telemetry(truck_id, state, ts)
            rows.append(row)
            advance_truck(state, args.interval)

        # Build inline ingestion command
        csv_lines = []
        for r in rows:
            csv_lines.append(
                f"{r['Timestamp']},{r['TruckId']},{r['Latitude']},{r['Longitude']},"
                f"{r['Speed']},{r['Heading']},{r['TruckStatus']},{r['ETA']},"
                f"{r['RouteId']},{r['ShipmentId']}"
            )
        csv_block = "\n".join(csv_lines)
        cmd = f".ingest inline into table TruckTelemetry <|\n{csv_block}"

        result = kql_ingest(cmd)
        total_rows += len(rows)
        elapsed = int(time.time() - start)
        print(f"  [{elapsed:>4}s] Ingested {len(rows)} rows (total: {total_rows})")

        if time.time() - start + args.interval < args.duration:
            time.sleep(args.interval)

    print(f"\n✓ Simulator complete: {total_rows} rows ingested in {int(time.time()-start)}s")


if __name__ == "__main__":
    main()

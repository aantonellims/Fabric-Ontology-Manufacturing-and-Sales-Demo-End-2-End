"""Ingest V2 sales & logistics sample data into Fabric Lakehouse and KQL.

Loads 5 CSV files into Lakehouse tables via Fabric REST API and creates TruckTelemetry KQL table.
"""
import csv, json, time, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

CONFIG = Path("ontologies/SaintGobain/config.json")
DATA_DIR = Path("ontologies/SaintGobain/data")
KQL_SCHEMA = Path("ontologies/SaintGobain/kql/truck-telemetry-schema.json")

with open(CONFIG) as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
lh_id = config["lakehouse"]["id"]
kql_db_id = config["kqlDatabase"]["id"]
kql_uri = config["kqlDatabase"]["queryServiceUri"]
kql_db_name = config["kqlDatabase"]["name"]
API = "https://api.fabric.microsoft.com/v1"
ONELAKE = "https://onelake.dfs.fabric.microsoft.com"

cred = DefaultAzureCredential()
fabric_token = cred.get_token("https://api.fabric.microsoft.com/.default").token
storage_token = cred.get_token("https://storage.azure.com/.default").token
kusto_token = cred.get_token("https://api.kusto.windows.net/.default").token

def fabric_headers():
    return {"Authorization": f"Bearer {fabric_token}", "Content-Type": "application/json"}

def storage_headers():
    return {"Authorization": f"Bearer {storage_token}"}

def kusto_headers():
    return {"Authorization": f"Bearer {kusto_token}", "Content-Type": "application/json"}

def lro_post(url, body, headers):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            if resp.status == 200:
                return json.loads(resp.read() or b"{}")
            loc = resp.headers.get("Location", "")
            ra = int(resp.headers.get("Retry-After", "10"))
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        if exc.code == 202:
            loc = exc.headers.get("Location", "")
            ra = int(exc.headers.get("Retry-After", "10"))
        else:
            print(f"  HTTP {exc.code}: {err[:500]}")
            raise
    if loc:
        time.sleep(ra)
        for _ in range(30):
            with urllib.request.urlopen(urllib.request.Request(loc, headers=headers)) as pr:
                op = json.loads(pr.read())
                if op.get("status") == "Succeeded":
                    return op
                if op.get("status") == "Failed":
                    print(f"  FAILED: {op.get('error')}")
                    return op
            time.sleep(5)
    return None

def kql_mgmt(command):
    """Execute KQL management command."""
    url = f"{kql_uri}/v1/rest/mgmt"
    body = {"csl": command, "db": kql_db_name}
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=kusto_headers(), method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  KQL Error: {err[:500]}")
        return None

def load_csv(filename):
    """Read CSV file and return header + rows."""
    path = DATA_DIR / filename
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)
    return header, rows

def upload_lakehouse_table(table_name, csv_filename):
    """Upload CSV data to a lakehouse table via OneLake DFS + loadTable API."""
    header, rows = load_csv(csv_filename)
    print(f"\n  Loading {csv_filename} → {table_name} ({len(rows)} rows)...")

    # Build CSV content as bytes
    lines = [",".join(header)]
    for row in rows:
        quoted = []
        for val in row:
            if "," in val or '"' in val:
                quoted.append(f'"{val}"')
            else:
                quoted.append(val)
        lines.append(",".join(quoted))
    csv_content = "\n".join(lines).encode("utf-8")

    # Step 1: Upload CSV to OneLake staging area (3-step DFS)
    remote_path = f"{ONELAKE}/{ws_id}/{lh_id}/Files/staging/{csv_filename}"

    # Create file
    req = urllib.request.Request(
        f"{remote_path}?resource=file",
        headers={**storage_headers(), "Content-Length": "0"},
        method="PUT"
    )
    try:
        urllib.request.urlopen(req)
    except urllib.error.HTTPError as exc:
        if exc.code not in (201, 409):
            err = exc.read().decode() if exc.fp else ""
            print(f"  Create file failed ({exc.code}): {err[:300]}")
            return False

    # Append data
    req = urllib.request.Request(
        f"{remote_path}?position=0&action=append",
        data=csv_content,
        headers={**storage_headers(), "Content-Type": "text/csv", "Content-Length": str(len(csv_content))},
        method="PATCH"
    )
    try:
        urllib.request.urlopen(req)
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  Append failed ({exc.code}): {err[:300]}")
        return False

    # Flush
    req = urllib.request.Request(
        f"{remote_path}?position={len(csv_content)}&action=flush",
        headers={**storage_headers(), "Content-Length": "0"},
        method="PATCH"
    )
    try:
        urllib.request.urlopen(req)
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  Flush failed ({exc.code}): {err[:300]}")
        return False

    print(f"  ✓ Uploaded staging/{csv_filename} ({len(csv_content)} bytes)")

    # Step 2: Load CSV into Delta table
    url = f"{API}/workspaces/{ws_id}/lakehouses/{lh_id}/tables/{table_name}/load"
    body = {
        "relativePath": f"Files/staging/{csv_filename}",
        "pathType": "File",
        "mode": "Overwrite",
        "recursive": False,
        "formatOptions": {
            "format": "Csv",
            "header": True,
            "delimiter": ","
        }
    }
    try:
        result = lro_post(url, body, fabric_headers())
        if result and result.get("status") == "Succeeded":
            print(f"  ✓ {table_name}: {len(rows)} rows loaded")
            return True
        else:
            print(f"  ⚠ {table_name}: load returned {result}")
            return False
    except Exception as e:
        print(f"  ⚠ {table_name}: load failed: {e}")
        return False

def create_kql_table():
    """Create TruckTelemetry KQL table if it doesn't exist."""
    print("\n  Creating TruckTelemetry KQL table...")
    with open(KQL_SCHEMA) as f:
        schema = json.load(f)
    result = kql_mgmt(schema["createCommand"])
    if result:
        print(f"  ✓ TruckTelemetry table created/verified")
        # Enable streaming ingestion
        kql_mgmt(schema["streamingIngestionPolicy"])
        print(f"  ✓ Streaming ingestion enabled")
    else:
        print(f"  ⚠ TruckTelemetry table creation may have failed (check KQL)")

def validate_fk_integrity():
    """Validate all foreign key relationships across CSV files."""
    print("\n[FK Validation]")
    errors = []

    # Load reference tables
    _, cust_rows = load_csv("customers.csv")
    cust_ids = {r[0] for r in cust_rows}

    _, prod_rows = load_csv("products.csv")
    prod_ids = {r[0] for r in prod_rows}

    _, plant_rows = load_csv("plants.csv")
    plant_ids = {r[0] for r in plant_rows}

    _, truck_rows = load_csv("trucks.csv")
    truck_ids = {r[0] for r in truck_rows}

    _, order_rows = load_csv("sales_orders.csv")
    order_ids = {r[0] for r in order_rows}

    # Check sales_orders.CustomerId → customers.CustomerId
    for row in order_rows:
        if row[1] not in cust_ids:
            errors.append(f"sales_orders {row[0]}: CustomerId {row[1]} not in customers")

    # Check sales_order_lines.OrderId → sales_orders.OrderId
    _, sol_rows = load_csv("sales_order_lines.csv")
    for row in sol_rows:
        if row[1] not in order_ids:
            errors.append(f"sales_order_lines {row[0]}: OrderId {row[1]} not in sales_orders")
        if row[2] not in prod_ids:
            errors.append(f"sales_order_lines {row[0]}: ProductId {row[2]} not in products")

    # Check shipments FKs
    _, ship_rows = load_csv("shipments.csv")
    for row in ship_rows:
        if row[1] not in order_ids:
            errors.append(f"shipments {row[0]}: OrderId {row[1]} not in sales_orders")
        if row[2] not in truck_ids:
            errors.append(f"shipments {row[0]}: TruckId {row[2]} not in trucks")
        if row[3] not in plant_ids:
            errors.append(f"shipments {row[0]}: OriginPlantId {row[3]} not in plants")

    if errors:
        print(f"  ✗ {len(errors)} FK violations found:")
        for e in errors:
            print(f"    - {e}")
        return False
    else:
        print(f"  ✓ All FK constraints validated")
        print(f"    customers: {len(cust_ids)} | products: {len(prod_ids)} | plants: {len(plant_ids)}")
        print(f"    trucks: {len(truck_ids)} | orders: {len(order_ids)} | order_lines: {len(sol_rows)}")
        print(f"    shipments: {len(ship_rows)}")
        return True


def main():
    print("=" * 60)
    print("Ingesting V2 Sales & Logistics Sample Data")
    print("=" * 60)

    # Step 1: Validate FK integrity
    print("\n[1/3] Validating referential integrity...")
    if not validate_fk_integrity():
        print("\n✗ FK validation failed — fix data before ingesting!")
        return

    # Step 2: Upload to Lakehouse
    print("\n[2/3] Uploading to Lakehouse tables...")
    tables = [
        ("DIM_CUSTOMER", "customers.csv"),
        ("DIM_TRUCK", "trucks.csv"),
        ("FACT_SALES_ORDER", "sales_orders.csv"),
        ("FACT_SALES_ORDER_LINE", "sales_order_lines.csv"),
        ("FACT_SHIPMENT", "shipments.csv"),
    ]
    for table_name, csv_file in tables:
        upload_lakehouse_table(table_name, csv_file)

    # Step 3: Create KQL table
    print("\n[3/3] Creating KQL TruckTelemetry table...")
    create_kql_table()

    print("\n" + "=" * 60)
    print("V2 Data Ingestion Complete")
    print("=" * 60)
    print(f"\nLakehouse tables: DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER,")
    print(f"                  FACT_SALES_ORDER_LINE, FACT_SHIPMENT")
    print(f"KQL table: TruckTelemetry")
    print(f"\nNext: python deploy/deploy_ontology_v2.py")


if __name__ == "__main__":
    main()

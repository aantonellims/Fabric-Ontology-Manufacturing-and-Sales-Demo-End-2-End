"""Load workorders.csv into DIM_WORKORDER Lakehouse table.

Targeted fix: the DIM_WORKORDER table was missing because workorders.csv
didn't exist when Load-SampleData.ps1 ran. This script loads just that one table.

Usage:
    python deploy/load_workorders.py
"""
import json
import logging
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

from azure.identity import DefaultAzureCredential

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

DATA_DIR = Path("ontologies/SaintGobain/data")
CONFIG_PATH = Path("ontologies/SaintGobain/config.json")
API_BASE = "https://api.fabric.microsoft.com/v1"


def get_token(scope):
    return DefaultAzureCredential().get_token(scope).token


def fabric_request(method, url, token, body=None):
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            if resp.status == 202:
                loc = resp.headers.get("Location", "")
                ra = int(resp.headers.get("Retry-After", "10"))
                if loc:
                    return poll_lro(loc, token, ra)
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        if exc.code == 202:
            loc = exc.headers.get("Location", "")
            ra = int(exc.headers.get("Retry-After", "10"))
            if loc:
                return poll_lro(loc, token, ra)
            return {}
        log.error("HTTP %d: %s", exc.code, err[:500])
        raise


def poll_lro(location, token, delay=10):
    time.sleep(delay)
    for _ in range(30):
        req = urllib.request.Request(location, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            status = result.get("status", "")
            if status == "Succeeded":
                return result
            if status == "Failed":
                log.error("LRO failed: %s", result.get("error"))
                return result
        time.sleep(5)
    return None


def main():
    csv_file = "workorders.csv"
    table_name = "DIM_WORKORDER"
    csv_path = DATA_DIR / csv_file

    if not csv_path.exists():
        log.error("File not found: %s", csv_path)
        sys.exit(1)

    with open(CONFIG_PATH) as f:
        config = json.load(f)

    ws_id = config["workspace"]["id"]
    lh_id = config["lakehouse"]["id"]

    log.info("=== Loading %s → %s ===", csv_file, table_name)
    log.info("  Workspace: %s", ws_id)
    log.info("  Lakehouse: %s", lh_id)

    # Step 1: Upload CSV to OneLake staging
    log.info("\n[1] Uploading %s to OneLake...", csv_file)
    onelake_token = get_token("https://storage.azure.com/.default")
    remote_path = f"https://onelake.dfs.fabric.microsoft.com/{ws_id}/{lh_id}/Files/staging/{csv_file}"

    with open(csv_path, "rb") as f:
        file_data = f.read()

    # Create file
    create_req = urllib.request.Request(
        f"{remote_path}?resource=file",
        headers={"Authorization": f"Bearer {onelake_token}", "Content-Length": "0"},
        method="PUT"
    )
    try:
        urllib.request.urlopen(create_req)
        log.info("  Created file in OneLake")
    except urllib.error.HTTPError as exc:
        if exc.code in (201, 409):
            log.info("  File exists or created (HTTP %d)", exc.code)
        else:
            err = exc.read().decode() if exc.fp else ""
            log.error("  Create failed HTTP %d: %s", exc.code, err[:300])
            raise

    # Append data
    append_req = urllib.request.Request(
        f"{remote_path}?position=0&action=append",
        data=file_data,
        headers={
            "Authorization": f"Bearer {onelake_token}",
            "Content-Type": "text/csv",
            "Content-Length": str(len(file_data))
        },
        method="PATCH"
    )
    try:
        urllib.request.urlopen(append_req)
        log.info("  Appended %d bytes", len(file_data))
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        log.error("  Append failed HTTP %d: %s", exc.code, err[:300])
        raise

    # Flush
    flush_req = urllib.request.Request(
        f"{remote_path}?position={len(file_data)}&action=flush",
        headers={"Authorization": f"Bearer {onelake_token}", "Content-Length": "0"},
        method="PATCH"
    )
    try:
        urllib.request.urlopen(flush_req)
        log.info("  Flushed — file ready in OneLake")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        log.error("  Flush failed HTTP %d: %s", exc.code, err[:300])
        raise

    # Step 2: Load CSV into Delta table
    log.info("\n[2] Loading into Delta table %s...", table_name)
    fabric_token = get_token("https://api.fabric.microsoft.com/.default")
    load_url = f"{API_BASE}/workspaces/{ws_id}/lakehouses/{lh_id}/tables/{table_name}/load"
    load_body = {
        "relativePath": f"Files/staging/{csv_file}",
        "pathType": "File",
        "mode": "Overwrite",
        "recursive": False,
        "formatOptions": {
            "format": "Csv",
            "header": True,
            "delimiter": ","
        }
    }
    result = fabric_request("POST", load_url, fabric_token, load_body)
    log.info("  Load result: %s", result.get("status", "submitted"))

    # Step 3: Verify table exists via Lakehouse Tables API
    log.info("\n[3] Verifying %s table...", table_name)
    time.sleep(5)  # Give table load a moment
    tables_url = f"{API_BASE}/workspaces/{ws_id}/lakehouses/{lh_id}/tables"
    tables_result = fabric_request("GET", tables_url, fabric_token)
    found = False
    for t in tables_result.get("data", []):
        if t.get("name") == table_name:
            found = True
            log.info("  ✓ %s exists — type: %s, format: %s",
                     table_name, t.get("type"), t.get("format"))
            break
    if not found:
        log.warning("  ⚠ %s not found in tables listing (may still be loading)", table_name)

    log.info("\n=== Done ===")
    log.info("DIM_WORKORDER should now be available for ontology bindings.")
    log.info("Run 'python tools/test_gql_v2.py' to verify cross-domain GQL queries.")


if __name__ == "__main__":
    main()

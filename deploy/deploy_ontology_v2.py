"""Deploy V2 ontology definition — copy of V1 + 5 sales/logistics entity types.

Reads all entity types, relationships, bindings, and contextualizations from
ontology-v2/ folder, injects runtime IDs, and deploys as a NEW Fabric ontology
item (SG_ManufacturingOntology_V2). Does NOT modify the existing V1 ontology.

Usage:
    python deploy/deploy_ontology_v2.py
"""
import argparse
import base64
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

CONFIG_PATH = Path("ontologies/SaintGobain/config.json")
ONTOLOGY_V2_PATH = Path("ontologies/SaintGobain/ontology-v2")
API_BASE = "https://api.fabric.microsoft.com/v1"


def get_token(scope="https://api.fabric.microsoft.com/.default"):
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
            loc = resp.headers.get("Location", "")
            ra = int(resp.headers.get("Retry-After", "10"))
            if resp.status == 202 and loc:
                return poll_lro(loc, token, ra)
            if resp.status == 202:
                # 202 without Location — wait and retry
                return {}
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


def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()


def inject_runtime_values(text, config):
    text = text.replace("__WORKSPACE_ID__", config["workspace"]["id"])
    text = text.replace("__LAKEHOUSE_ID__", config["lakehouse"]["id"])
    text = text.replace("__EVENTHOUSE_ID__", config["eventhouse"]["id"])
    text = text.replace("__KQL_QUERY_URI__", config["kqlDatabase"]["queryServiceUri"])
    text = text.replace("__KQL_DB_NAME__", config["kqlDatabase"]["name"])
    return text


def load_json_dir(directory, config):
    results = []
    if not directory.exists():
        return results
    for f in sorted(directory.glob("*.json")):
        raw = inject_runtime_values(f.read_text(encoding="utf-8"), config)
        results.append(json.loads(raw))
    return results


def clean_entity(et):
    """Strip nulls and baseEntityTypeId for API compat. Keep timeseriesProperties intact."""
    import copy
    cleaned = copy.deepcopy(et)
    for prop in cleaned.get("properties", []):
        for key in list(prop.keys()):
            if prop[key] is None:
                del prop[key]
    for prop in cleaned.get("timeseriesProperties", []):
        for key in list(prop.keys()):
            if prop[key] is None:
                del prop[key]
    if cleaned.get("baseEntityTypeId") is None:
        cleaned.pop("baseEntityTypeId", None)
    return cleaned


def build_definition_parts(config):
    parts = []
    ont_name = config["ontologyV2"]["name"]

    # .platform
    platform = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Ontology", "displayName": ont_name},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
    }
    parts.append({"path": ".platform", "payload": b64(platform), "payloadType": "InlineBase64"})
    parts.append({"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"})

    # Entity types + bindings
    entity_types = load_json_dir(ONTOLOGY_V2_PATH / "entity-types", config)
    nts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "nontimeseries", config)
    ts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "timeseries", config)

    all_bindings = {}
    for binding in nts_bindings + ts_bindings:
        et_id = binding.get("entityTypeId", "unknown")
        all_bindings.setdefault(et_id, []).append(binding)

    for et in entity_types:
        et_id = et["id"]
        parts.append({
            "path": f"EntityTypes/{et_id}/definition.json",
            "payload": b64(et),
            "payloadType": "InlineBase64",
        })
        for binding in all_bindings.get(et_id, []):
            binding_id = binding["id"]
            binding_payload = {k: v for k, v in binding.items() if k != "entityTypeId"}
            parts.append({
                "path": f"EntityTypes/{et_id}/DataBindings/{binding_id}.json",
                "payload": b64(binding_payload),
                "payloadType": "InlineBase64",
            })

    # Relationships
    relationships = load_json_dir(ONTOLOGY_V2_PATH / "relationships", config)
    for rel in relationships:
        rel_id = rel["id"]
        parts.append({
            "path": f"RelationshipTypes/{rel_id}/definition.json",
            "payload": b64(rel),
            "payloadType": "InlineBase64",
        })

    # Contextualizations
    contextualizations = load_json_dir(ONTOLOGY_V2_PATH / "contextualizations", config)
    for ctx in contextualizations:
        rel_id = ctx.get("relationshipTypeId", "unknown")
        ctx_id = ctx["id"]
        ctx_payload = {k: v for k, v in ctx.items() if k != "relationshipTypeId"}
        parts.append({
            "path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx_id}.json",
            "payload": b64(ctx_payload),
            "payloadType": "InlineBase64",
        })

    return parts


def find_item(ws_id, item_type, display_name, token):
    url = f"{API_BASE}/workspaces/{ws_id}/items?type={item_type}"
    result = fabric_request("GET", url, token)
    for item in result.get("value", []):
        if item.get("displayName") == display_name:
            return item
    return None


def main():
    with open(CONFIG_PATH) as f:
        config = json.load(f)

    ws_id = config["workspace"]["id"]
    ont_v2_name = config["ontologyV2"]["name"]
    token = get_token()

    # Verify V1 ontology is untouched
    v1_id = config["ontology"]["id"]
    log.info("V1 ontology ID: %s (will NOT be modified)", v1_id)

    # Build V2 definition
    parts = build_definition_parts(config)
    et_count = sum(1 for p in parts if p["path"].startswith("EntityTypes/") and p["path"].endswith("/definition.json"))
    rel_count = sum(1 for p in parts if p["path"].startswith("RelationshipTypes/") and p["path"].endswith("/definition.json"))
    log.info("V2 definition: %d entity types, %d relationships, %d total parts", et_count, rel_count, len(parts))

    # Find or create V2 ontology
    existing = find_item(ws_id, "Ontology", ont_v2_name, token)
    if existing:
        ont_v2_id = existing["id"]
        log.info("Found existing V2 ontology: %s", ont_v2_id)
    else:
        log.info("Creating new V2 ontology: %s", ont_v2_name)
        body = {
            "type": "Ontology",
            "displayName": ont_v2_name,
            "description": "V2 Manufacturing + Sales/Logistics Ontology"
        }
        result = fabric_request("POST", f"{API_BASE}/workspaces/{ws_id}/items", token, body)
        # LRO may not return id directly — look it up after creation
        ont_v2_id = result.get("id")
        if not ont_v2_id:
            existing = find_item(ws_id, "Ontology", ont_v2_name, token)
            if existing:
                ont_v2_id = existing["id"]
        if not ont_v2_id:
            log.error("Failed to create V2 ontology: %s", result)
            sys.exit(1)
        log.info("Created V2 ontology: %s", ont_v2_id)

    # Push definition
    log.info("Pushing V2 ontology definition (%d parts)...", len(parts))
    payload = {"definition": {"parts": parts}}
    result = fabric_request("POST",
        f"{API_BASE}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition",
        token, payload)
    status = result.get("status", "unknown") if result else "unknown"
    error = result.get("error") if result else None
    log.info("Push result: %s", status)
    if error:
        log.error("Error details: %s", json.dumps(error, indent=2) if isinstance(error, dict) else error)
    if status == "Failed":
        log.error("Definition push failed. Check entity type IDs and binding references.")
        sys.exit(1)

    # Save to config
    config["ontologyV2"]["id"] = ont_v2_id
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)
    log.info("Saved ontologyV2.id = %s to config.json", ont_v2_id)

    # Summary
    log.info("\n=== V2 Ontology Deployed ===")
    log.info("Entity types: %d (6 manufacturing + 5 sales/logistics)", et_count)
    log.info("Relationships: %d (5 manufacturing + 6 sales/logistics)", rel_count)
    log.info("V1 ontology: %s (UNTOUCHED)", v1_id)
    log.info("V2 ontology: %s", ont_v2_id)


if __name__ == "__main__":
    main()

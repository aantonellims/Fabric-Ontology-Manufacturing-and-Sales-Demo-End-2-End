"""Debug: dump V2 ontology parts to compare with V1."""
import json, base64
from pathlib import Path

CONFIG_PATH = Path("ontologies/SaintGobain/config.json")
ONTOLOGY_V2_PATH = Path("ontologies/SaintGobain/ontology-v2")

with open(CONFIG_PATH) as f:
    config = json.load(f)


def inject(text):
    text = text.replace("__WORKSPACE_ID__", config["workspace"]["id"])
    text = text.replace("__LAKEHOUSE_ID__", config["lakehouse"]["id"])
    text = text.replace("__EVENTHOUSE_ID__", config["eventhouse"]["id"])
    text = text.replace("__KQL_QUERY_URI__", config["kqlDatabase"]["queryServiceUri"])
    text = text.replace("__KQL_DB_NAME__", config["kqlDatabase"]["name"])
    return text


def load_json_dir(directory):
    results = []
    if not directory.exists():
        return results
    for f in sorted(directory.glob("*.json")):
        results.append(json.loads(inject(f.read_text(encoding="utf-8"))))
    return results


# Load all parts
entity_types = load_json_dir(ONTOLOGY_V2_PATH / "entity-types")
nts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "nontimeseries")
ts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "timeseries")
relationships = load_json_dir(ONTOLOGY_V2_PATH / "relationships")
contextualizations = load_json_dir(ONTOLOGY_V2_PATH / "contextualizations")

print(f"Entity types: {len(entity_types)}")
for et in entity_types:
    ts_props = et.get("timeseriesProperties", [])
    print(f"  {et['name']} (id={et['id']}) - {len(et['properties'])} props, {len(ts_props)} ts_props")

print(f"\nNTS bindings: {len(nts_bindings)}")
for b in nts_bindings:
    et_id = b.get("entityTypeId")
    print(f"  {b['id']} -> entity {et_id}, table={b['dataBindingConfiguration']['sourceTableProperties']['sourceTableName']}")

print(f"\nTS bindings: {len(ts_bindings)}")
for b in ts_bindings:
    et_id = b.get("entityTypeId")
    print(f"  {b['id']} -> entity {et_id}, table={b['dataBindingConfiguration']['sourceTableProperties']['sourceTableName']}")
    for pb in b["dataBindingConfiguration"]["propertyBindings"]:
        print(f"    {pb['sourceColumnName']} -> {pb['targetPropertyId']}")

print(f"\nRelationships: {len(relationships)}")
for r in relationships:
    print(f"  {r['name']} (id={r['id']}) src={r['source']['entityTypeId']} -> tgt={r['target']['entityTypeId']}")

print(f"\nContextualizations: {len(contextualizations)}")
for c in contextualizations:
    print(f"  {c['id']} -> rel {c.get('relationshipTypeId')}")

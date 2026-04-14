"""Map Aachen plant sensor hierarchy."""
import csv

equip = list(csv.DictReader(open("ontologies/SaintGobain/data/equipment.csv")))
sensors = list(csv.DictReader(open("ontologies/SaintGobain/data/sensors.csv")))
lines = list(csv.DictReader(open("ontologies/SaintGobain/data/lines.csv")))

aachen_lines = [l for l in lines if l["PlantId"] == "SG-PLT-001"]
aachen_line_ids = {l["LineId"] for l in aachen_lines}
print("Aachen lines:")
for l in aachen_lines:
    print(f"  {l['LineId']} - {l['Name']}")

aachen_equip = [e for e in equip if e["LineId"] in aachen_line_ids]
aachen_equip_ids = {e["EquipmentId"] for e in aachen_equip}
print("\nAachen equipment:")
for e in aachen_equip:
    print(f"  {e['EquipmentId']} - {e['Name']} (Line: {e['LineId']})")

aachen_sensors = [s for s in sensors if s["EquipmentId"] in aachen_equip_ids]
print("\nAachen sensors:")
for s in aachen_sensors:
    print(f"  {s['SensorId']} - {s['Name']} ({s['SensorType']}, {s['Unit']}) on {s['EquipmentId']}")

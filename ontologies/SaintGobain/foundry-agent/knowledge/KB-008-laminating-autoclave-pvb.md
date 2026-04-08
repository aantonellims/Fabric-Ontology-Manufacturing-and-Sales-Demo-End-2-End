# KB-008: Laminating Line — Autoclave and PVB Anomalies

**Applies to**: SG-EQ-008 (Autoclave Unit), SG-EQ-009 (PVB Applicator)  
**Sensors**: SG-SN-014 (Autoclave Pressure, normal: 8–14 Bar), SG-SN-015 (Autoclave Temperature, normal: 120–145°C)  
**Plant**: SG-PLT-001 (Aachen Flat Glass)  
**Line**: SG-LN-004 (Laminating Line)

## Symptom

Laminated safety glass production requires precise autoclave conditions. The PVB (polyvinyl butyral) interlayer must be fully bonded between glass sheets. Pressure and temperature deviations cause delamination, bubbles, or optical defects.

## Autoclave Pressure Anomalies (SG-SN-014)

| Pressure (Bar) | Status | Effect |
|-----------------|--------|--------|
| 8–14 | **Normal** | Full PVB bonding |
| <8 | **Critical** | Incomplete bonding — delamination risk, bubbles trapped in interlayer |
| >14 | **Warning** | Excessive compression — glass breakage risk, PVB squeeze-out at edges |
| <5 | **Emergency** | Autoclave seal failure — pressure loss, entire batch compromised |

### Low Pressure Procedure

1. **Check autoclave door seals** — most common cause of slow pressure loss. Visual inspection for seal damage or debris.
2. **Check compressed air supply** — autoclave requires sustained high-pressure air. If shared with other equipment, demand may exceed supply.
3. **Check safety valve** — if the pressure relief valve is leaking, autoclave cannot reach set pressure.
4. **If pressure <5 Bar during cycle**: ABORT cycle — the batch is compromised. PVB bonding at low pressure creates weak spots that will delaminate under thermal cycling.
5. **Quarantine all glass from the low-pressure cycle** — destructive testing required (peel test per ISO 12543-4).

### High Pressure Procedure

1. **Check pressure regulator/controller** — stuck valve can over-pressurize.
2. **Verify cycle recipe** — different glass thicknesses require different pressure profiles. Thin glass (<4mm) should use lower pressure (8–10 Bar).
3. **If glass breakage occurs in autoclave**: Record batch, stop autoclave, inspect for glass fragments in the PVB and on the autoclave bladder. Clean thoroughly before next cycle.

## Autoclave Temperature Anomalies (SG-SN-015)

| Temperature (°C) | Status | Effect |
|-------------------|--------|--------|
| 120–145 | **Normal** | PVB softens and bonds |
| >145 | **Warning** | PVB may yellow, reduced optical clarity |
| >160 | **Critical** | PVB degradation — bubbles, discoloration, structural weakness |
| <120 | **Warning** | Incomplete PVB flow — edge delamination likely |
| <100 | **Critical** | No bonding — glass sheets are not laminated |

### Over-Temperature

1. **Check heating elements** — thermocouple failure can cause overshoot.
2. **Ensure cooling system active** — the autoclave uses a water jacket for temperature control. Check cooling water flow.
3. **If >160°C**: ABORT cycle. PVB is chemically degraded and cannot be reworked. Scrap the batch.

### Under-Temperature

1. **Check heating elements** — partial element failure causes slow heating.
2. **Check insulation** — damaged autoclave insulation causes heat loss.
3. **Extend cycle time** — if temperature is marginally low (115–120°C), extending the hold time by 30% may compensate.

## PVB Applicator Issues (SG-EQ-009)

| Issue | Detection | Action |
|-------|-----------|--------|
| PVB alignment offset | Visual defect at autoclave exit | Realign PVB roll in applicator, check edge guides |
| PVB wrinkles | Quality check — bubbles after autoclave | Check PVB roll tension, ensure glass surface is clean |
| PVB moisture | Bubbles that appear after 48 hours | Store PVB rolls in climate-controlled room (20°C, 25% RH) |
| PVB wrong thickness | Peel test fails | Verify PVB roll specification matches recipe (0.38mm or 0.76mm) |

## PVB → Autoclave Interaction

- **If PVB applicator has issues**: Do NOT send defective assemblies to the autoclave — the autoclave cycle (2 hours) is wasted, and defective glass must be scrapped post-autoclave.
- **Quality gate**: Visual inspection between PVB application and autoclave loading is mandatory.
- **If autoclave is down**: PVB-applied assemblies have a maximum hold time of 4 hours before the PVB absorbs moisture. Prioritize autoclave repair or use backup.

## Safety Standards

- **ISO 12543**: Glass in building — Laminated glass and laminated safety glass
- **ECE R43**: Safety glazing for automotive (if the glass is for automotive aftermarket)
- **EN 356**: Glass in building — Security glazing (for impact resistance ratings)
- **Saint-Gobain internal**: Min. peel adhesion 15 N/25mm at 23°C

## Historical Incidents at Aachen Laminating

- **2024-06-12**: Autoclave door seal failed mid-cycle — pressure dropped from 12 to 3 Bar in 5 minutes. Entire batch (48 pieces) scrapped. Resolution: seal replaced, door mechanism inspected, seal life now tracked by cycle count.
- **2025-01-08**: PVB moisture contamination — 200 laminated units showed bubbles after 2 days in storage. Resolution: PVB storage room humidity control upgraded, incoming PVB moisture tested at delivery.
- **2025-05-30**: Autoclave temperature controller failed — overheated to 165°C. PVB yellowed on 36 units (architectural glass, color-critical). Resolution: controller replaced, high-temp alarm added at 150°C.

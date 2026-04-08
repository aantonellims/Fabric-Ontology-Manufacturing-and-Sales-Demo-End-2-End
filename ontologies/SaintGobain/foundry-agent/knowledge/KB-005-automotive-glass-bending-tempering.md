# KB-005: Automotive Glass — Bending and Tempering Anomalies

**Applies to**: SG-EQ-017 (Glass Bending Furnace), SG-EQ-018 (Tempering Furnace)  
**Sensors**: SG-SN-019 (Bending Furnace Temp, normal: 580–680°C), SG-SN-020 (Tempering Quench Pressure, normal: 2–8 Bar)  
**Plant**: SG-PLT-005 (Sekurit Herzogenrath Automotive)  
**Lines**: SG-LN-011 (Windshield Forming), SG-LN-012 (Tempering Line)

## Symptom

Automotive glass production requires precise temperature and pressure control. Bending furnace temperature deviations cause shape defects in windshields. Tempering quench pressure anomalies cause residual stress problems (under-tempered glass shatters unsafely, over-tempered glass has excessive surface compression causing spontaneous breakage).

## Bending Furnace Anomalies (SG-EQ-017)

| Temperature Range | Status | Effect on Glass |
|-------------------|--------|-----------------|
| 580–680°C | **Normal** | Correct softening for gravity/press bending |
| >680°C | **Warning** | Glass over-softens — sag marks, optical distortion |
| >720°C | **Critical** | Glass deforms uncontrollably — scrap entire batch |
| <580°C | **Warning** | Insufficient softening — glass cracks during bending |
| <550°C | **Critical** | Glass will fracture — stop bending immediately |

### Over-Temperature Procedure

1. **Reduce zone heater power** — bending furnaces have multiple zones (top/bottom, entry/mid/exit). Check which zone is over-temperature.
2. **Check glass travel speed** (conveyor speed) — if slower than normal, glass absorbs too much heat. Increase speed by 5–10%.
3. **Inspect IR pyrometer calibration** — SG-SN-019 may be reading low, causing over-compensation by the heater.
4. **If >720°C**: Stop loading new glass sheets. Allow current batch to exit. Cool furnace before resuming.

### Under-Temperature Procedure

1. **Check heater elements** — element failure causes cold zones. Bending furnaces have 20–40 elements; even 2–3 failed elements create cold spots.
2. **Verify gas supply** (if gas-fired) or electrical supply (if electric).
3. **Check incoming glass temperature** — if glass is cold from storage, pre-heating may be needed.
4. **Do NOT attempt to bend cold glass** — thermal shock causes fractures that can injure operators.

## Tempering Quench Anomalies (SG-EQ-018)

| Pressure Range | Status | Effect |
|----------------|--------|--------|
| 2–8 Bar | **Normal** | Correct surface compression for safety glass |
| <2 Bar | **Critical** | **SAFETY ISSUE** — under-tempered glass won't break safely. Stop production and quarantine output. |
| >8 Bar | **Warning** | Over-tempered — excessive surface stress may cause spontaneous breakage (NiS inclusion risk) |
| 0 Bar | **Emergency** | Quench system failure — glass exits furnace annealed, not tempered. HOLD all output! |

### Under-Pressure Procedure (Critical Safety Issue)

1. **IMMEDIATELY stop loading glass** into the tempering furnace.
2. **Quarantine ALL glass produced** since the last known good pressure reading — this glass may NOT meet automotive safety standards (ECE R43, ANSI Z26.1).
3. **Check air compressor** — common cause is compressor trip or air dryer failure.
4. **Check nozzle condition** — clogged nozzles reduce effective pressure. Inspect and clean.
5. **Notify quality manager** — under-tempered automotive glass is a **product safety recall risk**.
6. **Do not release quarantined glass** until destructive testing confirms safety properties (fragmentation test per ECE R43).

### Over-Pressure Procedure

1. **Reduce compressor output** or open bleed valve.
2. **Check pressure regulator** — may be stuck/failed.
3. **If glass shows spontaneous breakage post-tempering**: Check for nickel sulfide (NiS) inclusions — over-tempered glass amplifies NiS breakage risk. Consider heat soak testing.

## Automotive Quality Standards Reference

- **ECE R43** (European): Windshield safety glass regulations — fragmentation, light transmittance, optical distortion
- **ANSI Z26.1** (US): Safety glazing materials for motor vehicles
- **SAE J673**: Automotive safety glass — test procedures
- **Sekurit internal standard**: Min. surface compression 90 MPa, max. edge stress 50 MPa

## Combined Failure: Bending Under-Temp + Quench Under-Pressure

This is the worst case — glass is insufficiently softened AND insufficiently tempered:
1. Glass has residual shaping stress (from cold bending) AND low surface compression
2. **100% scrap rate** — do not ship under any circumstances
3. Resolution: fix both systems independently, run qualification trial (10 pieces), destructive test before resuming production

## Historical Incidents at Herzogenrath

- **2024-07-03**: Quench pressure dropped to 1.5 Bar due to compressed air leak in the main manifold. 200 windshields quarantined, 140 failed fragmentation test. Total loss: €85,000.
- **2025-02-14**: Bending furnace zone 3 over-temperature (695°C) due to failed thermocouple. 50 windshields with optical distortion. Resolution: thermocouple replaced, oven re-profiled.
- **2025-11-20**: Air compressor tripped during peak demand (both tempering and plant HVAC). Resolution: dedicated compressor installed for tempering line, separate from plant utilities.

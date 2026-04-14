# KB-006: Coating Process Anomalies — Sputter and CVD

**Applies to**: SG-EQ-004 (Magnetron Sputter), SG-EQ-005 (CVD Reactor)  
**Sensors**: SG-SN-009 (Sputter Pressure, normal: 0.001–0.01 mbar), SG-SN-010 (Coating Thickness, normal: 10–200 nm), SG-SN-011 (CVD Chamber Temp, normal: 400–650°C)  
**Plant**: SG-PLT-001 (Aachen Flat Glass)  
**Line**: SG-LN-002 (Coating Line A)

## Symptom

The coating line at Aachen applies functional coatings (low-emissivity, solar control) to flat glass using two processes in series: magnetron sputtering for metallic layers, then CVD for oxide/nitride layers. Anomalies in vacuum pressure, coating thickness, or CVD temperature result in coatings that don't meet optical or thermal performance specifications.

## Sputter Pressure Anomalies (SG-EQ-004)

Magnetron sputtering requires ultra-high vacuum for consistent metal deposition.

| Pressure (mbar) | Status | Effect |
|-----------------|--------|--------|
| 0.001–0.01 | **Normal** | Correct mean free path for sputter deposition |
| 0.01–0.05 | **Warning** | Reduced coating density, haze visible |
| >0.05 | **Critical** | Arcing risk, non-uniform coating, scrap glass |
| <0.001 | **Warning** | Over-pumped — gas flow too low, slow deposition rate |

### High Pressure Procedure

1. **Check vacuum pumps**: Turbo-molecular pump speed (should be >90% rated RPM). Backing pump oil level.
2. **Leak check**: Use helium leak detector on chamber seals, feedthroughs, and substrate entry/exit ports.
3. **Check process gas flow**: Argon gas flow controller may be stuck open. Normal: 20–50 sccm depending on target.
4. **Verify substrate cleanliness**: Outgassing from contaminated glass raises chamber pressure.
5. **If pressure >0.05 mbar**: Stop coating, vent chamber, inspect and clean. Do NOT continue — arcing damages the target and produces particulate contamination.

### Coating Thickness Anomalies (SG-SN-010)

| Thickness (nm) | Status | Cause |
|----------------|--------|-------|
| <10 nm (below spec) | **Critical** | Coating too thin — target depleted, power too low, or glass speed too fast |
| 10–200 nm | **Normal** | Within specification range |
| >200 nm (above spec) | **Warning** | Over-coating — glass speed too slow, power too high |

1. **Check target condition**: Sputtering targets have a finite life. If erosion groove exceeds 70% of target thickness, replace immediately.
2. **Verify power supply**: If power to the magnetron drops, deposition rate drops proportionally.
3. **Check glass line speed**: Coating thickness ∝ 1/speed. If the upstream float line (SG-EQ-001) has slowed, glass moves slower through the coater.

## CVD Reactor Anomalies (SG-EQ-005)

Chemical Vapor Deposition applies oxide/nitride layers after sputtering.

| Temperature (°C) | Status | Effect |
|-------------------|--------|--------|
| 400–650 | **Normal** | Correct decomposition rate |
| >650 | **Warning** | Premature decomposition — powder instead of film, particulate defects |
| >700 | **Critical** | Gas-phase nucleation — heavy powder contamination, scrap glass |
| <400 | **Warning** | Incomplete decomposition — porous coating, poor adhesion |
| <350 | **Critical** | No reaction — glass passes through uncoated |

### Over-Temperature Procedure

1. **Reduce precursor gas flow** — excess precursor at high temp accelerates powder formation.
2. **Check heater zone controllers** — failed thermocouple or stuck relay causes zones to overshoot.
3. **Verify exhaust system** — if exhaust is blocked, hot gases recirculate and raise chamber temperature.
4. **If heavy powder observed**: Stop production, clean chamber and exhaust system. Powder is a fire hazard in contact with unreacted precursors.

### Under-Temperature Procedure

1. **Check heater elements** — multiple heating circuits; partial failure creates cold spots.
2. **Verify gas supply pressure** — precursor delivery may be impaired if carrier gas (nitrogen) pressure is low.
3. **Check glass temperature entering CVD** — if the gap between sputtering and CVD is too long, glass cools below optimal temperature.

## Sputter → CVD Interaction

The two processes are in series. Problems cascade:
- **If sputter is down**: Un-coated glass enters CVD. CVD layer won't adhere to bare glass → scrap.
- **If CVD is down**: Sputtered glass exits without protective oxide layer. Metal coating oxidizes in air within hours → must be re-processed or scrapped.
- **If both down simultaneously**: Better scenario (uncoated glass can be recycled), but line OEE drops to zero.

## Quality Testing Reference

- **Spectrophotometry**: Measure light transmittance and reflectance at each layer
- **Emissivity measurement**: Low-e coatings must have emissivity <0.1
- **Adhesion test**: Tape pull test per ISO 9211-4
- **Saint-Gobain SGG PLANITHERM specification**: Visible light transmittance 71%, solar factor 42%

## Historical Incidents at Aachen Coating Line

- **2024-05-18**: Sputter target SN2 (silver) depleted mid-run. 120 m² of under-coated glass produced before detection. Resolution: target life counter added to monitoring system.
- **2025-04-07**: CVD chamber temp reached 710°C due to exhaust fan failure. Heavy powder contamination, 6-hour cleanup. Resolution: exhaust fan redundancy added, temperature interlock installed.
- **2025-08-15**: Vacuum leak at substrate entry port (seal degradation). Sputter pressure rose to 0.08 mbar. Arcing damaged the titanium target — €12,000 replacement plus 12-hour downtime.

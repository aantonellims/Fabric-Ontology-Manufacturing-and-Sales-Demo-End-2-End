# KB-002: Equipment Status Fault — Maintenance Mode Cascade

**Applies to**: All equipment (SG-EQ-001 through SG-EQ-018)  
**KQL Table**: EquipmentStatus (Status field: "Operating", "Idle", "Maintenance", "Fault")  
**Severity**: Critical if "Fault", High if "Maintenance" on critical-path equipment  
**All Plants**

## Symptom

An equipment unit reports Status = "Fault" or unexpectedly transitions to "Maintenance". The Operations Agent detects this via the EquipmentStatus KQL table. Key concern: on serial production lines, a single equipment fault can cascade to upstream/downstream equipment within minutes.

## Cascade Risk Matrix

| Equipment | Line | Risk if Faulted | Cascade To |
|-----------|------|-----------------|------------|
| SG-EQ-001 (Float Bath) | SG-LN-001 (Float Line 1) | **Critical** — stops all downstream | SG-EQ-002 (Lehr), SG-EQ-003 (Heater) |
| SG-EQ-002 (Annealing Lehr) | SG-LN-001 | **Critical** — glass ribbon cools uncontrolled | SG-EQ-006 (Cutter), SG-EQ-007 (Sorter) |
| SG-EQ-004 (Magnetron Sputter) | SG-LN-002 (Coating Line A) | **High** — uncoated glass accumulates | SG-EQ-005 (CVD Reactor) |
| SG-EQ-008 (Autoclave) | SG-LN-004 (Laminating) | **High** — PVB-applied glass cannot be cured | SG-EQ-009 (PVB Applicator) — must stop feeding |
| SG-EQ-011 (Mirror Coating) | SG-LN-006 (Mirror Coating) | **Medium** — SG-EQ-011 already has Status "Maintenance" in base data | N/A (standalone) |
| SG-EQ-012 (Cupola Furnace) | SG-LN-007 (Wool Fiberizing) | **Critical** — molten glass cannot be held indefinitely | SG-EQ-013 (Spinner) |
| SG-EQ-017 (Bending Furnace) | SG-LN-011 (Windshield Forming) | **Critical** — glass in furnace will over-bend if held too long | Must evacuate or accelerate cycle |
| SG-EQ-018 (Tempering Furnace) | SG-LN-012 (Tempering) | **High** — interrupted quench causes stress fractures | Scrap entire batch in furnace |

## Immediate Actions (within 5 minutes)

1. **Check upstream and downstream equipment** on the same line — query ontology: `Equipment → belongsTo → ProductionLine → containsEquipment` — and verify sibling equipment statuses.
2. **For serial lines (Float, Laminating, Windshield)**: If any equipment goes to "Fault", IMMEDIATELY set upstream feeding equipment to "Idle" to prevent material accumulation.
3. **For furnace equipment (SG-EQ-001, SG-EQ-010, SG-EQ-012, SG-EQ-017, SG-EQ-018)**: Do NOT shut down furnaces — maintain minimum temperature to prevent glass solidification. Switch to "hold" mode.
4. **Alert the line supervisor** with equipment ID, line, plant, and current RunHours (from EquipmentStatus).

## Short-Term Actions (within 2 hours)

1. **Dispatch maintenance team** with the equipment manufacturer's fault code reference:
   - Pilkington FB-series: Fault codes in manual section 7.3
   - Grenzebach ALS-series: Diagnostic via built-in HMI panel
   - VonArdenne GLAD-series: Vacuum system diagnostic required
   - FANUC M-20iA: Robot controller error log (via teach pendant)
   - Scholz AU-3000: Pressure relief valve check if autoclave fault
2. **Check RunHours against maintenance schedule**:
   - If RunHours > 15,000 and no recent service → likely overdue maintenance
   - If RunHours < 1,000 since last service → likely acute failure
3. **Review recent telemetry trending** — query KQL for the past 6 hours of sensor data on the faulted equipment to identify pre-fault anomalies.

## Long-Term Actions (within 1 week)

1. **Root cause analysis**: Correlate the fault with recent sensor trends, production volumes, and maintenance history.
2. **Update predictive maintenance model**: If the fault was predictable from telemetry trends, add the pattern to the predictive maintenance rules.
3. **Review spare parts inventory** for the affected equipment type.
4. **Post-incident review** with maintenance and production teams.

## Special Note: SG-EQ-011 (Mirror Coating)

SG-EQ-011 is already in "Maintenance" status in the base data. This is a KNOWN condition — the Bühler LEYBOLD-LAB coating unit is undergoing scheduled target replacement. Expected return to "Operating" after target installation and vacuum chamber bake-out (~48 hours). **Do not raise a new incident for SG-EQ-011 Maintenance status unless it transitions to "Fault".**

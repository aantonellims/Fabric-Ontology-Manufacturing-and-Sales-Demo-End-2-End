# KB-003: OEE Below Target — Production Line Efficiency Degradation

**Applies to**: All production lines (SG-LN-001 through SG-LN-012)  
**KQL Table**: ProductionMetrics (OEE field, normal range: 0.70–0.95)  
**Severity**: Critical if OEE <0.60, High if <0.75, Medium if <0.80  
**All Plants**

## Symptom

Overall Equipment Effectiveness (OEE) drops below the target threshold. OEE = Availability × Performance × Quality. A drop indicates problems in one or more of these three pillars.

## OEE Breakdown by Line Type

| Line Type | Lines | Typical OEE | Critical Threshold | Primary Loss Driver |
|-----------|-------|-------------|-------------------|---------------------|
| Float | SG-LN-001, SG-LN-005 | 85–92% | <75% | Availability (furnace stops) |
| Coating | SG-LN-002, SG-LN-006 | 80–88% | <70% | Quality (coating defects) |
| Cutting | SG-LN-003 | 88–95% | <80% | Performance (sorting speed) |
| Laminating | SG-LN-004 | 82–90% | <75% | Availability (autoclave cycle time) |
| Fiberizing | SG-LN-007 | 78–88% | <70% | Performance (spinner throughput) |
| Packaging | SG-LN-008 | 85–93% | <80% | Performance (robot cycle time) |
| Mixing | SG-LN-009 | 80–88% | <70% | Quality (mixing consistency) |
| Bagging | SG-LN-010 | 85–92% | <75% | Availability (bag jams) |
| Forming | SG-LN-011 | 75–85% | <65% | Quality (bending accuracy) |
| Tempering | SG-LN-012 | 80–90% | <72% | Quality (quench uniformity) |

## Root Cause Decision Tree

```
OEE DROP DETECTED
├── Check DefectRate (from ProductionMetrics)
│   ├── DefectRate > 5% → QUALITY ISSUE
│   │   ├── Float/Coating lines → Check sensor readings (temperature, pressure)
│   │   ├── Cutting line → Check cutting head calibration (SG-SN-012, SG-SN-013)
│   │   └── Tempering → Check quench pressure (SG-SN-020)
│   └── DefectRate normal → Not a quality issue
├── Check Equipment Status for line equipment
│   ├── Any equipment in "Maintenance" or "Fault" → AVAILABILITY ISSUE
│   │   └── See KB-002 for fault cascade procedures
│   └── All equipment "Operating" → Not an availability issue
└── Check OutputUnits vs capacity
    ├── OutputUnits < 50% of capacity → PERFORMANCE ISSUE
    │   ├── Check equipment RunHours (high = slow due to wear)
    │   ├── Check material supply (upstream line OEE)
    │   └── Check speed sensors (SG-SN-004, SG-SN-017)
    └── OutputUnits normal → Investigate combined micro-stops
```

## Immediate Actions

1. **Identify the OEE pillar** causing the drop — query ProductionMetrics for DefectRate alongside OEE to distinguish quality vs. availability vs. performance.
2. **Query sibling lines** at the same plant — if multiple lines drop simultaneously, the issue may be plant-level (power, utilities, raw material).
3. **Check the last 3 hours of telemetry** for all equipment on the affected line to identify the onset of degradation.
4. **If DefectRate >5%**: Initiate quality hold on production from the affected period.

## Short-Term Actions (within 4 hours)

1. **Performance loss**: Check equipment speed settings, clean/replace worn components (e.g., cutting heads, spinner baskets, mixer paddles).
2. **Quality loss**: Verify sensor calibration on the line, check raw material batch, adjust process parameters.
3. **Availability loss**: Address equipment faults per KB-002, check changeover procedures if multiple products run on the line.

## Long-Term Actions

1. **Trend analysis**: Compare OEE over the past 30 days to identify gradual degradation vs. sudden drop.
2. **Six Big Losses analysis**: Categorize OEE loss into equipment failure, setup/adjustments, idling/minor stops, reduced speed, process defects, reduced yield.
3. **Update target OEE** per line type if consistently missing targets (may indicate unrealistic targets or structural capacity issues).

## Cross-Line Correlation

When a line's OEE drops, always check the OEE of related lines at the same plant:

| Plant | Lines | Correlation |
|-------|-------|-------------|
| SG-PLT-001 (Aachen) | LN-001 → LN-002 → LN-003 → LN-004 | Serial: Float → Coat → Cut → Laminate |
| SG-PLT-002 (Aniche) | LN-005 → LN-006 | Semi-serial: Float → Mirror Coat |
| SG-PLT-003 (Chemillé) | LN-007 → LN-008 | Serial: Fiberize → Package |
| SG-PLT-004 (Serémange) | LN-009 → LN-010 | Serial: Mix → Bag |
| SG-PLT-005 (Herzogenrath) | LN-011 → LN-012 | Parallel: Form + Temper |

# KB-004: Cupola Furnace and Fiberizing Line Anomalies

**Applies to**: SG-EQ-012 (Cupola Furnace), SG-EQ-013 (Fiberizing Spinner)  
**Sensors**: SG-SN-016 (Cupola Temp, normal: 1300–1500°C), SG-SN-017 (Spinner RPM, normal: 2000–4000)  
**Plant**: SG-PLT-003 (Isover Chemillé Insulation)  
**Line**: SG-LN-007 (Wool Fiberizing Line)

## Symptom

The insulation wool production at Chemillé uses a cupola furnace to melt glass batch, then a centrifugal spinner to create mineral wool fibers. Anomalies in either component affect the entire insulation production.

## Critical Temperature Thresholds (Cupola Furnace SG-EQ-012)

| Temperature Range | Status | Action |
|-------------------|--------|--------|
| 1300–1500°C | **Normal** | No action |
| 1500–1550°C | **Warning** | Reduce batch feed rate by 10%, increase air flow |
| >1550°C | **Critical** | Emergency: reduce batch feed, open emergency vents, prepare for controlled cooldown |
| <1300°C | **Warning** | Furnace cooling — increase coke ratio, check air blast pressure |
| <1200°C | **Critical** | Furnace solidification risk — emergency re-heating protocol |

### Over-Temperature Procedure

1. **Immediately** reduce raw batch feed rate via the automated batch charger.
2. **Check air blast pressure** — excessive air increases combustion rate. Normal: 120–180 mbar.
3. **Verify coke-to-batch ratio** — if coke ratio is too high (>12%), combustion generates excess heat.
4. **Check SG-EQ-013 (Spinner) status** — if spinner is running slower than normal (SG-SN-017 <2500 RPM), molten glass accumulates and furnace temp rises due to reduced extraction rate.
5. **If temperature exceeds 1550°C**: Initiate controlled cooldown — reduce air blast to 50%, switch to maintenance batch (lower melting point).

### Under-Temperature Procedure

1. **Increase coke ratio** to the batch (target 10–12% of batch weight).
2. **Verify air blast** is operating at rated pressure.
3. **Check raw material moisture** — wet batch absorbs heat. Acceptable moisture: <1%.
4. **If temperature drops below 1200°C**: EMERGENCY — glass is solidifying in the cupola. Begin emergency re-heating with auxiliary gas burners. Notify plant manager IMMEDIATELY.

## Spinner RPM Anomalies (SG-EQ-013)

| RPM Range | Status | Effect |
|-----------|--------|--------|
| 2000–4000 | **Normal** | Fiber diameter: 3–7 μm |
| <2000 | **Critical** | Fibers too thick (>10 μm), poor insulation performance |
| >4000 | **Warning** | Fibers too thin (<2 μm), excessive breakage, dust hazard |
| 0 | **Emergency** | Spinner stopped — molten glass overflow risk! |

### Spinner Slow/Stop Procedure

1. **If RPM = 0**: EMERGENCY — close the cupola tap immediately to stop molten glass flow. Alert operator.
2. **If RPM < 2000**: Check spinner motor drive. Common causes: bearing wear (check vibration), belt slippage, VFD fault.
3. **Check molten glass viscosity** — if cupola is over-temperature, glass is too fluid and spinner cannot form fibers properly (adjust cupola temperature first).
4. **Inspect spinner basket** — worn baskets with enlarged orifices produce thick fibers at normal RPM.

## Combined Cupola + Spinner Failure Mode

The most dangerous scenario is a **simultaneous cupola over-temperature and spinner slowdown**:
- Furnace produces too much molten glass AND spinner can't extract it fast enough
- Molten glass accumulates in the spinner well, risking overflow
- **Resolution**: (1) Close the cupola tap, (2) Reduce cupola heat, (3) Fix spinner, (4) Slowly resume production

## Related Equipment

| Equipment | Check | Why |
|-----------|-------|-----|
| SG-EQ-014 (Packaging Robot) | Downstream backup | If fiberizing stops, packaging robot idles — save power |
| SG-LN-008 (Insulation Packaging) | Line OEE | Packaging OEE will drop if fiberizing output drops |

## Historical Incidents at Chemillé

- **2024-08-12**: Cupola reached 1580°C due to incorrect coke ratio after batch recipe change. Resolution: ratio corrected, 4-hour cooldown. Loss: 45 tonnes of production.
- **2025-01-19**: Spinner stopped suddenly (bearing seizure, RunHours=18,200). Resolution: emergency bearing replacement, 8-hour outage. Preventive: replace bearings every 15,000 RunHours.
- **2025-06-30**: Combined event — cupola over-temp (1540°C) + spinner at 1800 RPM. Root cause: moisture in batch (3.2%). Resolution: batch rejected, raw material supplier notified.

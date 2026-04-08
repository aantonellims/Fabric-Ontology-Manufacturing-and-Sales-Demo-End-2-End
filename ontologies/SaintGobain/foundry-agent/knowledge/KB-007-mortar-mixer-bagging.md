# KB-007: Mortar Production Anomalies — Mixer and Bagging

**Applies to**: SG-EQ-015 (Mortar Mixer), SG-EQ-016 (Bagging Machine)  
**Sensors**: SG-SN-018 (Mixer Torque, normal: 500–2000 Nm)  
**Plant**: SG-PLT-004 (Weber Serémange Mortars)  
**Lines**: SG-LN-009 (Mortar Mixing), SG-LN-010 (Mortar Bagging)

## Symptom

Weber mortar production at Serémange involves dry-mix mortar blending in a twin-shaft mixer followed by automated bagging. Mixer torque anomalies indicate mixing problems; bagging issues create output disruption.

## Mixer Torque Anomalies (SG-EQ-015, SG-SN-018)

| Torque (Nm) | Status | Cause |
|-------------|--------|-------|
| 500–2000 | **Normal** | Correct batch viscosity |
| >2000 | **Warning** | Batch too thick — excess aggregate, insufficient water (if wet-mix), or foreign object |
| >2500 | **Critical** | Overload risk — motor thermal protection may trip. Stop mixer before bearing damage. |
| <500 | **Warning** | Batch too thin or mixer running empty — check dosing system |
| <200 | **Critical** | Mixer running empty — dosing/feed system failure |

### High Torque Procedure

1. **Check batch recipe** — incorrect proportioning (too much sand/aggregate vs. binder) increases mix viscosity.
2. **Check feed system** — if one component hopper is empty, the ratio shifts and mix thickens.
3. **Inspect mixer paddles/shafts** — worn paddles reduce mixing efficiency, requiring more energy. Replace if wear >10 mm from nominal.
4. **Check for foreign objects** — bolts, stones, packaging material in the mixer cause torque spikes.
5. **If torque >2500 Nm**: STOP the mixer to prevent motor overload. The BHS-Sonthofen DKX-4.5 motor has thermal protection at 110% rated torque for >30 seconds.

### Low Torque Procedure

1. **Verify all feed hoppers** have material — empty hopper = empty mixer.
2. **Check dosing conveyor/screw** — may be jammed or disconnected.
3. **If mixer is visually empty**: Stop, refill ingredients, restart batch from beginning.

## Bagging Machine Issues (SG-EQ-016)

The HAVER & BOECKER ROTO-PACKER is a rotary bagging machine. Common issues:

| Issue | Detection | Action |
|-------|-----------|--------|
| Bag jam | CycleCount stops incrementing, RunHours continues | Clear jam, check bag magazine alignment |
| Under-fill | Weight check alarm | Calibrate fill valve, check product flow rate |
| Over-fill | Weight check alarm | Reduce fill valve open time, check for stuck valve |
| Bag breakage | High rejection rate | Check bag quality, reduce fill pressure, verify bag type matches product |
| Dust emission | Environmental sensor | Check dust extraction, bag seal integrity |

### Bagging Line Stops

1. **If SG-EQ-016 stops**: SG-EQ-015 (mixer) must also stop within 5 minutes — mixed mortar cannot be left in the mixer as it can set/harden.
2. **Maximum hold time in mixer**: 30 minutes for dry-mix, 10 minutes for wet-mix (with polymer additive).
3. **If mixer already has a batch**: Priority is to clear the mixer — use emergency dump if the bagging machine cannot be restarted quickly.

## Product Quality Reference

Weber mortar products have different mixing requirements:

| Product Type | Mix Time | Torque Range | Critical Tolerance |
|--------------|----------|-------------|-------------------|
| weber.joint flex | 3 min | 800–1200 Nm | ±5% component ratio |
| weber.therm EPS adhesive | 5 min | 1000–1800 Nm | Polymer additive ±2% |
| weber.floor 4150 leveling | 2 min | 600–1000 Nm | Water/powder ratio ±3% |
| weber.rep concrete repair | 4 min | 1200–2000 Nm | Fiber content ±1% |

## Historical Incidents at Serémange

- **2024-10-01**: Mixer torque reached 2700 Nm due to a steel bolt in the aggregate feed. Motor thermal protection tripped. Resolution: 2-hour downtime to clear, magnetic separator added to feed.
- **2025-03-15**: Bagging machine bag magazine misaligned after maintenance. 500 bags filled but not sealed. Resolution: re-alignment, operator training on post-maintenance verification.
- **2025-07-22**: Sand hopper ran empty during night shift — mixer ran empty for 15 minutes before alarm. Resolution: hopper level sensor installed, alarm at 20% capacity.

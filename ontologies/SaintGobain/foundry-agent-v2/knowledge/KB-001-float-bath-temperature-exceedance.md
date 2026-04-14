# KB-001: Float Bath Temperature Exceedance

**Applies to**: SG-EQ-001 (Float Bath), SG-EQ-010 (Float Bath 2)  
**Sensors**: SG-SN-001 (Bath Temperature Top, normal: 1050–1120°C), SG-SN-002 (Bath Temperature Bottom, normal: 1040–1110°C)  
**Severity**: Critical if >1150°C, High if >1120°C  
**Plants**: SG-PLT-001 (Aachen Flat Glass), SG-PLT-002 (Aniche Float)

## Symptom

Float bath temperature sensor(s) report readings above the upper operating limit (1120°C top / 1110°C bottom). Glass viscosity drops below acceptable range, causing ribbon thinning and surface defects.

## Root Cause Analysis Checklist

1. **Heater malfunction** (SG-EQ-003, Tin Bath Heater): Check SG-SN-008 (Heater Power) — if power >450 kW, the heater controller may be stuck in high-output mode.
2. **Tin level drop**: Check SG-SN-003 (Tin Level) — if below 6 mm, reduced thermal mass causes faster temperature rise. Normal: 5–12 mm, critical below 5.5 mm.
3. **Cooling system failure**: Verify cooling water flow rate to the float bath. If the lehr downstream (SG-EQ-002) also shows elevated Zone 1 temps (SG-SN-005 >620°C), the shared cooling circuit may be compromised.
4. **Atmospheric composition**: In float glass production, the nitrogen/hydrogen atmosphere must be maintained. A leak allowing oxygen ingress can cause localized hot spots.
5. **Upstream batch composition**: If raw material composition changed (higher soda content), melting point decreases and bath temperature needs to be reduced.

## Immediate Actions (within 15 minutes)

1. **Reduce heater power** by 15–20% via the control system. Target SG-SN-008 reading of 300–350 kW.
2. **Increase tin bath cooling** — open auxiliary cooling valves by 25%.
3. **Slow ribbon speed**: Reduce SG-SN-004 (Glass Ribbon Speed) by 10% from current value to allow more cooling time.
4. **Alert quality control**: Ribbon produced during exceedance period may have thickness variations (check SG-SN-007, Glass Thickness — acceptable: 2–19 mm).

## Short-Term Actions (within 4 hours)

1. **Inspect heater controller** (SG-EQ-003): Verify PID loop parameters, check for sensor drift on the feedback thermocouple.
2. **Verify tin level** and top up if below 6 mm using the tin ingot feeder.
3. **Check cooling water circuit**: Inspect pump, filter, and heat exchanger. If shared with Annealing Lehr (SG-EQ-002), verify lehr temperatures are not also elevated.
4. **Sample and test** glass produced during the exceedance for optical distortion and thickness uniformity.

## Long-Term Actions (within 1 week)

1. **Calibrate** all float bath temperature sensors (SG-SN-001, SG-SN-002) — recommended every 90 days.
2. **Service the heater** (SG-EQ-003): Replace heating elements if run hours >15,000. Check SG-EQ-003 EquipmentStatus.RunHours.
3. **Review cooling system capacity**: If exceedances are recurring, the cooling system may need capacity upgrade for current production volumes.
4. **Update predictive maintenance schedule** to include float bath temperature trend monitoring.

## Related Equipment to Inspect

| Equipment | Check | Why |
|-----------|-------|-----|
| SG-EQ-002 (Annealing Lehr) | SG-SN-005 Zone 1 Temp | Shared cooling circuit |
| SG-EQ-003 (Tin Bath Heater) | SG-SN-008 Power | Direct cause |
| SG-EQ-006 (Cutting Table CNC) | Downstream quality | Defective glass may jam cutter |
| SG-EQ-007 (Sorting Robot) | Rejection rate | Expect higher reject rate |

## Historical Incidents

- **2024-11-15**: SG-EQ-001 reached 1165°C due to heater controller firmware bug. Resolution: firmware update v3.2.1, downtime 2 hours.
- **2025-03-22**: SG-EQ-010 reached 1140°C due to tin level drop to 4.8 mm. Resolution: emergency tin top-up, production paused 45 min.
- **2025-09-08**: Both float baths showed elevated temps simultaneously — root cause was shared cooling water pump failure. Resolution: pump replacement, 6-hour outage.

# 2026-04-23 — First real test

Test performed on an installed Fox ESS H3-15.0-Smart with EQ4800-L9 battery
stack, using a Hioki CW121 on the AC output of the inverter. SOC band
100% → 60% for discharge, 60% → 100% for charge (no load on charge phase,
grid rectifier only).

## Headline result

**AC-to-AC round-trip efficiency: 90.4%**

Both independent measurement methods (trapezoidal P integration and CW121
internal Wh integrator) agreed to within 0.12 percentage points. The result
is robust.

Inferred DC-DC battery efficiency (assuming 97.2% Euro efficiency per
inverter pass): **~95.7%**, consistent with the EQ4800 datasheet claim of
≥95% pack round-trip efficiency.

## Files in this folder

- `AWTH000.CSV` — CW121 native export, discharge phase
- `AWTH001.CSV` — CW121 native export, charge phase
- `analysis_output.txt` — full text report from rte_analysis.py
- `power_profiles.png` — P and phase currents for both tests
- `notes.md` — this file

## Key numbers

| | Discharge | Charge |
|---|---|---|
| Duration | 2h 27m | 2h 03m |
| Avg power | 6.66 kW | 9.13 kW |
| Energy (integrated) | 16.18 kWh | 17.90 kWh |
| Energy (CW121 Wh counter) | 16.20 kWh | 17.90 kWh |
| Phase imbalance | 40% (high) | 1.3% (OK) |

## Deviations from the procedure

The test deviated from the written procedure (RTE-TP-001) in several ways.
None invalidate the result but they're worth noting.

**Load was ~6.7 kW, not the planned 2 kW.** The higher power level means
the CW121 was operating at a usable fraction of its 50 A range (around
25%) even without the 10-turn loop coils described in the procedure.
Accuracy was preserved by the higher power, not by the coil multiplier.

**Discharge load was significantly unbalanced.** Phase currents were
8.3 / 11.9 / 8.9 A — phase 2 carried ~40% more current than the others.
This doesn't affect total energy measurement but suggests the load
elements weren't equal. Worth equalising on any repeat test.

**Charge was at high power (~9.1 kW) with no load.** With no load connected,
the inverter charges at a rate limited only by the battery BMS. This ran
into the constant-voltage taper region near 100% SOC — visible in the
power profile as the curve rolls off in the last ~5 minutes. The CV-phase
energy is counted normally and doesn't bias the ratio, but it does mean
the test isn't at a constant power point.

**SOC band was 60%–100%, not the 40%–60% narrow band specified.** Operating
in the upper SOC range exposes the CV taper during charge. A 40%–60% band
would give cleaner constant-power operation in both directions.

## Recommendations for next test

If repeating:

1. Equalise the three-phase load elements. Measure each cold resistance
   and trim if necessary.
2. Use a 40%–60% SOC band to avoid the top-of-charge CV taper.
3. Consider adding DC-side instrumentation (Fluke i410 on battery cable
   + voltage log) to directly measure DC-DC battery efficiency and
   decompose the inverter vs battery contributions without having to
   assume inverter efficiency from the datasheet.

## Reproducing

```bash
python3 ../../scripts/rte_analysis.py AWTH000.CSV AWTH001.CSV
```

Output is captured in `analysis_output.txt`.

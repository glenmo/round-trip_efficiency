# Round-Trip Efficiency Test

A test procedure and data-reduction toolkit for measuring the AC-to-AC
round-trip efficiency of a Fox ESS H3 Smart three-phase hybrid inverter
paired with an EQ4800 high-voltage battery stack.

Developed by [SolarQuip](https://solarquip.com.au) for field commissioning
and performance verification of installed battery energy storage systems.

## Headline result (2026-04-23)

**η_RT (AC-to-AC) = 90.4%** on an H3-15.0-Smart + EQ4800-L9 (41.93 kWh).

Inferred DC-DC battery efficiency: ~95.7%, consistent with the EQ4800
datasheet claim of ≥95% pack round-trip efficiency.

See `results/2026-04-23/` for raw data, analysis output, and notes.

## What's in the repo

```
├── docs/
│   └── RTE_Test_Procedure.docx   Full field procedure, RTE-TP-001
├── scripts/
│   └── rte_analysis.py           Data reduction and reporting script
├── examples/
│   ├── discharge_sample.csv      Synthetic example log (discharge)
│   ├── charge_sample.csv         Synthetic example log (charge)
│   └── README.md
├── results/
│   └── 2026-04-23/               First real test
│       ├── AWTH000.CSV           CW121 discharge log
│       ├── AWTH001.CSV           CW121 charge log
│       ├── analysis_output.txt   Full text report
│       ├── power_profiles.png    Visual summary
│       └── notes.md              Test notes and deviations
├── README.md
├── LICENSE
└── .gitignore
```

### The procedure (`docs/RTE_Test_Procedure.docx`)

An 11-page engineer-facing document covering safety, equipment, physical
setup including the current-loop coil construction, the five-stage test
procedure, data reduction workflow, troubleshooting, and a fillable field
log sheet.

### The analysis script (`scripts/rte_analysis.py`)

Python script that processes native CW121 CSV exports (discharge + charge
phases) and produces:

- AC-to-AC round-trip efficiency via two independent methods
  (trapezoidal P integration, and CW121's internal Wh counter)
- Agreement check between the two methods
- Per-phase voltage, current, PF, and imbalance statistics
- Inferred DC-DC battery efficiency using the H3 Smart datasheet's
  Euro efficiency figure

Depends on `pandas` and `numpy`.

## Usage

```bash
python3 scripts/rte_analysis.py discharge.csv charge.csv
```

The script expects the CW121's native CSV format (three metadata rows
followed by column headers and 1 Hz data samples).

## Expected result

For an H3-15.0-Smart with an EQ4800-L9 stack:

| Range | Interpretation |
|-------|----------------|
| 88 – 91% | Healthy. Expected operating window at moderate load. |
| 86 – 88% | Acceptable but low. Check load point and measurement setup. |
| < 86% | Problem. Either measurement error or system fault. |
| > 93% | Physically implausible. Check for measurement convention errors. |

Efficiency varies with load. Testing below ~15% of inverter rated power
tends to produce lower numbers due to inverter idle losses becoming a
larger fraction of throughput. The 2026-04-23 test ran at ~45% of rated
power on discharge and ~60% on charge, which is in the inverter's sweet
spot. Lower-load tests will likely show 1–3 percentage points lower.

## Licence

MIT. See LICENSE.

## Contributing

Issues and pull requests welcome — particularly from anyone running the
test on other H3 or EQ4800 configurations who can contribute reference
data, or adapting the procedure for other hybrid inverter families.

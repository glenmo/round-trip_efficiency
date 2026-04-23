# Round-Trip Efficiency Test

A test procedure and data-reduction toolkit for measuring the AC-to-AC round-trip
efficiency of a Fox ESS H3 Smart three-phase hybrid inverter paired with an
EQ4800 high-voltage battery stack.

Developed by [SolarQuip](https://solarquip.com.au) for field commissioning
and performance verification of installed battery energy storage systems.

## What this is

The H3 Smart datasheet quotes inverter efficiency figures and the EQ4800
datasheet claims ≥95% battery pack round-trip efficiency, but neither tells
you what you actually get at the AC terminals of an installed system at
typical household loads. This project measures that number.

The test uses a small, carefully chosen instrument set:

- **Hioki CW121** with three 50 A AC current clamps for three-phase energy
  logging in both directions
- **PowerMate 240 V 10 A kWh meter** as an independent single-phase reference
  to validate the CW121
- **Resistive load bank** (~2 kW, balanced across three phases) providing a
  clean, stable load point

The key measurement trick is looping each phase conductor ten times through
its current clamp. This multiplies the effective current from ~3 A (unusable
at the bottom of the 50 A range) to ~30 A (dead-centre of the range), taking
measurement uncertainty from ±5% down to roughly ±1%.

## What's in the repo

```
├── docs/
│   └── RTE_Test_Procedure.docx   Full field procedure, RTE-TP-001
├── scripts/
│   └── rte_analysis.py           Data reduction and reporting script
├── examples/
│   └── README.md                 Placeholder for example CSV logs
├── README.md
├── LICENSE
└── .gitignore
```

### The procedure (`docs/RTE_Test_Procedure.docx`)

An 11-page engineer-facing document covering:

- Purpose, scope, and expected result range
- Safety requirements and pre-test checks
- Equipment list with instrument roles
- Physical setup including the current-loop coil construction
- Five-stage test procedure (conditioning → warm-up → discharge → charge → shutdown)
- Data reduction workflow and validity checks
- Troubleshooting table
- Field log sheet (Appendix A) for hand-recording key readings

Print and take to site. Fill in Appendix A by hand as the test runs.

### The analysis script (`scripts/rte_analysis.py`)

Python script that processes the two CW121 CSV exports (discharge and charge
phases) and produces:

- AC-to-AC round-trip efficiency with uncertainty bounds
- CW121 vs PowerMate phase-A cross-check
- Three-phase balance check

Depends on `pandas` and `numpy`.

## Usage

```bash
python3 scripts/rte_analysis.py discharge.csv charge.csv --turns 10 \
    --powermate-discharge 1.98 --powermate-charge 2.21
```

Before first use, edit the `COLUMN_MAP` dictionary at the top of the script
to match the column headers your CW121 logging software produces. The defaults
assume `Timestamp`, `V1[V]`, `V2[V]`, `V3[V]`, `I1[A]`, `I2[A]`, `I3[A]`, `P[W]`.

## Expected result

For an H3-15.0-Smart with an EQ4800-L9 stack at a 2 kW load:

| Range | Interpretation |
|-------|----------------|
| 88 – 91% | Healthy. Expected operating window. |
| 86 – 88% | Acceptable but low. Re-check at higher load before concluding. |
| < 86% | Problem. Either measurement error or system fault. Do not report. |
| > 93% | Physically implausible. Check for double-correction of turn count. |

The test intentionally runs at ~13% of the inverter's rated power, which is
below its peak-efficiency operating point. Measured RTE at this load is
therefore conservative relative to what the system achieves at higher load.

## Licence

MIT. See LICENSE.

## Contributing

Issues and pull requests welcome — particularly from anyone running the test
on other H3 / EQ4800 configurations who can contribute reference data, or
adapting the procedure for other hybrid inverter families.

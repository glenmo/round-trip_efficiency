#!/usr/bin/env python3
"""
Fox ESS H3 Smart + EQ4800 Round-Trip Efficiency Analysis

Processes CW121 CSV exports (native format) and produces AC-to-AC round-trip
efficiency using two independent methods:

  1. Trapezoidal integration of logged P(t)
  2. Delta of the CW121's built-in Wh(+) / Wh(-) integrators

If both methods agree closely, the result is robust. Significant disagreement
indicates a data issue worth investigating.

Usage:
    python3 rte_analysis.py discharge.csv charge.csv

The CW121 native format has three metadata rows before the header:
    Row 1: "CW12x"
    Row 2: "FileType",0
    Row 3: "MeasureMode",1
    Row 4: column headers (OUTPUT DATE, OUTPUT TIME, V1, V2, V3, I1, I2, I3,
           P, Q, PF, F, Wh(+), Wh(-) and others)
    Row 5+: 1 Hz data samples

Glen Morris, SolarQuip, 2026
"""

import argparse
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# NumPy 2.0 renamed trapz to trapezoid. Support both.
_trapz = getattr(np, 'trapezoid', None) or np.trapz


# ---------- Loading -------------------------------------------------------

def load_cw121(path: Path) -> pd.DataFrame:
    """Load a native CW121 CSV file.

    Returns a DataFrame with added 'ts' (timestamp) column and PF coerced
    to numeric (the CW121 writes "----" when power factor is undefined
    during idle periods).
    """
    df = pd.read_csv(path, skiprows=3)
    df['ts'] = pd.to_datetime(df['OUTPUT DATE'] + ' ' + df['OUTPUT TIME'],
                              format='%Y/%m/%d %H:%M:%S')
    df['PF'] = pd.to_numeric(df['PF'], errors='coerce')
    return df


# ---------- Energy calculation --------------------------------------------

def integrate_power(df: pd.DataFrame) -> float:
    """Trapezoidal integration of P over time. Returns signed energy in kWh."""
    t_sec = (df['ts'] - df['ts'].iloc[0]).dt.total_seconds().values
    return _trapz(df['P'].values, t_sec) / 3.6e6


def wh_delta(df: pd.DataFrame) -> tuple:
    """Return (Wh_plus, Wh_minus) delta in kWh using the CW121's built-in
    integrator. The CW121 maintains a lifetime Wh(+) and Wh(-) counter that
    accumulates regardless of direction — take the delta over the test window.
    """
    wh_plus = (df['Wh(+)'].iloc[-1] - df['Wh(+)'].iloc[0]) / 1000.0
    wh_minus = (df['Wh(-)'].iloc[-1] - df['Wh(-)'].iloc[0]) / 1000.0
    return wh_plus, wh_minus


def dominant_wh(df: pd.DataFrame) -> float:
    """Return whichever of Wh(+) or Wh(-) delta is non-zero, as a magnitude."""
    plus, minus = wh_delta(df)
    return plus if abs(plus) >= abs(minus) else minus


# ---------- Reporting -----------------------------------------------------

def print_phase_summary(df: pd.DataFrame, name: str, filename: str):
    """Print a per-phase (discharge or charge) summary block."""
    print(f"\n--- {name} ({filename}) ---")
    dur_min = (df['ts'].iloc[-1] - df['ts'].iloc[0]).total_seconds() / 60
    print(f"  Samples:        {len(df):,}")
    print(f"  Start:          {df['ts'].iloc[0]}")
    print(f"  End:            {df['ts'].iloc[-1]}")
    print(f"  Duration:       {dur_min:.1f} min ({dur_min/60:.2f} h)")

    # Stats over active samples only (P > 500 W, to skip startup/shutdown)
    active = df[df['P'].abs() > 500]
    if len(active) > 0:
        print(f"  Avg P (active): {active['P'].mean():,.0f} W")
        print(f"  Avg PF:         {active['PF'].mean():.3f}")
        print(f"  V1/V2/V3 avg:   "
              f"{active['V1'].mean():.1f} / "
              f"{active['V2'].mean():.1f} / "
              f"{active['V3'].mean():.1f} V")
        print(f"  I1/I2/I3 avg:   "
              f"{active['I1'].mean():.2f} / "
              f"{active['I2'].mean():.2f} / "
              f"{active['I3'].mean():.2f} A")

        i_max = active[['I1','I2','I3']].max(axis=1).mean()
        i_min = active[['I1','I2','I3']].min(axis=1).mean()
        i_mean = active[['I1','I2','I3']].mean(axis=1).mean()
        imbalance = (i_max - i_min) / i_mean * 100
        status = "OK" if imbalance < 5 else "HIGH — check load balance"
        print(f"  Phase imbal.:   {imbalance:.1f}%  ({status})")

    e_int = integrate_power(df)
    wh_plus, wh_minus = wh_delta(df)
    print(f"\n  Energy by P integration:   {e_int:+.3f} kWh")
    print(f"  Energy by Wh(+) delta:     {wh_plus:+.3f} kWh")
    print(f"  Energy by Wh(-) delta:     {wh_minus:+.3f} kWh")


def main():
    ap = argparse.ArgumentParser(
        description="Round-trip efficiency analysis for Fox ESS H3 + EQ4800")
    ap.add_argument('discharge_csv', type=Path, help='CW121 discharge log')
    ap.add_argument('charge_csv', type=Path, help='CW121 charge log')
    args = ap.parse_args()

    d = load_cw121(args.discharge_csv)
    c = load_cw121(args.charge_csv)

    print("=" * 70)
    print("  Round-Trip Efficiency Report")
    print("  Fox ESS H3 Smart + EQ4800")
    print("=" * 70)

    print_phase_summary(d, 'Discharge', args.discharge_csv.name)
    print_phase_summary(c, 'Charge', args.charge_csv.name)

    # Round-trip calculation
    print("\n" + "=" * 70)
    print("  AC-to-AC Round-Trip Efficiency")
    print("=" * 70)

    e_out_int = abs(integrate_power(d))
    e_in_int = abs(integrate_power(c))
    e_out_wh = abs(dominant_wh(d))
    e_in_wh = abs(dominant_wh(c))

    eta_int = e_out_int / e_in_int
    eta_wh = e_out_wh / e_in_wh

    print(f"\n  Method 1: trapezoidal P integration")
    print(f"    E_out:  {e_out_int:.3f} kWh")
    print(f"    E_in:   {e_in_int:.3f} kWh")
    print(f"    eta_RT: {eta_int*100:.2f} %")

    print(f"\n  Method 2: CW121 internal Wh counter")
    print(f"    E_out:  {e_out_wh:.3f} kWh")
    print(f"    E_in:   {e_in_wh:.3f} kWh")
    print(f"    eta_RT: {eta_wh*100:.2f} %")

    disagreement_pp = abs(eta_int - eta_wh) * 100
    print(f"\n  Method 1 vs 2 disagreement: {disagreement_pp:.2f} percentage points")
    if disagreement_pp > 1:
        print("  WARNING: methods disagree by more than 1 pp — investigate")
    else:
        print("  Both methods agree closely — result is robust")

    # Decomposition using the H3 Smart datasheet max efficiency claim.
    eta_inv = 0.972  # Euro efficiency from H3 Smart datasheet
    eta_battery_inferred = eta_int / (eta_inv * eta_inv)
    print(f"\n  Inferred DC-DC battery efficiency")
    print(f"  (assuming {eta_inv*100:.1f}% per inverter pass):")
    print(f"    eta_battery = {eta_battery_inferred*100:.1f}%")


if __name__ == '__main__':
    sys.exit(main())

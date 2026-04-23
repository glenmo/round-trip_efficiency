#!/usr/bin/env python3
"""
Fox ESS H3 Smart + EQ4800-L9 Round-Trip Efficiency Analysis

Processes CW121 CSV logs from discharge and charge phases, cross-checks
against PowerMate reference, and reports AC-to-AC round-trip efficiency
with uncertainty bounds.

Usage:
    python3 rte_analysis.py discharge.csv charge.csv --turns 10

Assumes CW121 CSV has columns: timestamp, V1, V2, V3, I1, I2, I3, P_total
(adjust COLUMN_MAP below to match your actual export format).

Glen Morris, SolarQuip, 2026
"""

import argparse
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# NumPy 2.0 renamed trapz to trapezoid. Support both.
_trapz = getattr(np, 'trapezoid', None) or np.trapz


# ---------- Configuration ---------------------------------------------------

# Adjust these to match your CW121 CSV export column headers.
COLUMN_MAP = {
    'time':     'Timestamp',
    'v_a':      'V1[V]',
    'v_b':      'V2[V]',
    'v_c':      'V3[V]',
    'i_a':      'I1[A]',
    'i_b':      'I2[A]',
    'i_c':      'I3[A]',
    'p_total':  'P[W]',    # if absent, we compute from V*I
}

# Measurement uncertainty (1-sigma) for the CW121 after loop-multiplier fix.
# Tune this from the Hioki spec sheet for your operating point.
CW121_ACCURACY = 0.01   # ±1% at 60% of range


# ---------- Helpers ---------------------------------------------------------

def load_log(path: Path, turns: int) -> pd.DataFrame:
    """Load a CW121 CSV and divide currents by the turn count."""
    df = pd.read_csv(path)

    # Rename columns per COLUMN_MAP, dropping any missing ones gracefully
    rename = {v: k for k, v in COLUMN_MAP.items() if v in df.columns}
    df = df.rename(columns=rename)

    if 'time' not in df.columns:
        raise ValueError(f"{path}: no timestamp column found")

    df['time'] = pd.to_datetime(df['time'])
    df = df.sort_values('time').reset_index(drop=True)

    # Apply loop-multiplier correction
    for phase in ('i_a', 'i_b', 'i_c'):
        if phase in df.columns:
            df[phase] = df[phase] / turns

    # If total power not logged, compute it (assumes in-phase; fine for
    # resistive load, slightly pessimistic for inductive — use CW121's own
    # P column when available).
    if 'p_total' not in df.columns:
        df['p_total'] = (
            df['v_a'] * df['i_a'] +
            df['v_b'] * df['i_b'] +
            df['v_c'] * df['i_c']
        )
    else:
        # Correct logged power for turn count (power scales linearly with I)
        df['p_total'] = df['p_total'] / turns

    return df


def integrate_energy(df: pd.DataFrame, power_col: str = 'p_total') -> float:
    """Trapezoidal integration of power over time, returning energy in kWh."""
    t_sec = (df['time'] - df['time'].iloc[0]).dt.total_seconds().values
    p_watts = df[power_col].values
    energy_joules = _trapz(p_watts, t_sec)
    return energy_joules / 3.6e6  # J -> kWh


def integrate_phase(df: pd.DataFrame, phase: str) -> float:
    """Energy on a single phase (for PowerMate cross-check)."""
    t_sec = (df['time'] - df['time'].iloc[0]).dt.total_seconds().values
    p = df[f'v_{phase}'].values * df[f'i_{phase}'].values
    return _trapz(p, t_sec) / 3.6e6


# ---------- Main -----------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('discharge_csv', type=Path)
    ap.add_argument('charge_csv', type=Path)
    ap.add_argument('--turns', type=int, default=10,
                    help='Number of conductor turns through each CW121 clamp')
    ap.add_argument('--powermate-discharge', type=float, default=None,
                    help='PowerMate kWh reading for discharge phase A (optional)')
    ap.add_argument('--powermate-charge', type=float, default=None,
                    help='PowerMate kWh reading for charge phase A (optional)')
    args = ap.parse_args()

    print(f"Loading discharge log: {args.discharge_csv}")
    d = load_log(args.discharge_csv, args.turns)
    print(f"  {len(d)} samples over "
          f"{(d['time'].iloc[-1] - d['time'].iloc[0]).total_seconds()/60:.1f} min")

    print(f"Loading charge log: {args.charge_csv}")
    c = load_log(args.charge_csv, args.turns)
    print(f"  {len(c)} samples over "
          f"{(c['time'].iloc[-1] - c['time'].iloc[0]).total_seconds()/60:.1f} min")

    # Energy integration. We take absolute values because the sign depends
    # on clamp orientation and the user's convention (which direction is
    # "positive" power). For an efficiency ratio we only care about magnitudes.
    e_out = abs(integrate_energy(d))
    e_in = abs(integrate_energy(c))

    print("\n" + "=" * 60)
    print("  AC-to-AC Round-Trip Efficiency Report")
    print("=" * 60)
    print(f"  Discharge (E_out):  {e_out:7.3f} kWh")
    print(f"  Charge    (E_in):   {e_in:7.3f} kWh")

    eta = e_out / e_in
    # Uncertainty: ratio of two measurements, each with CW121_ACCURACY
    eta_err = eta * np.sqrt(2) * CW121_ACCURACY

    print(f"\n  η_RT (AC-to-AC):    {eta*100:5.2f}% ± {eta_err*100:.2f}%")

    # PowerMate cross-check
    print("\n" + "-" * 60)
    print("  Phase-A cross-check vs PowerMate")
    print("-" * 60)
    pa_discharge = abs(integrate_phase(d, 'a'))
    pa_charge = abs(integrate_phase(c, 'a'))
    print(f"  CW121 phase A discharge: {pa_discharge:6.3f} kWh")
    if args.powermate_discharge is not None:
        diff = 100 * (pa_discharge - args.powermate_discharge) / args.powermate_discharge
        print(f"  PowerMate discharge:     {args.powermate_discharge:6.3f} kWh "
              f"(CW121 - PowerMate: {diff:+.2f}%)")
        if abs(diff) > 2.0:
            print("  WARNING: CW121 vs PowerMate disagreement > 2%. "
                  "Check turn count, clamp direction, phase assignment.")

    print(f"  CW121 phase A charge:    {pa_charge:6.3f} kWh")
    if args.powermate_charge is not None:
        diff = 100 * (pa_charge - args.powermate_charge) / args.powermate_charge
        print(f"  PowerMate charge:        {args.powermate_charge:6.3f} kWh "
              f"(CW121 - PowerMate: {diff:+.2f}%)")

    # Balance sanity check
    print("\n" + "-" * 60)
    print("  Three-phase balance (should be roughly equal)")
    print("-" * 60)
    pa_d = abs(integrate_phase(d, 'a'))
    pb_d = abs(integrate_phase(d, 'b'))
    pc_d = abs(integrate_phase(d, 'c'))
    print(f"  Discharge phase A/B/C: {pa_d:.3f} / {pb_d:.3f} / {pc_d:.3f} kWh")
    imbalance = 100 * (max(pa_d, pb_d, pc_d) - min(pa_d, pb_d, pc_d)) / \
                np.mean([pa_d, pb_d, pc_d])
    print(f"  Imbalance: {imbalance:.1f}% "
          f"({'OK' if imbalance < 5 else 'check load distribution'})")


if __name__ == '__main__':
    sys.exit(main())

"""
Interfacial recovery rheology from particle-tracking strain data.

Python version of the Excel workbook "LPHS_merged_TSI.xlsm" (sheets CO and RE).

Inputs
------
1. Strain-versus-time data for each recovery iteration: one table per iteration
   with columns "Time (s)" and "Strain (%)". These are the files written by
   particle_tracking_strain.ipynb, or the matching sheets of the merged workbook.
2. Oscillatory time-sweep data from the rheometer (sheet "Timesweepdata"), used
   for the stress amplitude sigma_0 of each iteration.
3. An iteration table (iterations.csv) that lists, for each iteration, its
   strain level, its sheet/file, the cessation time t_n and the phase w*t_n.

For each iteration (sheet CO in Excel)
--------------------------------------
    gamma_0      = [max(gamma, last 95 points up to t_n) - min(gamma, last 101 points up to t_n)] / 2
    sigma(t_n)   = sigma_0 * sin(w*t_n + delta)
    gamma_total  = gamma(t_n)
    gamma_unrec  = same window formula as gamma_0 (as in the workbook)
    gamma_rec    = gamma_total - gamma_unrec
    rates        = d/dt_n of gamma_total, gamma_unrec, gamma_rec across the
                   iterations of one strain level (forward, central, backward
                   differences, as in the workbook)
    products     = sigma(t_n)*gamma_rec, sigma(t_n)*rate_rec, sigma(t_n)*rate_unrec

For each strain level (sheet RE in Excel)
-----------------------------------------
    G'_solid  = |2 <sigma*gamma_rec>      / <gamma_0>^2| * 100
    G''_solid = |2 <sigma*rate_rec>       / (w <gamma_0>^2)| * 100
    G''_fluid = |2 <sigma*rate_unrec>     / (w <gamma_0>^2)| * 100
    G''_total = G''_solid + G''_fluid,  tan(delta)_solid = G''_solid / G'_solid
(The factor 100 converts strain from % to a fraction. The workbook uses w = 1 rad/s.)

Usage
-----
    python recovery_rheology.py LPHS_merged_TSI.xlsm --iterations iterations.csv --out results.xlsx

Cite: B. K C, J. J. Griebler, S. Rogers, G. F. Christopher,
J. Colloid Interface Sci. 724 (2026) 141262. https://doi.org/10.1016/j.jcis.2026.141262
"""
from __future__ import annotations

import argparse
import math

import numpy as np
import pandas as pd

# Window lengths used by the workbook for gamma_0 (rows before t_n, inclusive of t_n)
MAX_WINDOW = 94
MIN_WINDOW = 100


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------
def load_strain_table(source, sheet: str | None = None) -> pd.DataFrame:
    """Read one strain table with columns 'Time (s)' and 'Strain (%)'."""
    df = pd.read_excel(source, sheet_name=sheet) if sheet is not None else pd.read_excel(source)
    df = df.iloc[:, :2]
    df.columns = ["time", "strain"]
    return df.dropna().reset_index(drop=True)


def load_timesweep(workbook, block_rows: int = 15, files_per_level: int = 4) -> pd.DataFrame:
    """
    Average each time-sweep block of sheet 'Timesweepdata'.

    The sheet holds one block per strain level (15 rows each: header, units, data)
    and, inside each block, one group of columns per iteration file:
    Step time, Storage modulus, Loss modulus, Oscillation stress, Phase angle.
    """
    raw = pd.read_excel(workbook, sheet_name="Timesweepdata", header=None)
    rows = []
    n_levels = math.ceil(len(raw) / block_rows)
    for level in range(n_levels):
        top = level * block_rows
        data = raw.iloc[top + 2: top + block_rows - 1]  # rows 3..14 of the block
        for k in range(files_per_level):
            c = 1 + 6 * k  # B, H, N, T
            block = data.iloc[:, c:c + 5].apply(pd.to_numeric, errors="coerce").dropna(how="all")
            if block.empty:
                continue
            rows.append({
                "level": level + 1,
                "iteration_in_level": k + 1,
                "G_storage": block.iloc[:, 1].mean(),
                "G_loss": block.iloc[:, 2].mean(),
                "sigma_0": block.iloc[:, 3].mean(),
                "phase_deg": block.iloc[:, 4].mean(),
            })
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Per-iteration calculation (sheet CO)
# ----------------------------------------------------------------------------
def iteration_values(df: pd.DataFrame, t_n: float, sigma_0: float, phase_rad: float,
                     delta_deg: float = 13.0) -> dict:
    t = df["time"].to_numpy()
    g = df["strain"].to_numpy()
    hits = np.flatnonzero(np.isclose(t, t_n, atol=1e-9))
    if hits.size == 0:
        raise ValueError(f"t_n = {t_n} s not found in the time column")
    i = int(hits[0])                     # 0-based data index of t_n
    excel_row = i + 2                    # Excel row number (header in row 1)

    window_max = g[max(0, i - MAX_WINDOW): i + 1]
    window_min = g[max(0, i - MIN_WINDOW): i + 1]
    gamma_0 = (window_max.max() - window_min.min()) / 2
    gamma_unrec = gamma_0                # the workbook uses the same formula
    gamma_total = g[i]
    sigma_tn = sigma_0 * math.sin(phase_rad + math.radians(delta_deg))

    return {
        "rows_total": len(t) + 1,                     # Excel COUNTA incl. header
        "time_max": t.max(),
        "omega_from_data": 2 * math.pi / (t[96] - t[0]) if len(t) > 96 else np.nan,
        "tn_row": excel_row,
        "recovery_rows": len(t) + 1 - excel_row,
        "t_n": t_n,
        "gamma_0": gamma_0,
        "sigma_tn": sigma_tn,
        "gamma_total": gamma_total,
        "gamma_unrec": gamma_unrec,
        "gamma_rec": gamma_total - gamma_unrec,
    }


def finite_difference(y: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Forward difference for the first point, (y[i+1]-y[i-1])/(t[i+1]-t[i-1]) inside, backward for the last."""
    d = np.empty(len(y))
    d[0] = (y[1] - y[0]) / (t[1] - t[0])
    d[-1] = (y[-1] - y[-2]) / (t[-1] - t[-2])
    for i in range(1, len(y) - 1):
        d[i] = (y[i + 1] - y[i - 1]) / (t[i + 1] - t[i - 1])
    return d


def add_rates(co: pd.DataFrame) -> pd.DataFrame:
    """Rates across the iterations of each level: forward / central / backward."""
    co = co.copy()
    for name, col in [("rate_total", "gamma_total"), ("rate_unrec", "gamma_unrec"), ("rate_rec", "gamma_rec")]:
        co[name] = np.nan
        for _, grp in co.groupby("level", sort=False):
            if len(grp) < 2:
                continue
            co.loc[grp.index, name] = finite_difference(grp[col].to_numpy(), grp["t_n"].to_numpy())
    co["sigma_x_gamma_rec"] = co["gamma_rec"] * co["sigma_tn"]
    co["sigma_x_rate_rec"] = co["rate_rec"] * co["sigma_tn"]
    co["sigma_x_rate_unrec"] = co["rate_unrec"] * co["sigma_tn"]
    return co


# ----------------------------------------------------------------------------
# Per-level moduli (sheet RE)
# ----------------------------------------------------------------------------
def level_moduli(co: pd.DataFrame, ts: pd.DataFrame, omega: float = 1.0) -> pd.DataFrame:
    out = []
    for level, grp in co.groupby("level", sort=False):
        g0 = grp["gamma_0"].mean()
        gs = abs(2 * grp["sigma_x_gamma_rec"].mean() / g0 ** 2) * 100
        gss = abs(2 * grp["sigma_x_rate_rec"].mean() / (omega * g0 ** 2)) * 100
        gsf = abs(2 * grp["sigma_x_rate_unrec"].mean() / (omega * g0 ** 2)) * 100
        tsl = ts[ts["level"] == level]
        out.append({
            "level": level,
            "applied_strain_pct": grp["applied_strain_pct"].iloc[0],
            "sigma_0_avg": grp["sigma_0"].mean(),
            "gamma_0_avg": g0,
            "G_solid_storage": gs,
            "G_solid_loss": gss,
            "G_fluid_loss": gsf,
            "G_total_loss": gss + gsf,
            "tan_delta_solid": gss / gs if gs else np.nan,
            "timesweep_G_storage": tsl["G_storage"].mean(),
            "timesweep_G_loss": tsl["G_loss"].mean(),
        })
    re = pd.DataFrame(out)
    re["G_fluid_loss_change"] = re["G_fluid_loss"].pct_change().fillna(0)
    return re


# ----------------------------------------------------------------------------
# Driver
# ----------------------------------------------------------------------------
def run(workbook, iterations: pd.DataFrame, delta_deg: float = 13.0, omega: float = 1.0,
        use_measured_phase: bool = False):
    ts = load_timesweep(workbook)
    rows = []
    for _, it in iterations.iterrows():
        df = load_strain_table(workbook, it["sheet"])
        tsrow = ts[(ts["level"] == it["level"]) & (ts["iteration_in_level"] == it["iteration_in_level"])]
        sigma_0 = float(tsrow["sigma_0"].iloc[0])
        delta = float(tsrow["phase_deg"].iloc[0]) if use_measured_phase else delta_deg
        vals = iteration_values(df, it["t_n"], sigma_0, it["phase_rad"], delta)
        rows.append({"level": it["level"], "iteration_in_level": it["iteration_in_level"],
                     "sheet": it["sheet"], "applied_strain_pct": it["applied_strain_pct"],
                     "sigma_0": sigma_0, "phase_deg_timesweep": float(tsrow["phase_deg"].iloc[0]), **vals})
    co = add_rates(pd.DataFrame(rows))
    re = level_moduli(co, ts, omega)
    return co, re, ts


def save_results(path, co, re, ts):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        re.to_excel(xw, sheet_name="RE_moduli", index=False)
        co.to_excel(xw, sheet_name="CO_iterations", index=False)
        ts.to_excel(xw, sheet_name="Timesweep_averages", index=False)
        for ws in xw.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = max(12, len(str(col[0].value)) + 2)
            ws.freeze_panes = "A2"

    fig, ax = plt.subplots(figsize=(5, 4))
    x = re["applied_strain_pct"]
    ax.loglog(x, re["G_solid_storage"], "o-", label="G'$_{solid}$")
    ax.loglog(x, re["G_solid_loss"], "s-", label="G''$_{solid}$")
    ax.loglog(x, re["G_fluid_loss"], "^-", label="G''$_{fluid}$")
    ax.set_xlabel("Strain amplitude (%)")
    ax.set_ylabel("Modulus (N/m)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(str(path).rsplit(".", 1)[0] + "_moduli.png", dpi=200)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("workbook", help="merged workbook with strain sheets and Timesweepdata")
    p.add_argument("--iterations", required=True, help="CSV: level, iteration_in_level, sheet, applied_strain_pct, t_n, phase_rad")
    p.add_argument("--out", default="recovery_results.xlsx")
    p.add_argument("--delta-deg", type=float, default=13.0, help="phase lag added to w*t_n (workbook: 13 degrees)")
    p.add_argument("--omega", type=float, default=1.0, help="angular frequency in rad/s (workbook: 1)")
    p.add_argument("--use-measured-phase", action="store_true", help="use the time-sweep phase angle instead of --delta-deg")
    a = p.parse_args()
    co, re, ts = run(a.workbook, pd.read_csv(a.iterations), a.delta_deg, a.omega, a.use_measured_phase)
    save_results(a.out, co, re, ts)
    print(re.to_string(index=False))


if __name__ == "__main__":
    main()

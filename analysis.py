"""A/B test: does moving the first gate from level 30 to 40 change retention?

Control   = gate_30
Treatment = gate_40
"""
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")  # draw charts to files, no pop-up window
import matplotlib.pyplot as plt

CONTROL, TREATMENT = "gate_30", "gate_40"
ALPHA = 0.05  # significance level; also gives the 95% confidence intervals
Z_CRIT = stats.norm.ppf(1 - ALPHA / 2)  # about 1.96


def heading(text):
    print("\n" + "=" * 60 + f"\n{text}\n" + "=" * 60)


# ---------------------------------------------------------------
# 1. Load data and check quality
# ---------------------------------------------------------------
df = pd.read_csv("cookie_cats.csv")

heading("1. DATA QUALITY")
print(f"Rows: {len(df):,}")
print(f"Missing values (total): {df.isna().sum().sum()}")
print(f"Duplicate userids: {df['userid'].duplicated().sum()}")
print("Group sizes:")
print(df["version"].value_counts().to_string())

# ---------------------------------------------------------------
# 2. Sample ratio mismatch (SRM) check
# If users were split 50/50, group sizes should be close to equal.
# A tiny p-value means the split is broken and results can't be trusted.
# ---------------------------------------------------------------
heading("2. SAMPLE RATIO MISMATCH CHECK")
observed = [(df["version"] == CONTROL).sum(), (df["version"] == TREATMENT).sum()]
expected = [len(df) / 2, len(df) / 2]  # what a perfect 50/50 split gives
chi2, p_srm = stats.chisquare(observed, f_exp=expected)
print(f"Observed: {CONTROL}={observed[0]:,}, {TREATMENT}={observed[1]:,}")
print(f"Chi-square = {chi2:.3f}, p = {p_srm:.4f}")
if p_srm < ALPHA:
    print("WARNING: sample ratio mismatch. The groups are not a clean 50/50 split.")
else:
    print("OK: no sign of a sample ratio mismatch.")

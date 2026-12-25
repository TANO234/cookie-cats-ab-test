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

# ---------------------------------------------------------------
# 3. Two-proportion z-test for each retention metric
# ---------------------------------------------------------------
control = df[df["version"] == CONTROL]
treatment = df[df["version"] == TREATMENT]


def z_test(metric):
    """Compare retention rates (treatment minus control). Returns a dict of results."""
    n1, n2 = len(control), len(treatment)
    p1 = control[metric].mean()    # control retention rate
    p2 = treatment[metric].mean()  # treatment retention rate
    diff = p2 - p1

    # Test: assume no difference, so pool both groups to estimate the rate
    p_pool = (control[metric].sum() + treatment[metric].sum()) / (n1 + n2)
    se_test = np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z = diff / se_test
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))  # two-sided

    # Confidence interval: no pooling, each group keeps its own variance
    se_ci = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    ci = (diff - Z_CRIT * se_ci, diff + Z_CRIT * se_ci)

    return {"p1": p1, "p2": p2, "diff": diff, "rel_diff": diff / p1,
            "ci": ci, "z": z, "p_value": p_value, "se_ci": se_ci}


heading("3. TWO-PROPORTION Z-TEST (treatment minus control)")
results = {m: z_test(m) for m in ["retention_1", "retention_7"]}
for metric, r in results.items():
    print(f"\n{metric}")
    print(f"  {CONTROL}: {r['p1']:.4%}   {TREATMENT}: {r['p2']:.4%}")
    print(f"  Absolute difference: {r['diff'] * 100:+.3f} percentage points")
    print(f"  Relative difference: {r['rel_diff']:+.2%}")
    print(f"  95% CI for absolute difference: "
          f"[{r['ci'][0] * 100:+.3f}, {r['ci'][1] * 100:+.3f}] percentage points")
    print(f"  z = {r['z']:.3f}, p = {r['p_value']:.4f}")
    print("  Significant at 5%" if r["p_value"] < ALPHA else "  Not significant at 5%")

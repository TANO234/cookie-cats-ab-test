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

# ---------------------------------------------------------------
# 4. Game rounds: outliers, with/without comparison, Mann-Whitney U
# ---------------------------------------------------------------
heading("4. GAME ROUNDS (sum_gamerounds)")

# IQR rule: an extreme outlier is above Q3 + 3 * IQR
q1, q3 = df["sum_gamerounds"].quantile([0.25, 0.75])
upper_limit = q3 + 3 * (q3 - q1)
is_outlier = df["sum_gamerounds"] > upper_limit
print(f"Q1 = {q1:.0f}, Q3 = {q3:.0f}, extreme outlier limit = {upper_limit:.0f} rounds")
print(f"Outliers flagged: {is_outlier.sum():,} ({is_outlier.mean():.2%} of players)")
print(f"Largest value: {df['sum_gamerounds'].max():,}; "
      f"next largest: {df['sum_gamerounds'].nlargest(2).iloc[1]:,}")
print(f"Players with 0 rounds: {(df['sum_gamerounds'] == 0).sum():,} "
      f"({(df['sum_gamerounds'] == 0).mean():.2%})")


def compare_rounds(data, label):
    """Print mean/median per group and run a Mann-Whitney U test."""
    a = data.loc[data["version"] == CONTROL, "sum_gamerounds"]
    b = data.loc[data["version"] == TREATMENT, "sum_gamerounds"]
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    print(f"\n{label} (n = {len(data):,})")
    print(f"  {CONTROL}: mean {a.mean():.2f}, median {a.median():.0f}")
    print(f"  {TREATMENT}: mean {b.mean():.2f}, median {b.median():.0f}")
    print(f"  Mann-Whitney U = {u:,.0f}, p = {p:.4f}")


compare_rounds(df, "All players")
compare_rounds(df[~is_outlier], "Without extreme outliers")

# ---------------------------------------------------------------
# 5. Power analysis: players needed per group to detect the observed
#    difference with 80% power at the 5% significance level
# ---------------------------------------------------------------
heading("5. POWER ANALYSIS (80% power, 5% significance)")
Z_POWER = stats.norm.ppf(0.80)  # about 0.84


def sample_size_per_group(p1, p2):
    """Standard sample size formula for comparing two proportions."""
    p_bar = (p1 + p2) / 2
    top = (Z_CRIT * np.sqrt(2 * p_bar * (1 - p_bar))
           + Z_POWER * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return top / (p1 - p2) ** 2


for metric, r in results.items():
    needed = sample_size_per_group(r["p1"], r["p2"])
    print(f"{metric}: observed difference {r['diff'] * 100:+.3f} pp "
          f"-> about {np.ceil(needed):,.0f} players per group "
          f"(we had {len(control):,} and {len(treatment):,})")

# ---------------------------------------------------------------
# 6. Charts
# ---------------------------------------------------------------
heading("6. CHARTS")

# Chart 1: retention by version, with 95% error bars
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, metric in zip(axes, ["retention_1", "retention_7"]):
    rates, errors = [], []
    for group in (control, treatment):
        p = group[metric].mean()
        se = np.sqrt(p * (1 - p) / len(group))  # standard error of one proportion
        rates.append(p * 100)
        errors.append(Z_CRIT * se * 100)         # half-width of the 95% CI
    ax.bar([CONTROL, TREATMENT], rates, yerr=errors, capsize=6,
           color=["#4C72B0", "#DD8452"])
    ax.set_title(metric.replace("_", " "))
    ax.set_ylabel("Retention rate (%)")
    ax.set_ylim(0, max(rates) * 1.25)
fig.suptitle("Retention by version (error bars = 95% CI)")
fig.tight_layout()
fig.savefig("retention_by_version.png", dpi=150)
print("Saved retention_by_version.png")

# Chart 2: distribution of game rounds. Top 1% is clipped for display only.
clip_at = df["sum_gamerounds"].quantile(0.99)
shown = df[df["sum_gamerounds"] <= clip_at]
bins = np.linspace(0, clip_at, 41)
fig, ax = plt.subplots(figsize=(8, 4))
for group, color in [(CONTROL, "#4C72B0"), (TREATMENT, "#DD8452")]:
    ax.hist(shown.loc[shown["version"] == group, "sum_gamerounds"],
            bins=bins, alpha=0.6, label=group, color=color)
ax.set_xlabel("Game rounds played in first 14 days")
ax.set_ylabel("Number of players")
ax.set_title(f"Game rounds by version (display clipped at 99th percentile = {clip_at:.0f})")
ax.legend()
fig.tight_layout()
fig.savefig("gamerounds_distribution.png", dpi=150)
print("Saved gamerounds_distribution.png")

# Cookie Cats A/B Test: Moving the First Gate from Level 30 to Level 40

## Question
Did moving the first gate in Cookie Cats from level 30 to level 40 change player retention?

## Data
The Cookie Cats A/B test dataset from Kaggle (search "Cookie Cats mobile games A/B testing"). The CSV is **not** included in this repo. Download it and save it as `cookie_cats.csv` in the project folder.

- 90,189 players, one row per player
- `userid`: player ID
- `version`: `gate_30` (control) or `gate_40` (treatment)
- `sum_gamerounds`: total rounds the player played
- `retention_1` / `retention_7`: whether the player came back after 1 / 7 days (True/False)

## Method
Run with `pip install -r requirements.txt` then `python analysis.py`. Full output is in `results.txt`.

1. **Data quality:** missing values, duplicate user IDs, group sizes.
2. **Sample ratio mismatch (SRM):** chi-square test of group sizes against an even 50/50 split.
3. **Retention:** two-proportion z-test (two-sided, 5% level) for each retention metric, with a 95% confidence interval on the absolute difference (treatment minus control).
4. **Game rounds:** outliers flagged with the IQR rule (above Q3 + 3 x IQR). Results shown with and without them, tested with Mann-Whitney U.
5. **Power analysis:** players per group needed to detect the observed difference at 80% power and 5% significance.

## Results

**Data checks:** no missing values, no duplicate user IDs. 44,700 players in `gate_30`, 45,489 in `gate_40`.

**Sample ratio mismatch:** chi-square = 6.902, p = 0.0086. **This is a warning** (see Limitations).

| Metric | gate_30 | gate_40 | Abs. difference | Relative difference | 95% CI (abs. diff.) | p-value |
|---|---|---|---|---|---|---|
| 1-day retention | 44.8188% | 44.2283% | -0.591 pp | -1.32% | [-1.239, +0.058] pp | 0.0744 |
| 7-day retention | 19.0201% | 18.2000% | -0.820 pp | -4.31% | [-1.328, -0.312] pp | 0.0016 |

**Game rounds** (Mann-Whitney U):

| Sample | gate_30 mean / median | gate_40 mean / median | p-value |
|---|---|---|---|
| All players (n = 90,189) | 52.46 / 17 | 51.30 / 16 | 0.0502 |
| Without outliers (n = 84,485) | 30.67 / 15 | 30.71 / 14 | 0.0557 |

The IQR rule flagged 5,704 players (6.32%) above 189 rounds. The largest single value is 49,854 rounds; the next largest is 2,961. 3,994 players (4.43%) played 0 rounds.

**Power analysis** (players needed per group, 80% power):

| Metric | Observed difference | Needed per group | We had |
|---|---|---|---|
| 1-day retention | -0.591 pp | about 111,191 | 44,700 / 45,489 |
| 7-day retention | -0.820 pp | about 35,349 | 44,700 / 45,489 |

### Charts

![Retention by version with 95% error bars](retention_by_version.png)

![Distribution of game rounds by version](gamerounds_distribution.png)

The game rounds chart is clipped at the 99th percentile for display only; the tests use all the data.

## Recommendation
Keep the gate at level 30. 7-day retention is lower with the gate at level 40, and the confidence interval excludes zero. Nothing in the data shows an upside to moving it, and 1-day retention and game rounds show no clear change either way. Do not ship the level 40 change on this evidence.

## Limitations
- **Sample ratio mismatch.** The group sizes differ more than a fair 50/50 split would normally allow (p = 0.0086). This can mean the random assignment or the data logging had a problem. Until the cause is found, treat the results as less certain than the p-values suggest.
- **1-day retention is underpowered.** The observed gap is -0.591 pp, and detecting a gap that size reliably would take about 111,191 players per group, more than the roughly 45,000 we had. "Not significant" here does not mean "no effect".
- **Sample size is set after seeing the data.** The power analysis uses the observed differences, which is a rough guide and not a proper pre-test plan.
- **Two retention metrics were tested** with no correction for multiple comparisons.
- **Game rounds is highly skewed**, so the mean is driven by a few heavy players. The IQR rule flags 6.32% of players because the data is so skewed; the Mann-Whitney test is rank-based and less affected by them.
- **Game rounds p-values sit right at the 5% line** (0.0502 and 0.0557), so I do not claim an effect on rounds either way.
- **Only retention and rounds were measured.** The data has no revenue or ad data, and a longer gate may change those.

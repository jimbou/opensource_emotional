# Data Analysis

This document describes how the final statistical analysis is performed after the structural and communication features have been constructed.

---

# 1. Analysis Inputs

The analysis stage starts from three processed files:

## 1.1 `pr_dataset_structural.csv`

This file contains one row per focal PR and includes:

- merge outcome
- contributor return labels
- contributor history
- structural discussion features

## 1.2 `pr_nlp_features.csv`

This file contains PR-level aggregated communication variables:

- mean toxicity
- max toxicity
- mean sentiment
- mean anger
- mean politeness

## 1.3 `comments_scored.csv`

This file contains comment-level NLP scores and is used only for additional temporal checks.

---

# 2. Final Analysis Dataset

The main analysis dataset is built by merging:

- `pr_dataset_structural.csv`
- `pr_nlp_features.csv`

on:

- `repo`
- `pr_number`

This produces one final PR-level table used in the regressions.

Each row corresponds to **one focal pull request**.

---

# 3. Core Variables Used in Analysis

## 3.1 Outcomes

### Merge outcome
- `merged = 1` if the PR was merged
- `merged = 0` otherwise

### Contributor return
- `returned_30`
- `returned_90`
- `returned_180`

Each return variable equals `1` if the PR author opens another PR in the same repository within the specified number of days.

---

## 3.2 Main Communication Variables

The project keeps several communication variables, but the final analysis emphasizes:

- `max_toxicity`
- `max_toxicity_x100`
- `mean_sentiment`
- `mean_anger`
- `mean_politeness`

### Why `max_toxicity_x100`?
Toxicity scores are numerically very small, so the analysis rescales max toxicity:

\[
\text{max\_toxicity\_x100} = 100 \times \text{max\_toxicity}
\]

This does not change the substance of the model. It only makes coefficients easier to interpret.

---

## 3.3 Binary Toxicity Robustness Variables

Because toxicity is sparse, the analysis also defines:

- `any_toxic_comment_005 = 1` if `max_toxicity >= 0.05`
- `any_toxic_comment_010 = 1` if `max_toxicity >= 0.10`

These provide alternative operationalizations of “toxic discussion present.”

---

## 3.4 Structural and History Controls

The final models also include:

- `log_num_comments_received`
- `num_participants`
- `log_prior_pr_count`
- `log_first_response_delay_hours`
- `is_newcomer`
- `C(repo)` for repository fixed effects

These variables help distinguish communication effects from discussion size, contributor history, and repository differences.

---

# 4. Descriptive Statistics

Before regression, the analysis produces summary statistics for:

- outcomes
- communication variables
- structural variables
- contributor history variables

This includes:

- counts
- means
- standard deviations
- percentiles
- repository-level summaries

These descriptive results are written to:

```text
results/descriptive_stats.txt
````

---

# 5. Exploratory Visual Analysis

The project generates figures to inspect the distributions and patterns of key variables before and alongside regression.

Examples include:

* distribution of sentiment
* distribution of max toxicity
* max toxicity by repository
* max toxicity by merge outcome
* max toxicity by return outcome
* newcomer vs experienced comparisons
* coefficient / odds-ratio plots for the main regressions

These figures help identify skew, sparsity, and group differences before formal interpretation.

---

# 6. Multicollinearity Check

Before fitting the main regressions, the analysis computes **variance inflation factors (VIF)** for the communication predictors:

* `max_toxicity_x100`
* `mean_sentiment`
* `mean_anger`
* `mean_politeness`

This checks whether the NLP-derived variables are so correlated that the coefficient estimates become unstable.

In the final results, VIF values are all low, so multicollinearity is not a major concern.

---

# 7. Main Regression Models

The project uses **logistic regression** with **HC3 robust standard errors**.

---

## 7.1 Merge Model

The main merge model is:

```text
merged ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
       + log_num_comments_received + num_participants
       + log_prior_pr_count + log_first_response_delay_hours
       + is_newcomer + C(repo)
```

This model tests which communication signals are associated with the probability that a PR is merged.

---

## 7.2 Return Models

For each return horizon:

```text
returned_30  ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
             + log_num_comments_received + num_participants
             + log_prior_pr_count + log_first_response_delay_hours
             + is_newcomer + C(repo)

returned_90  ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
             + log_num_comments_received + num_participants
             + log_prior_pr_count + log_first_response_delay_hours
             + is_newcomer + C(repo)

returned_180 ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
             + log_num_comments_received + num_participants
             + log_prior_pr_count + log_first_response_delay_hours
             + is_newcomer + C(repo)
```

These models test whether communication signals are associated with contributor return after controlling for history and discussion structure.

---

# 8. Interaction Models

Two interaction models are included.

## 8.1 Newcomer Sensitivity

```text
returned_90 ~ max_toxicity_x100 * is_newcomer + mean_sentiment + mean_anger
            + mean_politeness + controls + C(repo)
```

This tests whether harsh language is associated with return differently for newcomers versus experienced contributors.

## 8.2 Politeness Moderation

```text
returned_90 ~ max_toxicity_x100 * mean_politeness + mean_sentiment + mean_anger
            + controls + C(repo)
```

This tests whether politeness changes the association between harsh language and contributor return.

---

# 9. Robustness Checks

Because toxicity is rare, the project includes additional robustness analyses.

## 9.1 Binary Toxicity Models

The main continuous toxicity variable is replaced with:

* `any_toxic_comment_005`
* `any_toxic_comment_010`

for both:

* merge outcome
* 90-day return

This checks whether the main results depend on the exact operationalization of toxicity.

## 9.2 Author Fixed Effects

The project also attempts models with:

```text
+ C(author)
```

to control for contributor-specific baseline differences.

In the final run, these models fail with singular matrices, likely because of:

* sparse within-author variation
* many author dummy variables
* limited outcome variation for many contributors

This is reported honestly as a failed robustness attempt.

## 9.3 Temporal Departure Analysis

A temporal sentiment analysis for “leavers” is also attempted using `comments_scored.csv`, but the final data does not contain enough multi-PR leavers for a reliable analysis.

---

# 10. Interpretation Strategy

The project uses the regressions to identify **associations**, not causal effects.

Interpretation focuses on:

* sign of the coefficient
* statistical significance
* whether results are stable across operationalizations
* whether communication variables remain meaningful after controlling for structure and history

Special care is taken not to over-interpret counterintuitive coefficients from sparse variables such as toxicity.

---

# 11. What the Final Analysis Showed

The final analysis supports several broad conclusions.

## 11.1 Merge outcome

Communication variables matter more for merge than for return.

In particular:

* sentiment is the clearest communication predictor
* anger is positively associated with merge
* politeness is negatively associated with merge
* max toxicity has only a small role

## 11.2 Contributor return

Contributor return is dominated by **prior experience**.

After controlling for contributor history and discussion structure:

* max toxicity is not significant in the main continuous return models
* sentiment is not significant
* politeness is not significant
* anger remains positive

## 11.3 Toxicity

Toxicity is too sparse to behave like a strong, stable predictor.

Its relationship with outcomes changes depending on:

* whether it is modeled continuously or as a thresholded indicator
* which outcome is being analyzed

This is why the project avoids a simplistic “toxicity drives people away” conclusion.

---

# 12. Output Files

The analysis stage produces:

| File                             | Description                                           |
| -------------------------------- | ----------------------------------------------------- |
| `results/descriptive_stats.txt`  | Descriptive statistics and repository-level summaries |
| `results/regression_results.txt` | Full regression outputs and robustness checks         |
| `results/figures/*.png`          | Distributions, comparisons, and coefficient plots     |

---

# 13. Summary

The data analysis stage has five main components:

1. merge structural and PR-level NLP features
2. inspect descriptive statistics and distributions
3. fit logistic regressions for merge and return
4. test newcomer and politeness interactions
5. run robustness checks using alternative toxicity definitions

The final analysis shows that communication signals are more informative for **PR merge outcome** than for **contributor return**, while contributor history remains the strongest determinant of whether authors come back.



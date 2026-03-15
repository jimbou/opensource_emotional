# Communication Tone, Pull Request Outcomes, and Contributor Return in Open Source

A reproducible GitHub analytics pipeline for studying associations between
communication signals in pull request discussions and two outcomes:

**Project for the course Quantitative Analysis of Open Source Software at Peking Univeristy**

1. **PR acceptance** (`merged`)
2. **Contributor return**, operationalized as the PR author opening another PR
   in the same repository within 30 / 90 / 180 days

The project is observational: it studies **associations**, not causal effects.

---

## Research Questions

| RQ | Question |
|----|----------|
| RQ1 | Which communication signals are associated with the probability that a PR is merged? |
| RQ2 | Which communication signals are associated with the probability that the PR author returns within 30 / 90 / 180 days? |
| RQ3 | Do newcomers and experienced contributors differ in return patterns and communication exposure? |
| RQ4 | Does politeness change the association between harsh language and contributor return? |

---

## Pipeline Overview

```text
01_collect_prs.py      ->  data/raw/pull_requests.csv
02_collect_comments.py ->  data/raw/pr_comments.csv
03_build_dataset.py    ->  data/processed/pr_dataset_structural.csv
04_score_text.py       ->  data/processed/comments_scored.csv
                           data/processed/pr_nlp_features.csv
05_analysis.py         ->  results/descriptive_stats.txt
                           results/regression_results.txt
                           results/figures/*.png
````

---

## Dataset Scale

| Item                              | Count                                                                      |
| --------------------------------- | -------------------------------------------------------------------------- |
| Repositories                      | 3 (`kubernetes/kubernetes`, `vercel/next.js`, `scikit-learn/scikit-learn`) |
| Total PRs collected (wide window) | ~23,800                                                                    |
| Focal PRs in final analysis       | 12,098                                                                     |
| Unique PR authors                 | 2,210                                                                      |
| Raw comment rows collected        | ~253 MB CSV                                                                |
| Scored comments                   | ~100k scoreable comments after filtering / dedup-backed scoring            |

---

## Setup

```bash
# 1. Create and activate a virtual environment.
python -m venv .venv
source .venv/bin/activate

# 2. Install dependencies.
pip install -r requirements.txt

# 3. Set your GitHub token.
cp .env.example .env
# Edit .env and paste your token.
# Create one at https://github.com/settings/tokens
```

---

## Running the Pipeline

Run each script in order. Most steps are idempotent: if output already exists,
the script will skip or reuse prior results.

```bash
python scripts/01_collect_prs.py
python scripts/02_collect_comments.py
python scripts/03_build_dataset.py
python scripts/04_score_text.py
python scripts/05_analysis.py
```

To rerun a step from scratch, delete its output file(s) first.

---

## Configuration

All key parameters are in `scripts/config.py`.

| Parameter                             | Meaning                                          |
| ------------------------------------- | ------------------------------------------------ |
| `REPOS`                               | Repositories to analyze                          |
| `COLLECTION_START` / `COLLECTION_END` | Wide PR collection window                        |
| `FOCAL_START` / `FOCAL_END`           | PRs included as analysis rows                    |
| `RETENTION_HORIZONS`                  | Return windows in days                           |
| `MIN_RECEIVED_COMMENTS`               | Minimum received comments required for inclusion |
| `NLP_BATCH_SIZE`                      | Batch size for model inference                   |

### Time windows used in the final project

* **Collection window:** `2023-07-01` to `2025-09-30`
* **Focal window:** `2024-01-01` to `2025-03-01`

This design serves three purposes:

1. **Lookback for contributor history**
   PRs from **Jul 2023 to Dec 2023** provide a 6-month history window before the focal period.
   This makes the newcomer / experienced distinction more defensible.

2. **Focal analysis window**
   PRs from **Jan 2024 to Mar 2025** become the actual rows in the analysis dataset.

3. **Return follow-up window**
   PRs after **Mar 2025** are needed to observe whether focal authors return within 30 / 90 / 180 days.

---

## NLP Signals

| Signal     | Model / Method                                     | Output                         |
| ---------- | -------------------------------------------------- | ------------------------------ |
| Toxicity   | `unitary/toxic-bert`                               | score in `[0, 1]`              |
| Sentiment  | `cardiffnlp/twitter-roberta-base-sentiment-latest` | `P(pos) - P(neg)` in `[-1, 1]` |
| Anger      | `j-hartmann/emotion-english-distilroberta-base`    | score in `[0, 1]`              |
| Politeness | Lexical marker density                             | score in `[0, 1]`              |

Models are downloaded from Hugging Face on first use. GPU is used automatically if available; CPU is supported.

---

## Key Design Decisions

### Unit of analysis

One row per **focal pull request**. The focal contributor is the **PR author**.

### Received communication

Only comments written by **someone other than the PR author**, excluding bots and trivial / empty comments.

### Return definition

A contributor is counted as returning if they open **another PR in the same repository** within 30 / 90 / 180 days of the focal PR.

This is deliberately conservative. Comment-only or review-only activity is not counted as return.

### Newcomer definition

`prior_pr_count` counts PRs by the same author in the same repo **before** the focal PR.

`is_newcomer = 1` if `prior_pr_count == 0`.

Because the data begins in July 2023, this should be interpreted as:

> **new within the observation window**, not necessarily first-time contributor ever.

### Collection window vs focal window

The collection window is wider than the focal window so the pipeline can compute:

* contributor history before focal PRs
* contributor return after focal PRs

### Communication aggregation

Comment-level NLP scores are aggregated to the PR level using received comments only.

The project keeps both:

* `mean_toxicity`
* `max_toxicity`

but the final analysis emphasizes:

* **`max_toxicity_x100`** for interpretability
* binary toxicity indicators:

  * `any_toxic_comment_005`
  * `any_toxic_comment_010`

This change was necessary because average toxicity was too weak and sparse to be very informative.

---

## Main Analysis

The final analysis uses logistic regression with HC3 robust standard errors and repository fixed effects.

### Merge model

```text
merged ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
       + log_num_comments_received + num_participants
       + log_prior_pr_count + log_first_response_delay_hours
       + is_newcomer + C(repo)
```

### Return models

For each horizon `N` in `{30, 90, 180}`:

```text
returned_N ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
           + log_num_comments_received + num_participants
           + log_prior_pr_count + log_first_response_delay_hours
           + is_newcomer + C(repo)
```

### Interaction models

* `max_toxicity_x100 * is_newcomer`
* `max_toxicity_x100 * mean_politeness`

### Robustness checks

* binary toxicity thresholds (`>= 0.05`, `>= 0.10`)
* attempted author fixed effects (`C(author)`), which failed due to singular matrices
* VIF check for multicollinearity

---

## Main Findings

* **Sentiment** is the clearest communication predictor of PR merge.
* **Prior experience** is by far the strongest predictor of contributor return.
* **Overt toxicity is rare** in these repositories, so toxicity effects are weak and operationalization-sensitive.
* **Anger** shows positive coefficients, likely capturing discussion intensity or engaged review rather than literal hostility.
* **Politeness** significantly moderates the toxicity-return association.
* The results do **not** support a simple “negative tone drives contributors away” story.

---

## Output Files

| File                                       | Description                               |
| ------------------------------------------ | ----------------------------------------- |
| `data/raw/pull_requests.csv`               | PR metadata in the wide collection window |
| `data/raw/pr_comments.csv`                 | Comments for focal PRs                    |
| `data/processed/pr_dataset_structural.csv` | Structural PR-level features              |
| `data/processed/comments_scored.csv`       | Comment-level NLP scores                  |
| `data/processed/pr_nlp_features.csv`       | PR-level aggregated NLP features          |
| `results/descriptive_stats.txt`            | Summary statistics                        |
| `results/regression_results.txt`           | Regression outputs                        |
| `results/figures/`                         | Generated plots                           |

---

## Limitations

* observational design: associations only
* return means opening another PR, not all future activity
* newcomer is measured within the observation window, not over all historical project activity
* toxicity is very sparse
* pre-trained NLP models may misread technical criticism
* only three large English-language repositories were studied

````

---




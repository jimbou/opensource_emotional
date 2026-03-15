
# Communication Tone, Pull Request Outcomes, and Contributor Return in Open Source


# 1. Project Overview

Open source development depends on voluntary participation and text-based coordination, especially through pull request discussions. These discussions help determine both whether contributions are accepted and whether contributors continue participating.

This project studies **associations between communication signals in GitHub pull request discussions and two outcomes**:

1. **pull request acceptance** (`merged`)
2. **contributor return**, operationalized as the PR author opening another pull request in the same repository within a specified time window

The project does **not** make causal claims. Its goal is to build a reproducible analytics pipeline and examine which discussion signals are empirically associated with contribution outcomes.

Using data from three large open source repositories, the study measures toxicity, sentiment, anger, and politeness in PR discussions and tests whether these signals are associated with merge decisions and future return after controlling for contributor history, discussion structure, and repository effects.

---

# 2. Research Questions

**RQ1:** Which communication signals in pull request discussions are associated with the probability that the pull request is merged?

**RQ2:** Which communication signals in pull request discussions are associated with the probability that the PR author returns to contribute again within 30, 90, or 180 days?

**RQ3:** Do newcomers and experienced contributors differ in return patterns and communication exposure?

**RQ4:** Does politeness change the association between harsh language and contributor return?

---

# 3. Study Design

## 3.1 Unit of Analysis

Each observation is one **focal pull request**. The focal contributor is the **PR author**.

## 3.2 Repositories

Three large, active repositories were selected to represent different technical ecosystems:

| Repository | Domain | Language |
|---|---|---|
| `kubernetes/kubernetes` | Cloud infrastructure | Go |
| `vercel/next.js` | Web framework | JavaScript / TypeScript |
| `scikit-learn/scikit-learn` | Machine learning | Python |

These repositories provide:

- large PR volume
- active review discussions
- English-language text suitable for NLP models
- diverse technical and contributor communities

## 3.3 Time Windows

The study uses three time regions:

- **Collection window:** `2023-07-01` to `2025-09-30`
- **Focal window:** `2024-01-01` to `2025-03-01`
- **Return follow-up window:** the period after each focal PR, up to 180 days, fully contained before `2025-09-30`

### Why the windows differ

The wider collection window is necessary for two reasons:

1. **Pre-focal lookback**  
   PRs from **Jul 2023 to Dec 2023** are used as a 6-month history window to estimate contributor experience before focal PRs.

2. **Post-focal follow-up**  
   PRs after **Mar 2025** are used to determine whether focal contributors return within 30 / 90 / 180 days.

This design reduces false newcomer assignments and ensures complete follow-up for retention indicators.

---

# 4. Data

## 4.1 Raw Data

| File | Description |
|---|---|
| `pull_requests.csv` | PR metadata in the wide collection window |
| `pr_comments.csv` | Issue-thread and review comments for focal PRs |

## 4.2 Processed Data

| File | Description |
|---|---|
| `pr_dataset_structural.csv` | Structural features per focal PR |
| `comments_scored.csv` | Comment-level NLP scores |
| `pr_nlp_features.csv` | PR-level aggregated NLP features |

## 4.3 Final Analysis Dataset

After merging structural and NLP features and applying the inclusion rules:

- **12,098 focal PRs**
- **2,210 unique PR authors**
- **3 repositories**
- **100k+ scoreable comment rows used in NLP analysis**

---

# 5. Outcome Definitions

## 5.1 PR Merge

Binary indicator:

- `1` if the PR was merged
- `0` otherwise

Overall merge rate in the final analysis set: **75.7%**

## 5.2 Contributor Return

A contributor is counted as returning if they open another PR in the **same repository** within `N` days of the focal PR.

Three horizons are used:

| Horizon | Return rate |
|---|---|
| 30 days | 76.8% |
| 90 days | 81.3% |
| 180 days | 83.5% |

This is a conservative operationalization of retention.

### Limitation
Contributors who remain active only through comments or reviews are **not** counted as returning.

---

# 6. Communication Metrics

NLP signals are computed at the **comment level** and then aggregated to the **PR level** over **received comments only**, meaning comments written by someone other than the PR author.

Bots, empty text, and very short comments are excluded.

## 6.1 Toxicity

- Model: `unitary/toxic-bert`
- Output: score in `[0, 1]`

PR-level features:

- `mean_toxicity`
- `max_toxicity`

Derived variables used in later analysis:

- `max_toxicity_x100`
- `any_toxic_comment_005` = 1 if `max_toxicity >= 0.05`
- `any_toxic_comment_010` = 1 if `max_toxicity >= 0.10`

### Important observation
Toxicity is extremely sparse in the final dataset:

- median `max_toxicity` is approximately `0.001`
- only about **1%** of PRs contain a comment with toxicity score `>= 0.05`

Because of this, the final analysis emphasizes **max toxicity** and binary toxicity indicators rather than average toxicity alone.

## 6.2 Sentiment

- Model: `cardiffnlp/twitter-roberta-base-sentiment-latest`
- Output: `P(positive) - P(negative)` in `[-1, 1]`

PR-level feature:

- `mean_sentiment`

## 6.3 Anger

- Model: `j-hartmann/emotion-english-distilroberta-base`
- Output: anger probability in `[0, 1]`

PR-level feature:

- `mean_anger`

## 6.4 Politeness

- Method: lexical politeness marker density
- Examples of markers: `please`, `thanks`, `sorry`, `could you`, `maybe`, `I think`

PR-level feature:

- `mean_politeness`

---

# 7. Structural and Control Variables

| Variable | Description |
|---|---|
| `log_num_comments_received` | log(1 + number of received comments) |
| `num_participants` | distinct non-author, non-bot commenters |
| `log_prior_pr_count` | log(1 + PRs by same author in same repo before focal PR) |
| `log_first_response_delay_hours` | log(1 + hours from PR creation to first response) |
| `is_newcomer` | 1 if no prior PR is observed before focal PR |
| `C(repo)` | repository fixed effects |

### Interpretation of newcomer
Because the observation window begins in July 2023, `is_newcomer` should be interpreted as:

> **new within the observation window**, not necessarily first-time contributor overall.

---

# 8. Analysis

## 8.1 Descriptive Statistics

The project first summarizes:

- merge and return rates
- communication variable distributions
- repository-level differences
- contributor history and discussion structure

## 8.2 Main Regression Models

All main models use logistic regression with HC3 robust standard errors.

### Merge model

```text
merged ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
       + log_num_comments_received + num_participants
       + log_prior_pr_count + log_first_response_delay_hours
       + is_newcomer + C(repo)
````

### Return models

For each `N` in `{30, 90, 180}`:

```text
returned_N ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
           + log_num_comments_received + num_participants
           + log_prior_pr_count + log_first_response_delay_hours
           + is_newcomer + C(repo)
```

## 8.3 Interaction Models

### Newcomer sensitivity

```text
returned_90 ~ max_toxicity_x100 * is_newcomer + ...
```

### Politeness moderation

```text
returned_90 ~ max_toxicity_x100 * mean_politeness + ...
```

## 8.4 Robustness Checks

The project also runs:

* binary toxicity models using `>= 0.05` and `>= 0.10`
* multicollinearity checks using VIF
* attempted author fixed-effects models

The author FE models failed due to singular matrices, likely because of sparse within-author variation and many dummy variables.

---

# 9. Key Findings

## 9.1 Merge Outcome (RQ1)

* **Sentiment** is the strongest communication predictor of merge.
* **Anger** is also positively associated with merge.
* **Politeness** is negatively associated with merge.
* **Max toxicity** has a small positive coefficient and is statistically significant, but it is not the main substantive result.
* Contributor history and discussion structure also matter.

### Interpretation

The merge models suggest that PR outcomes are linked not just to whether discussion is “nice” or “toxic,” but to broader patterns of review engagement and evaluative language.

---

## 9.2 Contributor Return (RQ2)

* **Prior experience** is by far the strongest predictor of return across all three horizons.
* **Max toxicity**, **sentiment**, and **politeness** are not significant in the main continuous return models.
* **Anger** remains positive, likely capturing engaged technical discussion rather than interpersonal hostility.

### Interpretation

Return appears to be driven much more by contributor history and embeddedness in the project than by the measured tone of any single PR discussion.

---

## 9.3 Newcomer Differences (RQ3)

* Experienced contributors return much more often than newcomers.
* However, the toxicity × newcomer interaction is **not significant**.

### Interpretation

The data do not support the claim that newcomers are disproportionately sensitive to toxic discussion in this sample.

---

## 9.4 Politeness Moderation (RQ4)

* The interaction between `max_toxicity_x100` and `mean_politeness` is significant.

### Interpretation

Politeness appears to change how isolated harsh language is associated with return, suggesting that tone is multidimensional and that harshness may be interpreted differently when the surrounding discussion remains polite.

---

## 9.5 Binary Toxicity Robustness

Binary toxicity results are mixed:

* some thresholds show a positive association with merge or return
* others do not

### Interpretation

This reinforces the conclusion that toxicity is both **rare** and **operationalization-sensitive** in these repositories.

---

# 10. What the Results Support

The results support the following claims:

* communication signals are associated with **merge outcomes**
* contributor return is strongly shaped by **prior experience**
* overt toxicity is too rare here to be a stable standalone explanation
* politeness and other affect signals may matter more than raw average toxicity

---

# 11. What the Results Do Not Support

The results do **not** support:

* a simple “negative tone drives contributors away” narrative
* strong causal claims about discussion tone
* a strong toxicity-specific effect on return across all operationalizations

---

# 12. Limitations

* **Observational design:** associations only
* **Return definition:** PR-opening only; other forms of participation are excluded
* **Window-bounded newcomer status:** contributors active before the lookback period may still appear new
* **Toxicity sparsity:** very few PRs contain notable toxicity
* **NLP calibration:** pre-trained models may misread technical criticism
* **Repository scope:** only three large English-language projects
* **Failed author FE:** contributor-level unobserved heterogeneity cannot be fully ruled out

---

# 13. Conclusion

The project’s strongest conclusion is not that “toxicity drives contributors away,” but rather:

> In these large, well-moderated open source repositories, communication signals are more informative for **pull request acceptance** than for **whether contributors return**. Contributor return is dominated by prior experience, while toxicity is too rare to serve as a stable standalone explanation.

This makes the project a useful case study in how open-source communication should be analyzed carefully, with attention to operationalization, sparsity, and contributor history.


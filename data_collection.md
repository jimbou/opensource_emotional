# 1. Starting point

The pipeline starts from two main raw files.

### `pr_comments.csv`

This file contains pull-request discussion comments collected from GitHub.

| repo           | pr_number | comment_type   | author      | created_at | body                            |
| -------------- | --------- | -------------- | ----------- | ---------- | ------------------------------- |
| vercel/next.js | 1245      | issue_comment  | maintainer1 | ...        | "please add tests"              |
| vercel/next.js | 1245      | review_comment | maintainer2 | ...        | "this breaks existing behavior" |
| vercel/next.js | 1245      | issue_comment  | author      | ...        | "I will fix it"                 |

### `pull_requests.csv`

This file contains pull-request metadata from a wider collection window.

| repo | pr_number | author | created_at | merged |
| ---- | --------- | ------ | ---------- | ------ |

The wide PR collection window is used to compute both:

* **contributor history before a focal PR**
* **contributor return after a focal PR**

---

# 2. Text preprocessing

Before scoring comments, the text is lightly cleaned.

The preprocessing used in the implementation includes:

1. removing empty comments
2. stripping whitespace
3. removing fenced code blocks
4. removing inline code spans
5. removing URLs
6. removing `@mentions` and `#references`

Example rule:

```python
if len(text_clean) < MIN_TEXT_LENGTH:
    skip
```

The goal is **not heavy NLP cleaning**.
The goal is simply to remove clearly non-linguistic noise while preserving the natural-language review content.

---

# 3. Deduplicate comments

Many GitHub comments repeat across PRs, such as:

```text
please add tests
thanks
lgtm
```

So the pipeline deduplicates on the cleaned text:

```python
unique_texts = cmts["text_clean"].unique().tolist()
```

The NLP models are then run only once per unique cleaned text, and the scores are broadcast back to all matching comment instances.

This reduces model calls substantially and makes the full pipeline feasible.

---

# 4. Compute comment-level NLP signals

For each cleaned comment text, the pipeline computes four signals.

## 4.1 Toxicity

Model:

```text
unitary/toxic-bert
```

Output:

```text
toxicity ∈ [0, 1]
```

This is the score for the `"toxic"` label.

---

## 4.2 Sentiment

Model:

```text
cardiffnlp/twitter-roberta-base-sentiment-latest
```

The model returns probabilities for:

```text
positive
neutral
negative
```

These are converted to a continuous score:

[
\text{sentiment} = P(\text{positive}) - P(\text{negative})
]

Range:

```text
[-1, 1]
```

---

## 4.3 Emotion

Model:

```text
j-hartmann/emotion-english-distilroberta-base
```

This model outputs several emotions.
The pipeline extracts:

```text
anger
```

as the main emotion signal of interest.

---

## 4.4 Politeness

Politeness is computed using a lexical heuristic based on markers such as:

```text
please
thanks
thank you
sorry
could you
would you
maybe
perhaps
i think
```

The score is normalized by comment length, using a logarithmic adjustment so long comments are not unfairly penalized.

---

# 5. Merge scores back to all comments

After scoring unique texts, the scores are merged back to the full comment table.

### `comments_scored.csv`

| repo | pr_number | author | body | toxicity | sentiment | anger | politeness |
| ---- | --------- | ------ | ---- | -------- | --------- | ----- | ---------- |

This file contains the comment-level NLP outputs for all scoreable comments.

---

# 6. Construct PR-level NLP features

The project’s unit of analysis is **one pull request**.

For each PR, the NLP signals are aggregated **only over received comments**, i.e. comments written by someone other than the PR author.

Filter:

```text
comment.author != pr_author
```

Let the received comment set be:

[
R = {r_1, r_2, \ldots, r_k}
]

The pipeline computes the following PR-level features:

### Mean toxicity

[
T_{\text{mean}} = \frac{1}{k}\sum tox(r_i)
]

### Max toxicity

[
T_{\text{max}} = \max tox(r_i)
]

### Mean sentiment

[
S_{\text{mean}} = \frac{1}{k}\sum sent(r_i)
]

### Mean anger

[
A_{\text{mean}} = \frac{1}{k}\sum anger(r_i)
]

### Mean politeness

[
P_{\text{mean}} = \frac{1}{k}\sum pol(r_i)
]

---

# 7. Final analysis dataset

The final dataset merges:

* structural PR features
* contributor history
* contributor return indicators
* PR-level NLP features

### Final dataset columns

| repo | pr_number | author | merged | num_comments_received | num_participants | first_response_delay_hours | prior_pr_count | is_newcomer | returned_30 | returned_90 | returned_180 | mean_toxicity | max_toxicity | mean_sentiment | mean_anger | mean_politeness |
| ---- | --------- | ------ | ------ | --------------------- | ---------------- | -------------------------- | -------------- | ----------- | ----------- | ----------- | ------------ | ------------- | ------------ | -------------- | ---------- | --------------- |

Each row = **one focal PR**.

---

# 8. Exploratory analysis

Before regression, the project examines the distributions of the main variables.

Examples include:

* histogram of `mean_sentiment`
* histogram of `max_toxicity`
* boxplots of toxicity by merge outcome
* boxplots of toxicity by return outcome
* newcomer vs experienced contributor comparisons

After later revisions, the most useful toxicity visualizations emphasize:

* **max toxicity**
* **rescaled max toxicity**
* **binary toxic-comment indicators**

rather than average toxicity alone.

---

# 9. Regression analysis

The final models use **max toxicity** rather than mean toxicity as the primary toxicity variable.

Because max toxicity is numerically very small, the analysis rescales it for interpretation:

[
\text{max_toxicity_x100} = 100 \times \text{max_toxicity}
]

This makes coefficients easier to interpret.

## PR merge probability

Main model:

```text
merged ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness
       + log_num_comments_received + num_participants
       + log_prior_pr_count + log_first_response_delay_hours
       + is_newcomer + C(repo)
```

## Contributor retention

For each horizon:

```text
returned_30  ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness + controls
returned_90  ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness + controls
returned_180 ~ max_toxicity_x100 + mean_sentiment + mean_anger + mean_politeness + controls
```

Controls include:

* `log_num_comments_received`
* `num_participants`
* `log_prior_pr_count`
* `log_first_response_delay_hours`
* `is_newcomer`
* `C(repo)`

---

# 10. Interaction analyses

## Newcomer sensitivity

Newcomer status is defined as:

```text
is_newcomer = 1 if prior_pr_count == 0
```

Interaction model:

```text
returned_90 ~ max_toxicity_x100 * is_newcomer + other predictors
```

This tests whether the association between toxicity and contributor return differs for newcomers.

## Politeness moderation

Interaction model:

```text
returned_90 ~ max_toxicity_x100 * mean_politeness + other predictors
```

This tests whether politeness changes the association between toxicity and retention.

---

# 11. Robustness checks

Because toxicity is sparse, the project also uses binary toxicity indicators:

```text
any_toxic_comment_005 = 1 if max_toxicity >= 0.05
any_toxic_comment_010 = 1 if max_toxicity >= 0.10
```

These provide alternative operationalizations of “toxicity present in the PR discussion.”

Additional robustness checks attempt author fixed-effects models:

```text
+ C(author)
```

to control for contributor-specific baseline differences, although these models may fail due to singularity or limited within-author variation.

---

# 12. Final dataset scale

The final dataset is larger than the initial rough estimate.

Approximate observed scale:

* **12k PR observations**
* **100k scored comments**
* **3 repositories**
* **2k+ unique PR authors**

This is large enough for meaningful regression analysis, while still being computationally manageable on a local machine.


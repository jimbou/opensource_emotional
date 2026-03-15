
# 1. Your starting point

You will have something like:

### `pr_comments.csv`

| repo    | pr_number | author      | created_at | body                            |
| ------- | --------- | ----------- | ---------- | ------------------------------- |
| next.js | 1245      | maintainer1 | ...        | "please add tests"              |
| next.js | 1245      | maintainer2 | ...        | "this breaks existing behavior" |
| next.js | 1245      | author      | ...        | "I will fix it"                 |

And:

### `pull_requests.csv`

| repo | pr_number | author | created_at | merged |
| ---- | --------- | ------ | ---------- | ------ |

---

# 2. Text preprocessing

Before running models, clean the comments.

Basic preprocessing is enough.

Steps:

1. remove empty comments
2. remove whitespace
3. optionally remove code blocks

Example rule:

```python
if len(text.strip()) < 10:
    skip
```

You **should not do heavy NLP cleaning**.
Transformer models prefer **raw text**.

---

# 3. Deduplicate comments (very important)

Many comments repeat:

```
"please add tests"
"thanks"
"lgtm"
```

So create a **unique comment set**.

Example:

```python
unique_comments = comments_df["body"].unique()
```

Then run sentiment models only once per unique comment.

This can reduce compute time **by ~5–10×**.

---

# 4. Run sentiment / toxicity models

For each comment text compute the following.

## 4.1 Toxicity

Model:

```
unitary/toxic-bert
```

Output:

```
toxicity score ∈ [0,1]
```

Example:

| comment                | toxicity |
| ---------------------- | -------- |
| "please add tests"     | 0.01     |
| "this code is garbage" | 0.82     |

Store this as:

```
tox_score
```

---

## 4.2 Sentiment

You want a **continuous sentiment score**.

Using the RoBERTa sentiment model:

Output probabilities:

```
P(positive)
P(neutral)
P(negative)
```

Convert to one value:

[
sentiment = P(positive) - P(negative)
]

Range:

```
[-1, 1]
```

Example:

| comment                        | sentiment |
| ------------------------------ | --------- |
| "thanks for this contribution" | 0.72      |
| "this implementation is wrong" | -0.45     |

---

## 4.3 Emotion

Emotion models output probabilities for:

```
anger
joy
sadness
fear
```

For your study, **anger is the most relevant**.

Example:

| comment                        | anger |
| ------------------------------ | ----- |
| "this patch breaks everything" | 0.61  |

---

## 4.4 Politeness

Use a **simple lexical heuristic**.

Example markers:

```
thanks
thank you
please
sorry
maybe
I think
could you
```

Example scoring rule:

```
politeness = (# politeness words) / comment length
```

Example:

| comment              | politeness |
| -------------------- | ---------- |
| "please add tests"   | 0.5        |
| "this code is wrong" | 0          |

---

# 5. Merge results back to comments

After scoring unique comments, attach the results back.

### New `comments_with_scores.csv`

| repo | pr_number | author | body | toxicity | sentiment | anger | politeness |
| ---- | --------- | ------ | ---- | -------- | --------- | ----- | ---------- |

---

# 6. Construct PR-level sentiment features

Now compute **aggregated metrics for each PR**.

But remember your design:

> only consider **comments by others**, not the PR author.

Filter:

```
comment.author != pr_author
```

Let the set of comments received by the author be:

[
R = {r_1, r_2, ..., r_k}
]

---

## Compute features

### Mean toxicity

[
T_{mean} = \frac{1}{k}\sum tox(r_i)
]

### Max toxicity

[
T_{max} = \max tox(r_i)
]

### Mean sentiment

[
S_{mean} = \frac{1}{k}\sum sent(r_i)
]

### Mean anger

[
A_{mean} = \frac{1}{k}\sum anger(r_i)
]

### Mean politeness

[
P_{mean} = \frac{1}{k}\sum pol(r_i)
]

---

# 7. Create the final dataset

Now attach these aggregated metrics to the PR table.

### Final dataset

| repo | pr_number | author | merged | mean_toxicity | max_toxicity | mean_sentiment | mean_anger | mean_politeness | participants | comments | returned_30 | returned_90 | returned_180 |
| ---- | --------- | ------ | ------ | ------------- | ------------ | -------------- | ---------- | --------------- | ------------ | -------- | ----------- | ----------- | ------------ |

Each row = **one PR episode**.

This is the dataset used for statistical analysis.

---

# 8. Exploratory analysis (before regression)

Before modeling, look at distributions.

Examples:

### Sentiment distribution

```
histogram(mean_sentiment)
```

### Toxicity distribution

```
histogram(mean_toxicity)
```

### Compare merged vs rejected

```
boxplot(mean_toxicity by merged)
```

### Compare returning vs leaving contributors

```
boxplot(mean_toxicity by returned_90)
```

This often reveals patterns immediately.

---

# 9. Regression analysis

Now use your models.

### PR merge probability

Logistic regression:

```
merged ~ mean_toxicity + mean_sentiment + politeness + participants
```

---

### Contributor retention

For each horizon:

```
returned_30  ~ sentiment + toxicity + controls
returned_90  ~ sentiment + toxicity + controls
returned_180 ~ sentiment + toxicity + controls
```

Controls could include:

```
participants
num_comments
prior_pr_count
repo
```

---

# 10. Optional but very interesting analysis

Test **newcomer sensitivity**.

Define:

```
is_newcomer = prior_pr_count == 0
```

Regression:

```
returned_90 ~ toxicity + is_newcomer + toxicity*is_newcomer
```

The interaction term tells you if negativity affects newcomers more.

---

# 11. Result visualization

Good figures:

1️⃣ Toxicity vs merge rate
2️⃣ Toxicity vs return probability
3️⃣ Sentiment distributions
4️⃣ Newcomer vs experienced effects

These will make your report much stronger.

---

# 12. Final dataset size expectation

After aggregation you should have roughly:

| repo         | PRs   |
| ------------ | ----- |
| next.js      | ~1500 |
| kubernetes   | ~3000 |
| scikit-learn | ~600  |

Final dataset:

```
≈ 4000–5000 PR episodes
```

This is **excellent for statistical analysis**.


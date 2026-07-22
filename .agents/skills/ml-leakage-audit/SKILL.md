---
name: ml-leakage-audit
description: Audit ML data and pipelines for target, temporal, identity, preprocessing, and train-test leakage before trusting model metrics.
---

# Audit
1. Target proxies and post-outcome features.
2. Future information in temporal problems.
3. Duplicate or related entities across splits.
4. Preprocessing fitted on full data.
5. Feature selection performed using test data.
6. Hyperparameter tuning against the test set.
7. Synthetic-generation rules leaking labels.

Report each suspected leak with evidence and likely metric inflation mechanism.

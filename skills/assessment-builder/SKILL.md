---
name: assessment-builder
description: >-
  Create Bloom's-Taxonomy aligned formative MCQs, scenario checks, mastery thresholds,
  and 3-tier grading rubrics (Emerging / Proficient / Exemplary) grounded strictly in course material.
---

# Assessment & Rubric Builder Protocol

1. Invoke `generate_assessment` with target `bloom_levels` and `num_questions`.
2. Verify every distractor is plausible yet clearly incorrect based on source material.
3. Include a concise rationale (`explanation`) explaining *why* the correct choice aligns with the Bloom level.
4. Require an `80%` mastery threshold for badge issuance and offer targeted remediation for missed objectives.

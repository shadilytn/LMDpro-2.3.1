---
name: elearning-designer
description: >-
  Authoritative workflows to generate academic-grade courses, evaluations,
  quizzes, interactive Mermaid diagrams, and dynamic explainer scripts from raw text/markdown.
  Use when designing or refactoring eLearning content for LMDpro.
---

# Academic-Grade Learning Assets Production Protocol

When invoked to assemble or analyze courses, curricula, or assessments:

1. Start with `analyze_source_material` to measure word count, academic tier (Levels 1–5), Arabic RTL support, key concepts, and Bloom's Taxonomy verb alignment.
2. Map every learning objective explicitly to a Bloom's level (`Remember`, `Understand`, `Apply`, `Analyze`, `Evaluate`, `Create`).
3. Ensure every quiz question and 3-tier rubric criterion maps back to a stated syllabus objective (Coursera / edX mastery standard, 80% threshold).
4. Emit learning-path, concept-map, and sequence diagrams using Mermaid syntax wrappers via `generate_explainer_diagram`.
5. Run `agentic_automate` for end-to-end course packages including the automated QA Bloom audit.

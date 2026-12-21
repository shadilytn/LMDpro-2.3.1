/**
 * Shared Academic Tier, Benchmark Standards & skills.sh Registry for LMDpro.
 *
 * Pedagogical references:
 * - coursera.org: Specializations, peer/rubric grading, portfolio capstones
 * - edx.org: Modular units, MicroMasters progression, mastery-gated checks
 * - learn.microsoft.com: Role-based learning paths, XP, trophies/badges, guided labs
 * - skills.google: Skill badges, hands-on verification, competency graphs
 */

export interface AcademicTierSpec {
  tier: number;
  label: string;
  xpReward: number;
  badgeTitle: string;
  masteryThresholdPercent: number;
  typicalDurationHours: number;
}

export const ACADEMIC_TIERS: AcademicTierSpec[] = [
  {
    tier: 1,
    label: "Level 1 — Core Foundation",
    xpReward: 150,
    badgeTitle: "Foundation Explorer",
    masteryThresholdPercent: 75,
    typicalDurationHours: 4,
  },
  {
    tier: 2,
    label: "Level 2 — Applied Practice",
    xpReward: 250,
    badgeTitle: "Applied Practitioner",
    masteryThresholdPercent: 80,
    typicalDurationHours: 6,
  },
  {
    tier: 3,
    label: "Level 3 — Domain Specialization",
    xpReward: 400,
    badgeTitle: "Track Specialist",
    masteryThresholdPercent: 80,
    typicalDurationHours: 10,
  },
  {
    tier: 4,
    label: "Level 4 — Senior & Advanced",
    xpReward: 600,
    badgeTitle: "Advanced Architect",
    masteryThresholdPercent: 85,
    typicalDurationHours: 14,
  },
  {
    tier: 5,
    label: "Level 5 — Executive Capstone",
    xpReward: 850,
    badgeTitle: "Executive Strategist",
    masteryThresholdPercent: 85,
    typicalDurationHours: 18,
  },
];

export const BENCHMARK_PLATFORMS = [
  {
    id: "coursera",
    name: "Coursera",
    url: "https://www.coursera.org",
    adoptedPatterns: ["Specialization Tracks", "Graded Rubrics", "Capstone Projects", "Career Certificates"],
  },
  {
    id: "edx",
    name: "edX",
    url: "https://www.edx.org",
    adoptedPatterns: ["Modular Units", "MicroMasters Progression", "Mastery-Gated Assessments", "Verified Audit Trails"],
  },
  {
    id: "microsoft_learn",
    name: "Microsoft Learn",
    url: "https://learn.microsoft.com",
    adoptedPatterns: ["Role-Based Learning Paths", "XP & Trophies", "Guided Step-by-Step Labs", "Interactive Knowledge Checks"],
  },
  {
    id: "google_skills",
    name: "Google Cloud Skills Boost",
    url: "https://www.skills.google",
    adoptedPatterns: ["Skill Badges", "Hands-On Lab Verification", "Competency Graphs", "Cloud/AI Readiness Tracks"],
  },
];

export const LMDPRO_SKILLS_REGISTRY = [
  {
    name: "elearning-designer",
    description: "Generate academic-grade courses, Bloom-aligned evaluations, Mermaid diagrams, and explainers.",
    installCommand: "npx skills add shadilytn/lmdpro-elearning-mcp --skill elearning-designer",
  },
  {
    name: "curriculum-architect",
    description: "Structure Levels 1–5 tiered curricula with prerequisites, XP, badges, labs, and capstones.",
    installCommand: "npx skills add shadilytn/lmdpro-elearning-mcp --skill curriculum-architect",
  },
  {
    name: "assessment-builder",
    description: "Build Bloom's-Taxonomy mapped MCQs, scenario checks, mastery thresholds, and 3-tier rubrics.",
    installCommand: "npx skills add shadilytn/lmdpro-elearning-mcp --skill assessment-builder",
  },
  {
    name: "agentic-tutor-automation",
    description: "Orchestrate free multi-provider agentic AI APIs (Groq, Gemini, OpenRouter, Cloudflare, Ollama).",
    installCommand: "npx skills add shadilytn/lmdpro-elearning-mcp --skill agentic-tutor-automation",
  },
  {
    name: "odoo-elearning-sync",
    description: "Sync tiered academic modules, metadata, and Arabic RTL content to Odoo 19 Website Slides.",
    installCommand: "npx skills add shadilytn/lmdpro-elearning-mcp --skill odoo-elearning-sync",
  },
];

export function buildDeterministicCoursePackage(topic: string, major: string = "AI & Data Science") {
  const cleanTopic = topic.trim() || "Applied AI & Leadership";
  const modules = ACADEMIC_TIERS.map((t) => ({
    tier: t.tier,
    levelLabel: t.label,
    title: `${t.label.split("—")[1].trim()}: ${cleanTopic}`,
    xpReward: t.xpReward,
    badgeTitle: t.badgeTitle,
    estimatedHours: t.typicalDurationHours,
    masteryThresholdPercent: t.masteryThresholdPercent,
    assessmentType: t.tier <= 2 ? "Knowledge Check MCQ" : "Scenario Rubric & Lab Deliverable",
  }));

  const mermaid = [
    "flowchart TD",
    `    START(["${cleanTopic.replace(/["[\]]/g, "")}"])`,
    "    START --> L1[\"Level 1: Core Foundation\"]",
    "    L1 --> L2[\"Level 2: Applied Practice\"]",
    "    L2 --> L3[\"Level 3: Domain Specialization\"]",
    "    L3 --> L4[\"Level 4: Senior & Advanced\"]",
    "    L4 --> L5[\"Level 5: Executive Capstone\"]",
    "    L5 --> BADGE([\"LMDpro Verified Credential\"])",
  ].join("\n");

  return {
    status: "success",
    generationMode: "deterministic_fallback",
    title: `${cleanTopic} — Tiered Learning Track`,
    major,
    totalXp: ACADEMIC_TIERS.reduce((acc, t) => acc + t.xpReward, 0),
    totalEstimatedHours: ACADEMIC_TIERS.reduce((acc, t) => acc + t.typicalDurationHours, 0),
    modules,
    mermaidDiagram: mermaid,
    alignedPlatforms: BENCHMARK_PLATFORMS.map((p) => p.name),
  };
}

export interface OpenLmsPlatform {
  id: string;
  name: string;
  url: string;
  license: string;
  category: string;
  standards: string[];
  strengths: string;
}

export const OPEN_LMS_ECOSYSTEM: OpenLmsPlatform[] = [
  { id: "moodle", name: "Moodle", url: "https://moodle.org/", license: "GPLv3", category: "Open-Source LMS", standards: ["SCORM", "LTI 1.3", "xAPI", "H5P", "QTI"], strengths: "Plugin ecosystem, competencies, quizzes, global university adoption." },
  { id: "chamilo", name: "Chamilo", url: "https://chamilo.org/", license: "GPLv3", category: "Open-Source LMS", standards: ["SCORM", "LTI", "AIC"], strengths: "Lightweight UX, rapid course authoring, multilingual/RTL support." },
  { id: "openedx", name: "Open edX", url: "https://openedx.org/", license: "AGPLv3", category: "MOOC / Higher Ed LMS", standards: ["LTI", "xAPI", "SCORM", "OLX"], strengths: "Modular XBlocks, MicroMasters scale, analytics, verified certificates." },
  { id: "totara", name: "Totara Learn", url: "https://www.totara.com/", license: "Open Core / GPL", category: "Enterprise LMS / LXP", standards: ["SCORM", "xAPI", "LTI", "cmi5"], strengths: "Org hierarchies, compliance programs, adaptive talent workflows." },
  { id: "canvas", name: "Canvas LMS", url: "https://www.instructure.com/canvas", license: "AGPLv3", category: "Higher Ed / K-12 LMS", standards: ["LTI 1.3", "QTI", "SCORM", "Common Cartridge"], strengths: "SpeedGrader, outcomes rubrics, REST API, developer extensibility." },
  { id: "forma", name: "Forma LMS", url: "https://www.formalms.org/", license: "GPLv2", category: "Corporate Open-Source LMS", standards: ["SCORM", "AIC"], strengths: "Corporate training catalogs, multi-tenant org charts, certification rules." },
  { id: "effectus", name: "Effectus", url: "https://www.effectus.co/", license: "Commercial / Open Data", category: "Corporate Learning", standards: ["SCORM", "xAPI"], strengths: "Structured corporate onboarding and skills competency mapping." },
  { id: "ilias", name: "ILIAS", url: "https://www.ilias.de/", license: "GPLv3", category: "Open-Source LMS", standards: ["SCORM", "LTI", "QTI", "cmi5"], strengths: "Fine-grained RBAC, adaptive assessments, European university governance." },
  { id: "openolat", name: "OpenOLAT", url: "https://www.openolat.com/", license: "Apache 2.0", category: "Open-Source LMS", standards: ["SCORM", "LTI 1.3", "QTI 2.1"], strengths: "Flexible course editor, e-assessments, portfolio workflows." },
  { id: "opigno", name: "Opigno", url: "https://www.opigno.org/", license: "GPLv2 (Drupal)", category: "Open-Source LMS", standards: ["SCORM", "xAPI", "H5P"], strengths: "Learning paths, Drupal CMS integration, adaptive branching rules." },
  { id: "dotlrn", name: ".LRN", url: "https://dotlrn.org/", license: "GPLv2", category: "Academic Community LMS", standards: ["SCORM", "IMS LD"], strengths: "Collaborative research portals, academic communities, modular packages." },
  { id: "atutor", name: "ATutor", url: "https://atutor.github.io/", license: "GPL", category: "Accessibility-First LMS", standards: ["SCORM", "IMS CP", "WCAG"], strengths: "WCAG accessibility leadership, lightweight social learning." },
  { id: "edu_sharing", name: "Edu-Sharing", url: "https://edu-sharing.com/", license: "GPLv3", category: "OER Repository & LMS Bridge", standards: ["LTI", "LOM", "OAI-PMH"], strengths: "Open Educational Resources (OER) federation, metadata indexing, cross-LMS sharing." },
  { id: "latitude", name: "LatitudeLearning", url: "https://www.latitudelearning.com/", license: "Open API / Enterprise", category: "Partner Training LMS", standards: ["SCORM", "xAPI", "AICC"], strengths: "Extended enterprise partner certification and role-based catalogs." },
  { id: "efront", name: "eFront", url: "https://www.efrontlearning.com/", license: "Enterprise / Open Heritage", category: "Enterprise LMS", standards: ["SCORM", "xAPI", "CMI5"], strengths: "Enterprise portals, skills gap analytics, gamification, custom reporting." },
  { id: "nexuscomply", name: "NexusComply", url: "https://www.nexuscomply.com/", license: "Enterprise Compliance", category: "Compliance Learning", standards: ["SCORM", "Audit Logs"], strengths: "Regulatory compliance tracking, policy attestations, audit readiness." },
  { id: "solutionolat", name: "SolutionOLAT", url: "https://www.openolat.com/", license: "Apache 2.0 Heritage", category: "Hosted OLAT Variant", standards: ["SCORM", "LTI", "QTI"], strengths: "Managed OpenOLAT hosting, exam delivery, institutional SSO." },
  { id: "opentute", name: "Opentute", url: "https://www.opentute.com/", license: "Open API / SaaS", category: "Social Learning Platform", standards: ["xAPI", "LTI", "REST"], strengths: "Social cohort learning, peer coaching, challenge-based assessments." },
  { id: "percolate", name: "Percolate", url: "https://www.percolate.com/", license: "Enterprise Content Ops", category: "Knowledge & Marketing Ops", standards: ["REST", "Brand Governance"], strengths: "Structured content taxonomy, editorial workflows, multi-channel publishing." },
  { id: "sakai", name: "Sakai", url: "https://www.sakailms.org/", license: "ECL 2.0", category: "Open-Source Academic LMS", standards: ["LTI 1.3", "SCORM", "QTI", "Common Cartridge"], strengths: "Community-driven higher education LMS, gradebook, research collaboration." },
];

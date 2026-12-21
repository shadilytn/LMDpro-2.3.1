---
name: odoo-elearning-sync
description: >-
  Connect to Odoo 19+ Website Slides via JSON-2 bearer API to audit catalogs, sync tiered modules,
  preserve Arabic RTL styling, and update course metadata cleanly.
---

# Odoo 19 eLearning Sync Protocol

1. Confirm `ODOO_URL` and `ODOO_API_KEY` are set in the environment (`provider_status`).
2. Always back up existing `slide.channel` and `slide.slide` records before bulk updates.
3. Use `odoo_list_courses` to inspect published courses, `total_slides`, `total_time`, and URL slugs.
4. Wrap article HTML cleanly with `lmdpro-academic-module` Bootstrap 5 layout and `dir="rtl"` for Arabic modules.
5. Verify every updated live page returns HTTP 200 after publishing.

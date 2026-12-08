# Dentaneer Launch Preparation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete confirmed clinic content, service detail pages, editable content and launch configuration while retaining the live Google Site.

**Architecture:** Preserve the approved static renderer and add a validated content model. Keep changes in a feature branch under a separate site directory in the existing GitHub repository. Select CMS storage/authentication from the owner's answer before implementing its dependent backend.

**Tech Stack:** Existing HTML/CSS/JavaScript, Python, BeautifulSoup and Git; CMS backend follows the owner-selected access model.

**Spec:** ../specs/2026-12-08-launch-preparation-design.md

## Global Constraints

- Confirmed data must match the spec verbatim. Do not invent a postal code, clinician credentials, prices, reviews or eligibility.
- Keep draft clinical content labeled and noindex until review and release approval.
- Do not modify the old React app, production DNS or the existing live site.

## Review Focus

- Mobile phone/LINE/Facebook controls: verify at 360 and 390 px.
- Weekday/weekend hours: assert visible HTML and JSON-LD values.
- Unknown doctor information: preserve draft state; test production exclusion.
- Admin authorization, cross-origin writes and HTML injection: test before server code.
- Unknown legacy URLs: true 404, with explicit redirects only for known old URLs.

## Task 1: Confirmed content and deterministic renderer

Files: content/site.json, templates/index.html, tools/build-site.py, tests/test_site_build.py.

- [x] Write tests for confirmed data, matching schema and preview noindex; run and observe missing-feature failures.
- [x] Extract the current homepage into an unchanged source template; implement build into a supplied output directory.
- [x] Render location/hours/phone and the confirmed dentist; retain unconfirmed fields as draft-only.
- [x] Run the content/build tests; tasks 1 and 2 share the builder and are committed together.

## Task 2: Service pages and SEO/migration artifacts

Files: content/services.json, tools/build-site.py, dist/services/*, dist/robots.txt, dist/sitemap.xml, dist/_redirects.

- [x] Write route, canonical, draft gating and redirect tests; verify failure first.
- [x] Add five sourced educational service drafts with review status and native contact links.
- [x] Generate consistent metadata and migration artifacts. Require explicit release approval for indexable output.
- [x] Run the suite; check browser navigation and responsive pages; commit with task 1.

## Task 3: Content editor

- [ ] Resolve the owner's answer about local versus online editing; record the chosen storage/authentication model.
- [ ] Write real persistence, validation and authorization tests, including CSRF and HTML injection.
- [ ] Implement the smallest editor that can save clinic, clinician, service, article and FAQ content without losing review state.
- [ ] Verify reload/persistence, rejected unauthorized writes and mobile usability; commit.

## Task 4: Repository and preview preparation

- [x] Copy only necessary website sources and tests into repository/site; exclude generated output from Git, QA, downloaded references and secrets. CI creates the build artifact.
- [x] Run build, test and a fresh independent review. Fix important findings with regression coverage.
- [x] Push the feature branch and create draft PR #1. Build-only GitHub preview artifact passes CI; optional Netlify settings are documented, with hosting connection still pending.
- [ ] Report completed work, remaining approvals and any external setup requirement. Do not merge or change DNS.

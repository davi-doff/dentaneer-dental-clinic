# Launch preparation ledger

## Scope

Existing repository: davi-doff/dentaneer-dental-clinic. Work is isolated on `codex/dentaneer-launch-prep` in a separate clone. The older root React app is unchanged. No DNS change, cancellation, hosting connection or website publication.

## Tasks 1 and 2 — implemented and verified

Created stable template/static sources and a staged builder. Entered exact owner-confirmed address, hours, phone, map and dentist qualification. Visible hours and JSON-LD share the same source. Initial tests failed for missing content/builder, then passed. A Windows test encoding issue was fixed by explicitly reading UTF-8.

Created five original educational drafts with ADA/AAO reference links; no clinic-specific availability, prices, fixed timing or outcomes. Added article hub, metadata, robots/sitemap, redirects and a true-404 server. The HTTP test failed for a missing server then passed. A release-fixture test failed on unconfirmed profiles; approved production output now excludes unknown profiles and empty reviews. Real content remains unapproved.

Ten Python tests pass after the independent review fixes below. Edge checks pass at 1440/768/390/360 px for the homepage and 1440/390/360 px for all services, with no JavaScript errors or horizontal overflow. Three article dialogs/reading pages and ten FAQ answers pass. Eight profile dialogs retain portrait mapping. Added a third mobile contact action, updated the old two-link check and verified one-row layout. Screenshots were visually inspected.

## Task 3 — awaiting access-model choice

Asked the owner whether the CMS should work from any computer/mobile through the web, or only this computer. No answer has arrived. Do not choose the dependent storage/authentication backend or claim a browser CMS exists. Editable JSON does not fulfill this deliverable.

## Task 4 — in progress

Copied only website sources, 19 used images (2.96 MB), tests and documents into `repository/site`. Private QA, Drive downloads and unused assets are excluded. Prepared build-only CI and optional Netlify preview configuration. Git and token checks found no new secret files; the old root app is unchanged. Keep actual production approval false. Push/draft PR follows final checks.

## Independent review and regression proof

The fresh read-only reviewer found two Important validation issues: article slugs could escape staging and truthy strings/invalid dates could pass approval gates. Reproduced both with failing tests in disposable fixtures, then added shared article-route validation, path containment, strict JSON boolean approval and real calendar-date/nonblank-reviewer checks. The complete ten-test suite passes. No clinical-review, CMS-completion or hosting/DNS claims were inferred from that review. Those three excluded areas remain explicit launch prerequisites; visual fidelity is covered by the separate browser inspection.

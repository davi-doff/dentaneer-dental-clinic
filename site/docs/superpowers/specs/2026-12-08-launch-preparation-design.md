# Dentaneer launch preparation

The owner approved continuing implementation on 8 December 2026 ("ทำเลย"). Keep the existing cream/green design, small circular portraits and current local preview. Do not switch DNS or deploy over the live Google Site without the final owner approval.

## Confirmed content

- Address: 16/5-6 หมู่ 2 ตำบลต้นเปา อำเภอสันกำแพง จังหวัดเชียงใหม่. No postal code supplied.
- Open every day: Monday–Friday 12:00–20:00; Saturday–Sunday 09:00–18:00.
- Telephone: 061-6245053. Maps: https://maps.app.goo.gl/ErVh54UezWfu4Br77.
- Dentist: อนุธิดา ฝั้นสาย. Qualification: ทันตแพทย์วุฒิบัตรสาขาทันตกรรมทั่วไปขั้นสูง.
- LINE/Facebook remain the previously confirmed links.
- Other dentists' names, education and schedules remain unconfirmed.
- The owner's agreement to clinical review does not identify an actual clinical reviewer. Preserve the review state of medical articles/FAQ until explicitly reviewed.

## Approaches and decision

Retain the existing static HTML/CSS and Python content renderer for public pages. This preserves the approved design and allows useful HTML without JavaScript. Replacing the project with the unrelated Vite app in the discovered GitHub repository would discard approved work; retain that app unchanged and put the new website in a separate directory on a feature branch.

A local editor is simplest but only works on this computer. An online editor requires authenticated writes and durable storage. The owner was asked which access model they need; do not claim a remote CMS exists until that choice and its storage/authentication are implemented and verified.

## Deliverables

1. Confirmed clinic/contact and dentist content, generated from editable source data.
2. Five educational service detail pages matching the existing five topics. General medical text is a reviewable draft, not a claim of availability or fixed treatment outcome.
3. Production metadata, verified Dentist/Person JSON-LD, robots/sitemap generation and redirects for legacy paths. Preview stays noindex. A production build requires an explicit release approval setting.
4. Persistent content editing with server-side authorization, validation, draft/review state and error feedback, following the selected access model.
5. Tests and a reviewable feature branch in the already discovered owner repository, davi-doff/dentaneer-dental-clinic. Preserve existing root files and do not upload QA/downloads/private source material.

## Review focus

- Mobile layout and contact links still work after adding phone/location information.
- Visible contact hours and structured data agree, including both weekend days.
- Unconfirmed or clinical draft content is never silently presented as verified.
- Editor writes cannot be made anonymously or from another origin; text is escaped, not executed.
- Legacy redirects preserve query strings and do not turn unrelated missing paths into successful pages.

## Publication boundary

No production DNS changes, domain removal, payment, new paid service or live replacement. A preview deployment is separate from approval to replace the existing domain. Keep all production publication actions reviewable first.

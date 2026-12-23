# Dentaneer website preparation

The approved green/cream website is in this directory, separate from the older React app at the repository root. The owner approved replacing Google Sites on 8 December 2026. The public release is live at https://www.dentaneerclinic.com on ChatGPT Sites (Cloudflare runtime).

## Run and edit

Requires Python 3.12 and `pip install -r requirements.txt`.

```powershell
python tools/build-site.py
python tools/serve-preview.py --port 4318
```

Open http://127.0.0.1:4318. This server binds only to this computer, applies explicit old-URL redirects and returns a real 404 for unknown pages.

Sources:

- `content/site.json`: owner-confirmed clinic, hours and dentist identity.
- `content/services.json`: five sourced service drafts.
- `content/editorial-drafts.json`: three full articles and ten FAQ answers.
- `content/reviews.json`: three short public Google Maps excerpts, with attribution and a dated rating/count snapshot.
- `content/live-site-audit.json`: current-site provenance, portrait matching and owner/source conflict resolution.
- `templates/index.html`: approved homepage design.
- `static/`: styles, interactions and used images.

Rebuild after editing. Editable JSON and the renderer work; a browser CMS is **not yet implemented**. Local versus online access awaits the owner's choice. The old React appointment admin does not edit this website.

## Owner-confirmed information — 8 December 2026

Address: 16/5-6 หมู่ 2 ตำบลต้นเปา อำเภอสันกำแพง จังหวัดเชียงใหม่.

Open daily: Monday–Friday 12:00–20:00; Saturday–Sunday 09:00–18:00.

Phone: 061-6245053. [Google Maps](https://maps.app.goo.gl/ErVh54UezWfu4Br77). [LINE @dentaneer](https://lin.ee/PQXEHQ5). [Facebook](https://www.facebook.com/DentaneerDC).

Dentist: อนุธิดา ฝั้นสาย — ทันตแพทย์วุฒิบัตรสาขาทันตกรรมทั่วไปขั้นสูง. Following the owner's instruction to use the live clinic site, all eight doctors now have the names, English names, qualifications and care fields listed there. Seven source portraits were matched byte-for-byte to the existing local assets; the owner-selected first portrait remains. DDS is retained as published; no universities, graduation dates or specialist board credentials were inferred for the other seven doctors. Appointment schedules were not listed, so the profiles direct visitors to ask the clinic.

The live homepage confirms the existing five service topics and six additional service groups. Availability is recorded separately from clinical approval: the educational service copy, articles and health FAQ still await actual clinical review. The earlier owner-confirmed contact details and advanced-general-dentistry credential remain authoritative; the old website's different LINE short link does not replace the owner's latest link.

## Review and release

The full local preview uses `noindex,nofollow` and draft medical labels. The separate public release excludes unreviewed clinical content and permits indexing. No invented testimonials, prices, eligibility or ratings. Noindex is not access control; keep the server on loopback. Any shared preview needs an access decision.

Reviews were checked directly on the owner-supplied Google Maps listing on 8 December 2026: 4.9/5 from 174 reviews. Three short excerpts are attributed to Softcrab, ArtNapat ArtNapat and สกุณา. They are explicitly labeled as selected excerpts, with source links. The rating/count are a manual snapshot dated on the page; there is no automatic review synchronization, Review schema or AggregateRating schema. Recheck the source before changing this data. No treatment, insurance or outcome claims from the longer reviews were copied into clinic facts.

Visible contacts and Dentist/Person JSON-LD use the same data. Canonicals target `https://www.dentaneerclinic.com` URLs. The builder creates social metadata, robots/sitemap, 404 and `_redirects` for `/home` and `/สาระนาร`.

The full clinical build (`python tools/build-site.py --mode production`) remains gated on identified, dated clinical review. Owner release approval is recorded, but medical review flags remain false. Never mark clinical flags just to pass a build.

For this release, run `python tools/prepare-launch.py --help` and build to a separate public output directory, then bundle that directory with `tools/bundle-worker.py`. These tools retain clinic facts, eight dentists, service names, three real review excerpts and two contact/booking FAQ answers. They exclude medical article drafts, health FAQ and educational service pages. Never deploy the full preview output directly.

## Automatic deployment

The public website comes from `site/` on `main`. Edit `content/`, `static/` or `templates/` here. Every main push runs the checks, builds the public files in an empty temporary directory and deploys them through the GitHub environment `dentaneer-live`. Pull requests only run checks and generate a preview. The older React app at the repository root is separate.

The GitHub environment restricts deployment to the main branch. Its secret `DENTANEER_DEPLOY_TOKEN` is used only by the upload step. Sites keeps only its SHA-256 digest in the secret `DENTANEER_DEPLOY_SHA256`. The Worker validates the upload, then replaces one R2 object atomically. The response header `X-Dentaneer-Revision` identifies the active Git commit. The workflow checks the public homepage, CSS and logo against the uploaded bytes. For rollback, revert the problematic commit on main. To retry a failed upload, run the workflow on the current main commit.

The native Sites project `appgprj_6b18222263ac81918e35d41b8f6f5120` serves HTTPS, legacy redirects and the deployment endpoint. The GitHub workflow publishes static output only. Changes to the Worker, deployment protocol or storage binding require a separate native Sites release from `D:/website/Dentaneer/hosting/dentaneer-clinic`. Preserve the `BUCKET` binding and the bundled public fallback. GoDaddy forwards the apex to www. No DNS changes are needed for site updates.

## Verify

```powershell
python -m unittest discover -s tests -v
node --test tests/test_worker.mjs tests/test_release.mjs
python tools/build-site.py
```

The release passed 14 Python tests and seven Node tests. Public browser checks covered 1280/900/768/360 px without overflow.

Local Edge checks also cover the homepage at 1440/768/390/360 px, all five services at 1440/390/360 px, three article dialogs/reading pages, ten FAQ answers, eight matching dentist dialogs, contacts and local asset links. Private QA/downloads are excluded from Git and deployment.

## Remaining work

- Choose local or online CMS; implement and verify persistent editing and access control.
- Actual clinical review and confirmed clinic-specific service details.
- Doctor schedules and any further educational detail only if the owner wants to display them; do not invent missing fields.
- Clinical drafts remain excluded from publication until approved.
- DNS before/after records and deployment identifiers are retained locally in `Dentaneer-Deployment.md`. The owner already removed the Google Sites custom-domain mapping, so restoring old DNS alone would not restore the former site.

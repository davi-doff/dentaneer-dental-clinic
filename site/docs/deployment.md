# Dentaneer deployment

The owner explicitly approved replacing the old website on 8 December 2026. The owner subsequently removed the Google Sites domain mapping. Repointing DNS alone to Google will therefore not restore the old site unless that mapping is added again.

## Current deployment

GitHub Actions builds the public site on main pushes and verifies the served revision, HTML, stylesheet and logo. The HTML check tolerates Cloudflare's per-request challenge script at the end of the document. See the site README for deployment and rollback instructions. The native Worker uses R2 binding `BUCKET` for the active public release and retains the bundled files as a fallback. The native version stays the same for static updates.

- Production URL: https://www.dentaneerclinic.com/
- Deployment environment: `dentaneer-live` (main branch only).
- Worker source: `50227e658daef22eddbc205474bb84122f6b3441`.
- Worker version: `appgprj_6b18222263ac81918e35d41b8f6f5120~appgver_ac3fec1efae481919961100cf9547379`.
- Worker deployment: `appgdep_6b2b79a423b481918a5065856f42b6b8`.

## Original launch

- Hosting: ChatGPT Sites (Cloudflare runtime).
- Public URL: https://dentaneer-clinic.honest-fairy-9542.chatgpt.site
- Project ID: appgprj_6b18222263ac81918e35d41b8f6f5120.
- Production source checkout: `D:/website/Dentaneer/hosting/dentaneer-clinic`.
- Source commit: `49890c155077c8660da70f3e4ff42047aad82374`.
- Version: `appgprj_6b18222263ac81918e35d41b8f6f5120~appgver_0463dd812680819196b7de63534dce4e`.
- Successful deployment: `appgdep_6b18283da9c48191bf49e833d792b021`.
- Audience: public, authorized by the owner's request to replace the public clinic website.

Use `tools/prepare-launch.py` for the current public release. This excludes unreviewed clinical FAQ, medical articles and educational service pages while retaining clinic facts, services, eight sourced doctors and three real review excerpts. The full local preview remains in `repository/site/dist` with drafts; never deploy that preview directory directly. Clinical review flags are unchanged. The generated public site passed 14 tests, independent review and browser overflow checks at 1280/900/768/360 px.

## Domain transition — active

Domain: `www.dentaneerclinic.com`. Custom domain ID: `appgdom_6b182402f6e48191a7da721797ec0b72`. Domain, SSL and provider status are active with no error.

Saved GoDaddy DNS records:

| Type | Name in GoDaddy | Value |
| --- | --- | --- |
| CNAME | www | custom-domains.chatgpt.site |
| TXT | _openai-site-verification.www | openai-site-verification=_AgJPqkrocYGSkyx21BLvQ4RbBmgWpzEamz3y-aYKew |
| TXT | _cf-custom-hostname.www | 2e57bb77-1822-444c-ac95-77010eea24c9 |

Before-change snapshot: `preview/qa/dns-before-launch-2026-12-08.json`. Authoritative DNS, 1.1.1.1 and 8.8.8.8 confirm the new WWW CNAME. The local network still caches the former Google answer; allow approximately one hour, sometimes longer, for caches. Apex has GoDaddy forwarding A records `15.197.225.128` and `3.33.251.168`; its current redirect is `https://dentaneerclinic.com/` to `http://www.dentaneerclinic.com`. Preserve unrelated mail/TXT/nameserver records.

The user opened the signed-in GoDaddy account in Chrome and explicitly authorized Computer Use. All three required records were saved through that UI and verified against authoritative `ns03.domaincontrol.com`. Other DNS/mail/nameserver records were preserved. Certificate activation is complete. The existing GoDaddy apex forwarding is preserved.

The first static publication did not honor `_redirects`; the current reviewed Worker ESM release fixes routing. Its 25 embedded public files match the prepared public output byte-for-byte. Fourteen Python tests and five Node routing tests passed, including independent review.

Post-release checks used fresh public DNS with the actual custom hostname and valid certificate verification (no TLS bypass): homepage 200, `/home?utm_source=launch` 301 to `https://www.dentaneerclinic.com/?utm_source=launch`, excluded `/services/orthodontics/` 404. Live HTML contains eight doctor profiles and three real review excerpts. The platform URL also serves the release; missing paths return true 404. Medical drafts and the unimplemented CMS remain separate follow-up work.

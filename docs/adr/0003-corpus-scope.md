# ADR-0003: Corpus scope (Track A first, two source shapes)

- Status: Proposed
- Phase: 1 — Data Platform Foundation
- Date: 2026-12-30
- Changes: none yet (to be opened per Phase 1 milestone)

## Context
The use case is a regulatory copilot over RBI / CERT-In circulars (Track A) and SEC 10-K filings (Track B). Two facts from planning shape scope:
- A scripted request to `rbi.org.in/robots.txt` returned an "Unauthorised Access" WAF page (checked 2026-12-30), so automated RBI download may not be possible or appropriate. CERT-In's `robots.txt` URL returned an ordinary HTML page, so it offers no machine-readable crawl policy.
- A connector abstraction designed against one source is a guess.

### Access probe (2026-12-30, honest User-Agent with contact details, no evasion)

| Target | Result |
|---|---|
| `rbi.org.in/robots.txt` | HTTP 418 / "Unauthorised Access" page |
| RBI Master Directions HTML page (`www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11566`) | HTTP 200, real HTML (~900 KB) |
| RBI PDF linked from that page (`rbidocs.rbi.org.in/.../MD18KYC...PDF`) | **HTTP 200, `text/html`**: a bot-defence challenge page (TSPD script), not a PDF |
| CERT-In Directions PDF (`www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf`) | HTTP 200, `application/pdf`, valid 8-page PDF (435 KB) |
| EDGAR `data.sec.gov/submissions/CIK0000320193.json` | HTTP 200, JSON |

Site terms read on 2026-12-30:
- **RBI** (`/Scripts/Disclaimer.aspx`, Copyright Policy): material may be reproduced *accurately and without modification*, with acknowledgement of RBI as the source; this does not cover material marked as third-party copyright; reproduction does not imply RBI endorsement.
- **CERT-In** (`s2cMainServlet?pageid=TERMSOFUSE`): a short terms page about external links and liability; it states no reuse licence either way.

Takeaways: RBI's PDFs are not scriptable (and a `200` with `text/html` is exactly the failure that `%PDF` sniffing and quarantine must catch); CERT-In PDFs and EDGAR are fetchable with an honest client. RBI listing pages are readable, so manifest research can use them manually.

## Decision
- **Track A first**: ~25 RBI and CERT-In documents, including superseded pairs, chosen by hand (P1.S1).
- **Two source shapes in Phase 1**: a **manual drop folder** (documents downloaded in a browser) and the **EDGAR API** (a real programmatic source). EDGAR is pulled forward from Track B only far enough to prove the connector port.
- **No access-control evasion.** We do not spoof a browser User-Agent or rotate addresses to get past blocking. Blocked sources go through the drop folder.
- **Provenance is recorded per document**: source URL, retrieval date, publisher, and a note on the site's terms.
- **Redistribution**: manifest and lockfile are committed; the PDFs are not.
- **EDGAR etiquette**: a declared User-Agent with contact details and a request rate below the published fair-access limit.

## Alternatives considered
- **RBI/CERT-In scraping with a browser-like client.** Rejected: circumvents an access control and is fragile.
- **Single source (drop folder only).** Rejected: no proof that the connector port generalises.
- **Mock enterprise server, SFTP or SharePoint emulation.** Deferred, not rejected: more learning value, more effort; the user chose drop folder and EDGAR for now.

## Consequences
- Easier: legitimate by construction, and two very different sources test the port.
- Harder: Track A ingestion is manual; the HTTP connector teaches less than hoped. Track B work arrives earlier than planned.
- Legal points here are risk orientation, not legal advice. Site terms for RBI and CERT-In still need to be read by a human and summarised in the manifest.

## Evidence to accept
- ~25 manifest rows with provenance and a terms note each.
- At least one superseded pair with `supersedes` populated.
- One EDGAR filing fetched through the same port as the drop folder.

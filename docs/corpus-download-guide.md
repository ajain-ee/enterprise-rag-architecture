# Corpus download guide (Track A seed set)

The raw PDFs are **not committed** (`*.pdf` is git-ignored; see ADR-0003 and ADR-0004). Anyone
setting up the project downloads the same 25 public documents and drops them into
`data/landing/`. The pipeline later ingests them through the drop-folder connector.

> Links, page counts and statuses were checked on **2026-12-30**. RBI revises and reorganises
> its directions, so a link may move and a document's status (active / superseded / withdrawn)
> may change. Confirm the status on each RBI page and record it in the manifest.

## 1. Create the folders

```bash
mkdir -p data/landing/rbi data/landing/certin
```

Expected result: **14 files in `data/landing/rbi/`** and **11 files in `data/landing/certin/`**.

## 2. Download rules

- **RBI: use a browser.** Open the *Page* link, click the PDF icon, and save the file. RBI's
  PDF host (`rbidocs.rbi.org.in`) answers scripted requests with HTTP 200 and an HTML
  bot-challenge page, not a PDF. We do not work around this (ADR-0003).
- **CERT-In: a browser is simplest.** The PDFs are also directly fetchable, but the drop folder
  is the same either way.
- **Keep the downloaded filenames.** Each document is identified by its hash later; the original
  name helps match files to the manifest. The *Expected file* column shows the name you should end up
  with (case may differ).
- Be polite: download once, do not loop or crawl.
- Terms (read 2026-12-30): RBI allows accurate, unmodified reproduction with acknowledgement of RBI
  as the source, excluding third-party material (`rbi.org.in/Scripts/Disclaimer.aspx`). CERT-In's
  terms of use state no reuse licence either way. This is orientation, not legal advice. Do not
  redistribute the PDFs.

## 3. RBI documents (14 files → `data/landing/rbi/`)

RBI PDF URLs below start with `https://rbidocs.rbi.org.in/rdocs/notification/PDFs/`.

| # | Document | Page (open in browser) | Expected file | Pages | Role |
|---|---|---|---|---|---|
| 1 | KYC Master Direction, 2016 (updated through Aug 2025) | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11566 | `MD18KYCF6E92C82E1E1419D87323E3869BC9F13.pdf` | 107 | Living document; parent of #9–#11 |
| 2 | Priority Sector Lending Master Direction, Sept 2020 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11959 | `MDPSL803EE903174E4C85AFA14C335A5B0909.pdf` | 43 | Older of a pair |
| 3 | Priority Sector Lending Directions, 2025 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12799 | `128MD66C4DDCB167C4DC9A5BD913570CB3D47.pdf` | 53 | Newer of a pair |
| 4 | Outsourcing of IT Services Master Direction, Apr 2023 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12486 | `102MDITSERVICES56B33FD530B1433187D75CB7C06C8F70.pdf` | 31 | Active standalone |
| 5 | IT Governance, Risk, Controls and Assurance Practices, Nov 2023 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12562 | `107MDITGOVERNANCE3303572008604C67AC25B84292D85567.pdf` | 26 | Newer of a pair with #8 |
| 6 | Digital Lending Guidelines, Sept 2022 | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12382&Mode=0 | `GUIDELINESDIGITALLENDINGD5C35A71D8124A0E92AEB940A7D25BB3.pdf` | 12 | Older of a pair with #14 |
| 7 | Master Circular: FCRA implementation, 1 July 2015 | https://www.rbi.org.in/Scripts/BS_ViewMasCirculardetails.aspx?id=9842 | `35FCRAC355520EC73644EC85A1F1A41F26EF66.pdf` | 12 | Old; probably withdrawn |
| 8 | Master Direction: IT Framework for the NBFC Sector, 8 June 2017 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10999 | `MD53E0706201769D6B56245D7457395560CFE72517E0C.pdf` | 22 | Older of a pair with #5 |
| 9 | KYC amendment circular, 14 Aug 2025 (RBI/2025-26/75) | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12893&Mode=0 | `75NTAB0DE83945B84839B97066E75CF26FF7.pdf` | 2 | Amends #1 |
| 10 | KYC amendment circular, 12 June 2025 (RBI/2025-26/51) | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12866&Mode=0 | `NT517A41C334FB0A42BC9D58A37DE3793F4E.pdf` | 3 | Amends #1 |
| 11 | KYC amendment circular, 6 Nov 2024 (RBI/2024-25/87) | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12746&Mode=0 | `NOTI87296ED881E788420F971BE7ACDD35EAFE.pdf` | 3 | Amends #1 |
| 12 | Cyber Security Framework in Banks, circular RBI/2015-16/418, 2 June 2016 | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=10435&Mode=0 | `NT41893F697BC1D57443BB76AFC7AB56272EB.pdf` | 33 | Active standalone (check status) |
| 13 | Master Circular: KYC / AML / CFT / PMLA, 1 July 2015 (RBI/2015-16/42) | https://www.rbi.org.in/Scripts/BS_ViewMasCirculardetails.aspx?id=9848 | `42AM69D4F812CC124178937DFD5CFD37FE7E.pdf` | 88 | Older of a pair with #1 |
| 14 | Reserve Bank of India (Digital Lending) Directions, 8 May 2025 (RBI/2025-26/36) | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12848&Mode=0 | `36NT8C402BE7C2A349E0BFFF3C526668CD7A.pdf` | 24 | Newer of a pair with #6 |

Direct PDF URLs, if the page's PDF link is hard to find (browser only; each is the *Expected file* name
without `.pdf`, uppercase `.PDF`, under the base above):

```
KYC 2016            MD18KYCF6E92C82E1E1419D87323E3869BC9F13.PDF
PSL 2020            MDPSL803EE903174E4C85AFA14C335A5B0909.PDF
PSL 2025            128MD66C4DDCB167C4DC9A5BD913570CB3D47.PDF
IT outsourcing      102MDITSERVICES56B33FD530B1433187D75CB7C06C8F70.PDF
IT governance       107MDITGOVERNANCE3303572008604C67AC25B84292D85567.PDF
Digital lending '22 GUIDELINESDIGITALLENDINGD5C35A71D8124A0E92AEB940A7D25BB3.PDF
FCRA MC 2015        35FCRAC355520EC73644EC85A1F1A41F26EF66.PDF
NBFC IT 2017        MD53E0706201769D6B56245D7457395560CFE72517E0C.PDF
KYC amend Aug 2025  75NTAB0DE83945B84839B97066E75CF26FF7.PDF
KYC amend Jun 2025  NT517A41C334FB0A42BC9D58A37DE3793F4E.PDF
KYC amend Nov 2024  NOTI87296ED881E788420F971BE7ACDD35EAFE.PDF
Cyber framework '16 NT41893F697BC1D57443BB76AFC7AB56272EB.PDF
KYC MC 2015         42AM69D4F812CC124178937DFD5CFD37FE7E.PDF
Digital lending '25 36NT8C402BE7C2A349E0BFFF3C526668CD7A.PDF
```

## 4. CERT-In documents (11 files → `data/landing/certin/`)

Base URL: `https://www.cert-in.org.in`. Listing pages for finding things yourself:
`/Directions70B.jsp`, `/guidelinesgovtentities.jsp`, `/s2cMainServlet?pageid=GUIDLNVIEW01`.

| # | Document | Path | Pages | Role |
|---|---|---|---|---|
| 1 | Directions under section 70B(6), 28 Apr 2022 | `/PDF/CERT-In_Directions_70B_28.04.2022.pdf` | 8 | Parent of #2 and #3 |
| 2 | FAQs on the Cyber Security Directions, May 2022 | `/PDF/FAQs_on_CyberSecurityDirections_May2022.pdf` | 28 | Explains #1 |
| 3 | Directions extension for MSMEs and validation, 27 Jun 2022 | `/PDF/CERT-In_directions_extension_MSMEs_and_validation_27.06.2022.pdf` | 4 | Amends #1 |
| 4 | Guidelines on Information Security Practices for Government Entities | `/PDF/guidelinesgovtentities.pdf` | 76 | Active standalone |
| 5 | AI Security Auditing Guidelines | `/PDF/AI_Security_Auditing_Guidelines.pdf` | 107 | Active standalone |
| 6 | Technical Guidelines on SBOM, QBOM, CBOM, AIBOM and HBOM v2.0 | `/PDF/TechnicalGuidelines-on-SBOM,QBOM&CBOM,AIBOM_and_HBOM_ver2.0.pdf` | 66 | Version 2.0; an earlier version may exist |
| 7 | 15 Elemental Cyber Defense Controls for MSMEs | `/PDF/Elemental_Cyber_Defense_Controls_for_MSME.pdf` | 11 | Active standalone |
| 8 | Cyber Security Guidelines for Smart City Infrastructure | `/PDF/Guidelines_for_Smart_City_Infrastructure.pdf` | 57 | Active standalone |
| 9 | Cyber Security Framework and Guidelines for Space | `/PDF/CyberSecurityFrameworkGuideline_for_space.pdf` | 51 | Active standalone |
| 10 | Blueprint for defending against AI-assisted exploitation | `/PDF/Blueprint_for_Defending_against_AI_Assisted_Exploitation.pdf` | 38 | Active standalone |
| 11 | RFC 2350 | `/PDF/RFC2350.pdf` | 8 | Short reference document |

## 5. Check your download

```bash
ls data/landing/rbi | wc -l      # expect 14
ls data/landing/certin | wc -l   # expect 11

# every file must start with %PDF (an HTML challenge page saved as .pdf will not)
for f in data/landing/rbi/*.pdf data/landing/certin/*.pdf; do
  [ "$(head -c 5 "$f")" = "%PDF-" ] || echo "NOT A PDF: $f"
done
```

If a file is flagged, delete it and download it again in a browser. Page counts in the tables should match
(a few may differ slightly if RBI republishes a file).

## 6. What the set is designed to exercise

| Pattern | Documents |
|---|---|
| Superseded pairs | PSL 2020 → 2025; NBFC IT 2017 → IT Governance 2023; KYC Master Circular 2015 → KYC Master Direction 2016; Digital Lending 2022 → 2025 |
| Amendments to a parent | KYC circulars (3) amend the KYC Master Direction; CERT-In MSME extension and FAQs relate to the 70B Directions |
| Living document (same ID, new bytes) | KYC Master Direction ("Updated as on…" stacked on page 1) |
| Old / possibly withdrawn | FCRA Master Circular 2015 |
| Bilingual headers (garbled Devanagari in text extraction) | Several RBI PDFs; relevant to the Phase 4 OCR / bilingual check |

## 7. Not included (yet)

- A draft document to mark `restricted`. RBI's draft listing pages load dynamically; pick one by hand from
  *Notifications → Draft Notifications/Guidelines* if you want a `restricted` example, or mark an existing document
  `restricted` in the manifest.
- EDGAR filings. They are fetched programmatically through the EDGAR connector (Phase 1), not downloaded by hand.

## Related

- `docs/adr/0003-corpus-scope.md` (access probe, site terms, scope)
- `docs/adr/0004-immutable-raw-and-registry.md`
- `docs/data-platform-scope.md`
- `PLAN.md` Phase 1

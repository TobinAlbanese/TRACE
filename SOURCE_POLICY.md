# Source Policy

This document defines what data the platform may collect, how it must be stored, and what is explicitly prohibited.

All contributors, analysts, and AI agents must follow these rules without exception.

---

## 1. What May Be Collected

Only **lawful public information** from approved sources:

| Category | Examples |
|----------|----------|
| Government publications | Official reports, legislation, court records, registries |
| Academic sources | Published journals, theses, institutional repositories |
| NGO and think tank reports | Publicly published research and policy papers |
| News reporting | Publicly accessible journalism |
| Public company data | Filings, registries, sanctions lists |
| Archived public web pages | Wayback Machine, public caches |
| Public GIS datasets | Open geographic data |
| Public messaging channels | Where terms of service and law permit |

Every collected item must be obtainable without authentication, payment, or circumvention of access controls.

Manual uploads are subject to the same rule. TRACE does not automatically validate legal rights, licensing, source terms, or publication status for uploaded files; the analyst is responsible for uploading only lawful public-source material.

---

## 2. What Must Never Be Collected

| Prohibited | Reason |
|------------|--------|
| Hacked or leaked data | Unlawful origin; violates platform ethics |
| Login-protected content | Unauthorized access |
| Paywalled content without license | Copyright and ToS violation |
| Private communications | Privacy violation; not public-source OSINT |
| CAPTCHA-protected scraping targets | Circumvention of access controls |
| Data obtained by deception | Social engineering, impersonation |
| Classified or restricted government material | Legal prohibition |
| Personal data beyond public record | GDPR, privacy law, ethical limits |
| Content violating robots.txt | Respect for site owner intent |
| Bulk personal data (doxxing enablers) | Platform must not facilitate harassment |

If the legality or ethics of a source is unclear, **do not collect it**. Ask a human analyst first.

---

## 3. Data Provenance Rules

Every document, entity, relationship, event, and AI-generated summary must link back to original source evidence.

### Required Provenance Fields

| Field | Description |
|-------|-------------|
| `source_url` | Original URL where the document was found |
| `collection_date` | When the platform archived the document |
| `publication_date` | When the source originally published it |
| `file_hash` | SHA-256 of the raw archived file |
| `archive_path` | Local path in `data/archive/raw/` |
| `extraction_method` | How the document entered the system (manual_upload, collector, import) |
| `source_id` | Reference to the `sources` table entry |

### Provenance Chain

```
Original Source (URL)
    → Raw Archive (file_hash + archive_path)
        → Processed Text (document_text)
            → Extracted Entities (entity_mentions → evidence_document_id)
                → Relationships (evidence_document_id)
                    → Analyst Notes (document_id or entity_id)
                        → AI Summaries (must cite document_ids)
```

No analytical output may exist without a traceable evidence chain.

Manual ingestion must preserve source context. At minimum, uploads should record the source, source URL when available, collection date, publication date when known, original filename, archive path, file hash, and extraction method.

Original archive files are evidence records. Do not reorganize them into topical folders, overwrite them, or delete them as part of ordinary workflows. The database stores topics, tags, regions, countries, notes, and source metadata; the archive stores preserved originals.

Automatic metadata and tag suggestions are descriptive aids only. They must not be treated as verified facts, entity extraction, relationship findings, or intelligence conclusions without analyst review.

---

## 4. Collection Limits

### Rate Limiting
- Respect server rate limits and `robots.txt`
- Default: no more than 1 request per second per domain
- Implement exponential backoff on errors

### Terms of Service
- Review and comply with each source's Terms of Service
- Document approved sources in the `sources` table with analyst notes
- Disable collection (`is_active = false`) if ToS changes

### Copyright
- Archive for research purposes under fair use / fair dealing where applicable
- Do not redistribute copyrighted content outside the local archive
- Attribute all sources in exports and reports

### Source Reliability
- Assign `reliability_score` (1–5) to every source
- Low-reliability sources may be archived but must be flagged in analysis
- Propaganda sources are valid research subjects but must not be treated as neutral evidence

### Deduplication
- File hash (SHA-256) prevents duplicate archiving
- URL normalization prevents duplicate web page collection
- Near-duplicate text detection (future) flags republished content

### Archive Manifests
- JSON manifests under `data/archive/metadata/` are local readability and backup aids
- PostgreSQL remains the source of truth for application queries
- Manifests must not be treated as permission to redistribute archived material

---

## 5. AI-Generated Content Rules

AI outputs (summaries, briefings, entity descriptions) must:

1. Cite specific `document_id` values for every factual claim
2. Be labeled as AI-generated drafts, not analyst assessments
3. Never state unsupported conclusions as fact
4. Include confidence levels and alternative explanations where appropriate
5. Be editable and overridable by the analyst

AI must never:
- Generate intelligence judgments presented as confirmed fact
- Fill in gaps with speculation without labeling it as hypothesis
- Access or reference data outside the approved archive

---

## 6. Analyst Responsibilities

- Verify source authenticity before adding to approved sources list
- Review AI-generated content before inclusion in any product
- Document intelligence gaps rather than filling them with speculation
- Mark confidence levels on all assessments
- Report any accidental collection of prohibited material immediately

---

## 7. Violations

If prohibited material enters the archive:

1. Do not process, index, or analyze it
2. Remove the raw file from `data/archive/raw/`
3. Delete associated database records
4. Log the incident in processing logs
5. Review and update source approval procedures

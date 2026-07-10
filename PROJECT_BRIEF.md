# TRACE Project Brief

## Executive Summary

TRACE is a **local-first Intelligence Research Platform** designed to collect, organize, archive, search, visualize, and analyze publicly available information in order to support long-term research, intelligence analysis, academic writing, and behavioral pattern identification.

The platform does not replace an analyst. It reduces time spent manually searching thousands of documents and allows the analyst to focus on developing hypotheses, identifying patterns, writing assessments, and producing evidence-backed intelligence products.

Rather than functioning as another news aggregator or OSINT search engine, the platform serves as a **persistent analytical memory** that continuously builds structured knowledge from public information over months and years.

Every document collected becomes part of a continuously expanding intelligence repository where people, organizations, locations, policies, and events are linked together through evidence-backed relationships.

The system supports research involving conflict, security studies, international relations, military organizations, geopolitical developments, public influence campaigns, and other topics where long-term pattern analysis is valuable.

---

## What the Platform Is

A local-first public-source intelligence research platform for:

- Collecting and archiving public information with full provenance
- Searching and organizing evidence across a research corpus
- Extracting and linking entities (people, organizations, events, locations)
- Building timelines and relationship graphs from documented evidence
- Assisting analysts with AI-generated briefing drafts
- Preserving analyst control over all conclusions

---

## What the Platform Is Not

- **Not a hacking tool** — no exploitation, credential theft, or unauthorized access
- **Not a surveillance tool** — no tracking of private individuals beyond public records
- **Not a private-data collector** — no hacked, leaked, or restricted material
- **Not a social media stalking tool** — no harassment-enabling workflows
- **Not an automated intelligence judgment system** — AI assists; analysts decide
- **Not a paywall/login bypass** — no circumvention of access controls, CAPTCHAs, or robots.txt violations

---

## Primary Objectives

The platform should:

1. Continuously collect publicly available information from approved sources
2. Archive every source with complete provenance
3. Extract entities including people, organizations, events, locations, companies, and policies
4. Build structured profiles for every entity
5. Build timelines across years of collected information
6. Build relationship networks between entities
7. Track historical changes over time
8. Detect behavioral and organizational trends supported by evidence
9. Assist the analyst through AI-generated summaries and briefing drafts
10. Preserve complete analyst control over all conclusions

---

## Project Philosophy

> **Collection is easy. Understanding is difficult.**

Most existing OSINT tools specialize in finding information. This project specializes in **organizing, connecting, and interpreting** information already collected.

The goal is to answer questions such as:

- What changed?
- When did it change?
- Why might it have changed?
- What evidence supports this observation?
- What evidence contradicts it?
- Which relationships appear consistently over time?
- What information is still missing?

---

## Design Principles

The platform should always be:

| Principle | Meaning |
|-----------|---------|
| Source-backed | Every claim links to evidence |
| Evidence-driven | Analysis follows documented facts |
| Explainable | Conclusions show their reasoning chain |
| Reproducible | Another analyst can verify the work |
| Modular | Components can be developed independently |
| Local-first | Data stays under analyst control |
| Expandable | New sources and processors plug in cleanly |
| Analyst-centric | Human judgment is final |

The system distinguishes between:

- **Facts** — directly documented in source material
- **Claims** — attributed statements from sources
- **Inferences** — analyst-derived conclusions from facts
- **Hypotheses** — testable explanations requiring more evidence
- **Analyst Assessments** — formal judgments with confidence levels

---

## Hybrid Philosophy

The project intentionally avoids rebuilding mature commercial software. It combines existing best-in-class tools with a custom analytical platform.

**Third-party tools handle:** collection utilities, search engines, graph databases, OCR, mapping, reference management, document storage.

**The custom platform handles:** behavioral analysis, historical inference, relationship discovery, intelligence products, daily briefings, analyst workflows, knowledge management.

---

## Software Stack

### Backend
FastAPI, SQLAlchemy, Celery, Redis, APScheduler

### Frontend
Next.js, React, TypeScript, Tailwind CSS

### Databases
- **PostgreSQL** — entities, documents, metadata, claims
- **Neo4j** — relationship graph
- **OpenSearch** — full-text document search
- **Qdrant** — vector embeddings for semantic search

### AI (local-first)
Ollama, Open WebUI, local embedding and summarization models

AI is limited to: search assistance, brief generation, behavioral analysis drafts, entity summaries. The analyst remains responsible for all judgments.

---

## End Goal

When searching any person, organization, event, or location, the analyst receives:

- Complete evidence archive
- Structured entity profile
- Historical timeline
- Geographic activity
- Relationship network
- Public statements
- Linked organizations and related events
- Source-backed behavioral observations
- Confidence assessments and intelligence gaps
- AI-generated briefing drafts
- Analyst workspace for producing final assessments

The platform does not make intelligence judgments. It provides the organized evidence, analytical context, and workflow necessary for a human analyst to produce transparent, defensible conclusions.

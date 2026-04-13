# RegTech Customer Support Platform POC

**Author:** Niveditha Cherukuri
**Role Target:** Customer Support Engineer — Suade Labs
**GitHub:** https://github.com/nivedithac01/suade-labs-support-poc

---

## Overview

This proof-of-concept demonstrates a Customer Support Engineer toolkit for a RegTech SaaS platform serving banks and financial institutions. It simulates real-world support workflows at a regulatory reporting company like Suade Labs, including:

- Regulatory report field validation (MiFID II, EMIR, COREP/FINREP)
- Customer ticket classification by compliance severity and regulatory deadline
- Platform health monitoring via API response checking
- Financial data reconciliation support tooling (identifying common reporting errors)
- Knowledge base for regulatory compliance FAQs

The POC is built entirely in Python, with a full pytest test suite covering all modules.

---

## Modules

### 1. `regulatory_validator.py`
Validates regulatory report fields against MiFID II, EMIR, COREP, and FINREP schemas. Checks:
- Required field presence
- Data type correctness
- Value range validation
- LEI format validation
- ISIN format validation
- Regulatory deadline proximity warnings

### 2. `ticket_classifier.py`
Classifies incoming customer support tickets by:
- Severity (Critical, High, Medium, Low)
- Regulatory deadline urgency
- Category (data quality, platform access, report submission, API error, general)
- SLA assignment based on regulatory impact

### 3. `platform_health_monitor.py`
Monitors RegTech platform health by:
- Checking API endpoint response times
- Validating authentication token status
- Detecting service degradation
- Generating health status reports

### 4. `data_reconciliation.py`
Supports financial data reconciliation by:
- Identifying common reporting errors (value mismatches, missing fields, duplicate entries)
- Comparing submitted vs expected report totals
- Flagging regulatory threshold breaches
- Producing reconciliation summary reports

### 5. `knowledge_base.py`
Regulatory compliance FAQ knowledge base:
- Searchable by keyword or regulatory framework
- Returns relevant articles and resolution steps
- Tracks common error patterns for support team reference

---

## Tech Stack

- Python 3.10+
- `pytest` for testing
- `pandas` for data manipulation
- `requests` for API health checks
- `re` for regulatory format validation (LEI, ISIN)

---

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

---

## Project Structure

```
POC_Project/
├── README.md
├── requirements.txt
├── regulatory_validator.py
├── ticket_classifier.py
├── platform_health_monitor.py
├── data_reconciliation.py
├── knowledge_base.py
└── tests/
    ├── test_regulatory_validator.py
    ├── test_ticket_classifier.py
    ├── test_platform_health_monitor.py
    ├── test_data_reconciliation.py
    └── test_knowledge_base.py
```

---

## Relevance to Suade Labs

Suade Labs builds regulatory reporting software for banks and financial institutions. This POC demonstrates:

1. **Domain knowledge** — understanding of MiFID II, EMIR, COREP/FINREP regulatory frameworks
2. **Python scripting for support** — automation tools a Customer Support Engineer would build to diagnose and triage platform issues
3. **Client-first thinking** — ticket severity classification aligned to regulatory deadline urgency
4. **Data reconciliation** — identifying the root causes of common financial report submission errors
5. **Knowledge management** — structured FAQ system reducing repeat escalations

---

*Built as part of a Customer Support Engineer application to Suade Labs, April 2026.*

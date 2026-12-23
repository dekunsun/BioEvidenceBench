# OpenReview form text (AIMS 2027)

Paste each block into the matching field. The paper is `paper/aims2027_paper.pdf` (COLM template,
preprint mode, single blind). Submission is done by the author.

## Title

```
Compasses Are Not Certificates: Auditing Proxy Metrics in Scientific AI Pipelines
```

## Keywords

```
AI measurement science, validity, proxy metrics, correlated model errors, human review, verifiable rewards, scientific information extraction, pre-registration
```

## TL;DR

```
In one document-to-database pipeline, page error rate, a two-model agreement flag and a verifiable RL reward each fell short of justifying the decision made from it; a cheap criterion check exposed each gap.
```

## Abstract

```
In an exploratory analysis, four OCR systems with median page character error rates (CER) below 0.5% preserved only 53-77% of taxon-name mentions on the test pages of a 1907 bird book (Butler). A pre-registered agreement rule based on overlapping extraction spans flagged about 99% of legacy-OCR records as proposed auto-accept, yet the flagged sets contained 50 errors among 130 records in Butler and 75 among 211 in an 1849 shell book (Reeve). A 0.6B model trained with a verifiable reward (GRPO) returned its input unchanged in 85-93% of late-training responses. When does a metric that guides development also justify a consequential decision? We examine this distinction between compasses and certificates across measurement, verification and optimisation using BioEvidenceBench, a scientific document processing testbed grounded in historical scans. Across 24 OCR systems, gold-mention preservation tracked extraction F1 more closely than page CER in both books (exploratory). Too few records remained unflagged for the pre-registered verification comparison. In exploratory analyses, a simple lookup in modern OCR captured 93% and 98% of the accepted-set error reduction achieved by a second model reading modern OCR. In a locked test, a copy-the-input baseline nearly matched the reward-trained model's pass rate while repairing nothing, whereas supervised fine-tuning repaired 40-41% of damaged words. We organise the three audits with a common protocol that links each proxy to its intended use, target construct, failure mode and independent check. The extraction and verification studies cover 16 test pages across two books, reported separately. Exploratory findings require independent replication.
```

## Other fields

- Email Sharing: confirm.
- Data Release: confirm.
- License: the author's choice (CC BY 4.0 is compatible with the CC BY 3.0 transcriptions, with attribution).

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
In one document-to-database pipeline, page error rate, agreement between two models and a verifiable RL reward each worked as a rough compass but failed as a certificate; a cheap criterion check exposed each gap.
```

## Abstract

```
A reading that helps a team choose between systems (a compass) is often promoted to a reading that releases data, waives review or trains a model (a certificate). We audit that promotion at three points of a pipeline that turns scanned historical science into database records, each step checkable against the printed page. Results are labelled pre-registered, locked test or exploratory; the two books are never pooled. Measurement. Across 24 OCR systems, page character error rate (CER) ranks systems by extraction quality weakly in one book and moderately in the other (Spearman -0.11 and -0.61); as an acceptance threshold it fails: the four systems under 0.5% page CER keep only 54-77% of the first book's taxon names. Decision. In a pre-registered test, two models agreed on 99% of extractions from legacy OCR, so the planned comparison could not be made; the agreed set held 50 errors in 130 records in one book and 75 in 211 in the other. Looking the value up in a better OCR text, with no second model, removed most of them. Optimisation. In a locked test, a 0.6B model trained with a verifiable reward (GRPO) learned to return its input unchanged in 85-93% of training answers and repaired almost nothing, while supervised fine-tuning repaired 40-41% of damaged words. In each case a cheap check against what the decision depends on exposed the gap. This is a pilot on 16 pages; the exploratory results need a fresh test set.
```

## Other fields

- Email Sharing: confirm.
- Data Release: confirm.
- License: the author's choice (CC BY 4.0 is compatible with the CC BY 3.0 transcriptions, with attribution).

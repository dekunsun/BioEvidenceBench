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
In one document-to-database pipeline, page error rate, a two-model agreement flag and a verifiable RL reward each worked as a rough compass but failed as a certificate; a cheap criterion check exposed each gap.
```

## Abstract

```
Four OCR systems with a median page character error rate (CER) under 0.5% kept only 54-77% of the taxon names on the test pages of a 1907 book. A pre-registered agreement flag (a second model extracts an overlapping span) covered 99% of records from legacy OCR, yet the flagged sets held 50 errors in 130 records in one book and 75 in 211 in the other. A 0.6B model trained with a verifiable reward returned its input unchanged in 85-93% of late training answers. Each reading works as a compass for choosing between options and was promoted to a certificate that releases data, waives review or trains a model. We audit that promotion at three points of a pipeline that turns scanned historical science into database records, each step checkable against the printed page. Results are labelled pre-registered, locked test or exploratory, and the two books are never pooled. Across 24 OCR systems, the survival of gold mentions tracked extraction F1 far more closely than page CER did (exploratory). Too few records were unflagged for the pre-registered comparison; looking each value up in a better OCR text, with no second model, removed most errors (exploratory). In a locked test, a copy-the-input baseline matched the reward-trained model's pass rate while repairing nothing, and supervised fine-tuning repaired 40-41% of damaged words. A 16-page pilot; exploratory results need a fresh test set.
```

## Other fields

- Email Sharing: confirm.
- Data Release: confirm.
- License: the author's choice (CC BY 4.0 is compatible with the CC BY 3.0 transcriptions, with attribution).

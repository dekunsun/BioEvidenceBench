# OpenReview form text (AIMS 2027)

Paste each block into the matching field. The paper is `submissions/aims2027/paper/aims2027_paper.pdf` (COLM template,
preprint mode, single blind). Submission is done by the author.

## Title

```
Compasses Are Not Certificates: Auditing Proxy Metrics in Scientific AI Pipelines
```

## Keywords

```
AI measurement science, validity, proxy metrics, criterion validity, OCR evaluation, correlated model errors, verifiable rewards, scientific information extraction, pre-registration
```

## TL;DR

```
In one document-to-database pipeline, a character-error threshold, a two-model agreement flag and a verifiable RL reward each failed to justify the decision made from it, and the criterion used to check the first turned out to be a fragile proxy too.
```

## Abstract (default; identical to the paper, 249 words)

The opening was chosen by the author on 2026-12-24 (the taxon-name result first), and shortened the same day at
the author's request: the page qualification is now the statement over the 28 one- and two-page subsets.

```
Four OCR systems with median page character error rates (CER) below 0.5% kept only 53-77% of the 43 taxon-name mentions on seven pages of a 1907 bird book (Butler) intact character for character, and none reached 90% in any of the 28 overlapping subsets that omit one or two pages; most of the losses were five ligatured headings. A pre-registered two-model agreement flag accepted 130 of 131 and 211 of 213 legacy-OCR records in two books, so its 50 and 75 errors were nearly all the errors present. A 0.6B model trained with a verifiable reward (GRPO) matched the pass rate of copying its input while repairing almost nothing. When does a metric that guides development also justify a decision? We audit this distinction between compasses and certificates at three stages of BioEvidenceBench, a pipeline that turns scanned biodiversity books into records. Across 24 OCR versions page CER was a weak to moderate compass; as a certificate it erred both ways: three of the four systems it accepted kept under 90% of primary mentions, and it rejected 11 of the 12 that kept 90% (at least half of such systems when re-selected on each subset). The criterion, exact survival of gold mentions, was a proxy too: where a name look-up could test it, a spelled-out ligature was the same taxon (three family names), and in the second book (Reeve, 1849) the shortfalls vanished once ligatures were normalised. All OCR-version analyses are exploratory, on 16 test pages in two books.
```

What each number in the first sentence means:

- "53-77% of the 43 taxon-name mentions": exact-character survival, a subset of the 137 primary mentions.
- "none reached 90% in any of the 28 overlapping subsets": the same four systems, held fixed; 7 subsets leave out one
  page and 21 leave out two; they share pages and are not 28 experiments. With ligatures spelled out before
  matching, one of the four reaches 92% in one subset. The four remain under the 0.5% threshold in 18 of the 28.
- "at least half of such systems when re-selected on each subset": on each of the 28 subsets, of the versions that
  keep 90% of primary mentions there (9 to 19 versions), at least half (minimum 9 of 17) have a median page CER of
  0.5% or more there.

## Alternative abstract (opens with false acceptance and false rejection; 254 words)

Not in the paper. Every number in it is in the paper's body and the claim matrix (rows M07, N02, N04); using it
means replacing the abstract in `paper/main.tex` and recompiling, after which `scripts/paper_numbers.py` checks it.

```
On seven pages of a 1907 bird book (Butler), a threshold of 0.5% on median page character error rate (CER) erred both ways: three of the four OCR systems it accepted kept under 90% of primary mentions (false acceptances), and it rejected 11 of the 12 that kept 90% (false rejections; at least half of such systems when re-selected on each of 28 overlapping subsets that omit one or two pages). The four accepted systems kept only 53-77% of the 43 taxon-name mentions intact character for character, and none reached 90% in any of those subsets; most of the losses were five ligatured headings. A pre-registered two-model agreement flag accepted 130 of 131 and 211 of 213 legacy-OCR records in two books, so its 50 and 75 errors were nearly all the errors present. A 0.6B model trained with a verifiable reward (GRPO) matched the pass rate of copying its input while repairing almost nothing. When does a metric that guides development also justify a decision? We audit this distinction between compasses and certificates at three stages of BioEvidenceBench, a pipeline that turns scanned biodiversity books into records. Across 24 OCR versions page CER was a weak to moderate compass. The criterion, exact survival of gold mentions, was a proxy too: where a name look-up could test it, a spelled-out ligature was the same taxon (three family names), and in the second book (Reeve, 1849) the shortfalls vanished once ligatures were normalised. All OCR-version analyses are exploratory, on 16 test pages in two books.
```

## Contribution statement

```
Single author. The author made the gold labels (by the author's account), took the labelling, adjudication and design decisions recorded in the repository, and is responsible for the claims. Engineering, analysis scripts, figures and text drafting were done with AI assistants as disclosed in the paper (Limitations, item 7). A second labeller marked five test pages.
```

A draft; the author will edit it (2026-12-31): it is limited to what the repository records and states responsibility, not that the
author reviewed the code, the references or each claim. What the author conceived, chose or wrote personally is for the
author to add (see `SUBMISSION_CHECKLIST.md`).

## Reproducibility statement

```
Code, gold labels, freeze manifests, prompts and raw model outputs are public (Sun, 2026). One script rebuilds every table and figure of this paper from committed files without calling a model or the network, runs the three freeze checks, and compares every number printed in the paper with the committed files. The analyses new to this paper were re-run in this way; the earlier model runs were not re-run. Responses of the one external look-up (GBIF, 2026-12-24) are saved in the repository.
```

## AI disclosure (as in the paper, Limitations item 7)

```
Several AI assistants were used throughout. An assistant from one of the evaluated model families wrote most of the pipeline, analyses and figures, drafted text, read the test labels to score them, and recommended resolutions for disputed test labels (their wording was not kept); an assistant from another provider criticised the design, proposed three of the analyses, reviewed drafts and recomputed one check. The author is responsible for the labels, the decisions and the claims. By the author's account, gold labels were made by the author and not pre-filled by an assistant; two Butler test pages were discussed with an AI assistant before delivery, which added one row, and what it saw or proposed is not recorded. Two guide versions were written after model outputs on development pages were read.
```

## Other fields

- Email Sharing: confirm.
- Data Release: confirm.
- License: CC BY 4.0 (the author's choice, 2026-12-31; compatible with the CC BY 3.0 transcriptions, with attribution).

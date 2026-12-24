# OpenReview form text (AIMS 2027)

Paste each block into the matching field. The paper is `paper/aims2027_paper.pdf` (COLM template,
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

## Abstract (default; identical to the paper, 273 words)

Chosen by the author on 2026-12-24: the taxon-name opening, followed at once by its qualification.

```
Four OCR systems with median page character error rates (CER) below 0.5% preserved 53-77% of the 43 annotated taxon-name mentions on seven pages of a 1907 bird book (Butler). Without two pages of recurring ligature-bearing headings, the removal that helps them most, the same four preserved 72-84% (of 25), and the eight systems then under the threshold 72-96%. A pre-registered two-model agreement flag accepted 130 of 131 and 211 of 213 legacy-OCR records in two books, so its 50 and 75 errors were nearly all the errors there were. A 0.6B model trained with a verifiable reward (GRPO) matched the pass rate of copying its input while repairing almost nothing. When does a metric that guides development also justify a decision? We audit this distinction between compasses and certificates at three stages of BioEvidenceBench, a pipeline that turns scanned biodiversity books into records. Over 24 OCR versions, page CER was a weak to moderate compass. As a certificate it erred both ways: a 0.5% threshold rejected 11 of the 12 systems that kept 90% of all primary mentions, and three of the four it accepted kept fewer on all seven pages, because a median hides the worst pages. The criterion itself, exact survival of gold mentions, was a proxy too: most lost taxon-name mentions were five ligatured headings, a spelled-out ligature resolved to the same taxon (three family names), and in the second book (Reeve, 1849) every shortfall vanished once one ligature was normalised. A look-up in modern OCR removed nearly all the errors that a second model removed. All threshold analyses are exploratory, on 16 test pages in two books reported separately.
```

## Alternative abstract (opens with false rejection and false acceptance; 271 words)

Not in the paper. Every number in it is already in the paper's body and in the claim matrix (rows M07, N04),
so using it means replacing the abstract in `paper/main.tex` and recompiling; `scripts/paper_numbers.py`
then checks it.

```
On seven pages of a 1907 bird book (Butler), a threshold of 0.5% on median page character error rate (CER) erred both ways: it rejected 11 of the 12 OCR systems that kept 90% of all primary mentions (false rejections), and three of the four it accepted kept fewer (false acceptances). Those four preserved 53-77% of the 43 taxon-name mentions; without two pages of recurring ligature-bearing headings, the removal that helps them most, they preserved 72-84% (of 25), and the eight systems then under the threshold 72-96%. A pre-registered two-model agreement flag accepted 130 of 131 and 211 of 213 legacy-OCR records in two books, so its 50 and 75 errors were nearly all the errors there were. A 0.6B model trained with a verifiable reward (GRPO) matched the pass rate of copying its input while repairing almost nothing. When does a metric that guides development also justify a decision? We audit this distinction between compasses and certificates at three stages of BioEvidenceBench, a pipeline that turns scanned biodiversity books into records. Over 24 OCR versions, page CER was a weak to moderate compass; as a certificate it failed because a median hides the worst pages. The criterion itself, exact survival of gold mentions, was a proxy too: most lost taxon-name mentions were five ligatured headings, a spelled-out ligature resolved to the same taxon (three family names), and in the second book (Reeve, 1849) every shortfall vanished once one ligature was normalised. A look-up in modern OCR removed nearly all the errors that a second model removed. All threshold analyses are exploratory, on 16 test pages in two books reported separately.
```

## The two openings compared

| | Default | Alternative |
| --- | --- | --- |
| First sentence | Four systems under 0.5% CER preserved 53-77% of the 43 taxon-name mentions | A 0.5% threshold rejected 11 of the 12 systems that kept 90% of primary mentions; three of the four it accepted kept fewer |
| Denominator of the first number | 43 taxon-name mentions (25 on five pages) | 137 primary mentions of five fields |
| Qualification given at once | The same four on five pages (72-84%), named as the removal most favourable to them; the eight systems then qualifying (72-96%) | The taxon-name range and the same five-page qualification, in the second sentence |
| Across page subsets | The four stay under 90% of taxon-name mentions in all 28 subsets that leave out one or two pages (27 with ligatures folded); they keep 37-85% | False rejections: at least half of the adequate versions rejected in 62 of 63 subsets. False acceptances: none on the five-page subset |
| With ligatures folded | 53-77% becomes 67-77% | 11 of 12 becomes 12 of 15; three of four becomes one of four |
| What a sceptical reader says | 51 of the 65 lost mentions are five ligatured headings; where testable, a spelled-out ligature is the same taxon | A two-sided error of a threshold is a decision error; less striking |
| Relation to the logged plan | 0.5% was the logged threshold; the taxon-name reading is a descriptive addition with its own denominator | 0.5% and 90% of primary mentions are the rule as logged |

Both versions state the same facts; they differ in which is read first. Eight model reviews of drafts
(six on 2026-12-23, two on 2026-12-24) found no numeric error in either; their wording changes are applied to both.

## Other fields

- Email Sharing: confirm.
- Data Release: confirm.
- License: the author's choice (CC BY 4.0 is compatible with the CC BY 3.0 transcriptions, with attribution).

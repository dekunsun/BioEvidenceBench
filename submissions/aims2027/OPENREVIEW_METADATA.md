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

## Abstract (default, version B; identical to the paper, 254 words)

```
On seven pages of a 1907 bird book (Butler), a 0.5% median character-error threshold rejected 11 of the 12 OCR systems that kept at least 90% of annotated mentions exactly; three of the four it accepted kept fewer, a count that depends on pages and matching. A pre-registered two-model agreement flag accepted 130 of 131 and 211 of 213 legacy-OCR records in two books, so its 50 and 75 errors were nearly all the errors there were. A 0.6B model trained with a verifiable reward (GRPO) matched the pass rate of copying its input while repairing almost nothing. When does a metric that guides development also justify a decision? We audit this distinction between compasses and certificates at three stages of BioEvidenceBench, a pipeline that turns scanned biodiversity books into records. Over 24 OCR versions, page character error rate (CER) was a weak to moderate compass; as a certificate it failed because a median hides the worst pages and string length compounds their errors, as a uniform-error reference shows for the four accepted systems. The criterion itself, exact survival of gold mentions, was a proxy too: the set of passing systems ranged from none to eleven across page subsets, most lost taxon-name mentions were five repeated headings with a ligature, and in the second book (Reeve, 1849) every shortfall vanished once one ligature was normalised. A look-up in modern OCR removed nearly all the errors that a second model removed. All threshold analyses are exploratory, on 16 test pages in two books reported separately.
```

## Alternative abstract (version A; 266 words)

Not in the paper. If it is used, the body must print "23 to 33 of 43 taxon-name mentions (53 to 77%)" again
(the counts are in `studies/proxy-validity-audit/tables/threshold_per_system.csv`) and the claim matrix needs a
row for it.

```
On seven pages of a 1907 bird book (Butler), four OCR systems with median page character error rates (CER) below 0.5% reproduced only 53-77% of annotated taxon-name mentions under exact matching. The finding is sensitive to page composition and to ligature normalisation: across page subsets the number of systems under 0.5% ranged from none to eleven, and most of the lost mentions were five repeated headings with a ligature. A pre-registered two-model agreement flag accepted 130 of 131 and 211 of 213 legacy-OCR records in two books, so its 50 and 75 errors were nearly all the errors there were. A 0.6B model trained with a verifiable reward (GRPO) matched the pass rate of copying its input while repairing almost nothing. When does a metric that guides development also justify a decision? We audit this distinction between compasses and certificates at three stages of BioEvidenceBench, a pipeline that turns scanned biodiversity books into records. Over 24 OCR versions, page CER was a weak to moderate compass; as a certificate it failed because a median hides the worst pages and string length compounds their errors, as a uniform-error reference shows for the four accepted systems. The criterion itself, exact survival of gold mentions, was a proxy too: a 0.5% threshold also rejected 11 of the 12 systems that kept 90% of all mentions, and in the second book (Reeve, 1849) every shortfall vanished once one ligature was normalised. A look-up in modern OCR removed nearly all the errors that a second model removed. All threshold analyses are exploratory, on 16 test pages in two books reported separately.
```

## Why version B is the default

| | Version A | Version B |
| --- | --- | --- |
| First sentence | Four systems under 0.5% CER reproduced 53-77% of taxon-name mentions | A 0.5% threshold rejected 11 of the 12 systems that kept 90% of mentions; three of the four accepted kept fewer |
| Holds across the 63 Butler page subsets | Where any version passes, one under 90% of taxon-name mentions is found in 38 of 40 subsets; but no version passes in 23, and none passes on mean page CER | The rejection half holds in 62 of 63 subsets; the acceptance half is flagged in the sentence itself as depending on pages and matching |
| With ligatures folded | 53-77% becomes 67-77% (29 to 33 of 43) | 11 of 12 becomes 12 of 15; three of four becomes one of four |
| What a sceptical reader says | 51 of the 65 lost mentions are five repeated headings; a representation artefact read as loss of names | A two-sided error of a threshold is a decision error, which is the paper's subject |
| Relation to the logged plan | 0.5% was the logged headline threshold; the taxon reading was added afterwards as a description | 0.5% and the 90% of primary mentions are the rule as logged |
| Risk | Striking, but the most fragile claim leads | Less striking; needs the reader to hold two directions at once |

Six model reviews of the draft (2026-12-23) agreed that the threshold counts are the weakest numbers of the paper
and that the two-sided error and the audit of the criterion are its strongest new content. Version B leads with
the first and states the second; version A leads with the number most exposed to the ligature criticism.

## Other fields

- Email Sharing: confirm.
- Data Release: confirm.
- License: the author's choice (CC BY 4.0 is compatible with the CC BY 3.0 transcriptions, with attribution).

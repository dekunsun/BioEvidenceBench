# Research evolution: what was shown when

One table of what each public output of BioEvidenceBench reported, so that a later paper never
presents an earlier result as new. Checked against the Git history and the printed poster's source
(`poster/poster.html` at commit `2ccad6f`, searched by keyword). "In the repository" means committed
on the public `main` branch; the repository is public, so tiers A to C are all publicly visible.
Snapshot tags are historical markers only: a tag does not turn an exploratory analysis into a
pre-registered one. The research freezes (`FREEZE.json` and the two later manifests) are a different
thing and are unchanged.

## Snapshots

| Tag | Commit | Date | What it marks |
| --- | --- | --- | --- |
| `deep-matters-2026` | `2ccad6f` | 2026-11-27 | The repository as presented at Deep Matters 2026 (London, 26 November 2026), with the photo of the printed poster. Chosen instead of the last commit before the event (`a6cd353`) because the public working brief was cleaned up in between; no result was added between the two |
| `pre-aims-2027` | `c10bf94` | 2026-12-10 | Everything on `main` before the proxy-validity study |
| `aims-2027-submission` | to be set | | The submitted paper; set by the author at submission |

## Four tiers

| Tier | Where it was reported | Content |
| --- | --- | --- |
| A | Printed poster, Deep Matters 2026 | Extraction by text version (RQ1); agreement of two models with shared errors (RQ4); 14 of 34 names lost at linking, with the exploratory LLM linker marked as such; name preservation against F1 with the page-CER correlations (-0.11 / -0.61) as point estimates; the *Bencao gangmu* pilot on six development half-leaves (exploratory) |
| B | Public technical report (`docs/preprint.md`, last changed 2026-12-01; a report in this repository, never posted to a preprint server) and RL report (`docs/rl_results.md`), not on the poster | RQ2 and RQ3; LLM repair, page-image reading and model comparison; memorisation probe; PCAS botany case; whole-book run; image grounding against hand-drawn boxes; the line-repair training study (SFT, GRPO, locked test of 500 + 500 lines) and the reward audit H1 to H5 with 10,530 probes and 30 blind candidates. The training study and reward audit were in the repository on 2026-11-22, before the poster, but are not on it |
| C | In the repository by 2026-12-10, in neither poster nor technical report | Reward v1.4 and the re-score of 193,040 saved answers, H6 (2026-12-07); coded reasons of the LLM linker (2026-12-07); review replay with random, error-risk and goal-directed orders (2026-12-08); the *Bencao gangmu* locked test on eight half-leaves, H1 to H5 (2026-12-10) |
| D | New in `studies/proxy-validity-audit/` (branch only, exploratory, no model call) | Page-bootstrap intervals for the OCR-ladder correlations and their paired difference; CER threshold acceptance audit; acceptance by source of the second reading, with a look-up baseline that uses no second model; field-first baselines and two ablations for the review replay; the common audit structure used in the paper |

## Notes for writing

- The 24-OCR result is not new: the poster showed it. New are its intervals and the threshold audit.
- The *Bencao gangmu* pilot was shown; the locked test was not.
- The reward audit was done before the poster and not shown on it; it must not be called a new experiment, only a result not presented before at a meeting.
- Not run: any re-judging of individual Reeve predictions (`tables/reeve_alignment_candidates.csv` lists facts only, for the author).

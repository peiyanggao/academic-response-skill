# Academic Response v1.0.2 · Sources and evaluation

[Project overview](../README.md) · [Skill instructions](../academic-response/SKILL.md) · [Release](https://github.com/peiyanggao/academic-response-skill/releases/tag/v1.0.2)

## Review material

We selected individual review questions and traced each one to an author response and a passage in the published paper. Some questions survive only as paraphrases in the response. We counted each paper once, even if we examined several questions or rounds. The material comes from published papers with accessible peer review records. It cannot tell us how often a particular reply led to acceptance.

Two groups contributed 2,095 papers with 2,145 questions and 293 papers with 366 questions. Together they covered 24 journals. The first group covered 22, and the second added *Nature Biotechnology* and *Nature Chemical Engineering*.

**What the historical totals measure.** Of the 2,388 papers represented, 2,285 had one selected question, 90 had two, nine had three, three had four and one had seven. The old search favored comments repeated in the reply with a topic cue and a nearby action. It could miss short, unquoted or unanswered points and later rounds. A card ending in “01” denotes the first selection for that paper. The underlying comment may appear anywhere in the letter.

In the first group, 1,049 single-selection papers already had multiple possible pairs in the earlier search. Across all single-selection papers in that group, the question and reply positions identified one unambiguous candidate in 1,008 cases. In 485 of those cases the candidate came after the first one. Candidate order alone cannot identify the first actual request in a paper.

**Subsequent coverage work.** The [local workflow](../corpus/README.md#english) now indexes all available review sections before seeking replies or published wording. It keeps unassigned text, potential quotations, missing matches and low-text pages visible. The retrospective pass included 2,411 eligible development papers, including 23 with no prior card, and tracked 16 earlier development papers separately. The table below still reports the original selections. Text fragments and possible matches supply no new evaluation denominator or evidence that a response was sufficient.

| Journal | Papers | Questions |
|---|---:|---:|
| Nature | 1,433 | 1,471 |
| Nature Genetics | 278 | 295 |
| Nature Methods | 215 | 230 |
| Nature Immunology | 111 | 121 |
| Nature Cell Biology | 86 | 86 |
| Nature Medicine | 68 | 84 |
| Nature Biomedical Engineering | 61 | 61 |
| Nature Computational Science | 44 | 52 |
| Nature Aging | 24 | 28 |
| Nature Nanotechnology | 10 | 10 |
| Nature Machine Intelligence | 8 | 11 |
| Nature Metabolism | 8 | 15 |
| Nature Cancer | 7 | 7 |
| Nature Chemistry | 6 | 6 |
| Nature Materials | 6 | 7 |
| Nature Photonics | 6 | 6 |
| Nature Geoscience | 4 | 4 |
| Nature Catalysis | 3 | 4 |
| Nature Climate Change | 3 | 3 |
| Nature Food | 2 | 4 |
| Nature Neuroscience | 2 | 2 |
| Nature Biotechnology | 1 | 1 |
| Nature Chemical Engineering | 1 | 1 |
| Nature Water | 1 | 2 |
| Total | 2,388 | 2,511 |

We used 28 model-inferred subject labels for the first group. A paper could have several labels. Examples supporting the [98 checks](../academic-response/references/patterns.md#english) spanned 27 of them. The main set of examples comprised 450 questions from 405 papers, including 64 unresolved questions that illustrate where an inference should stop. Another 1,695 questions in this group were mapped to checks later. The second group contributed 366 selections to the historical table and was outside that mapping.

The [journal guide](../academic-response/references/journals.md#english) gives two examples each for 21 journals. The [format guide](../academic-response/references/formats.md#english) covers seven article types. Neither guide establishes a journal's requirements. The [case library](../knowledge/index.md#english) is a separate selection of 64 questions from 16 earlier papers. We keep the full review files and individual evaluation records out of the repository.

The [README example](../README.md#english) uses the [published HUNT study](https://www.nature.com/articles/s41586-025-09841-y). [Anonymous Referee 2](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=2) asked about transferring cutoffs and about age-specific predictive values. The [authors’ replies](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-025-09841-y/MediaObjects/41586_2025_9841_MOESM4_ESM.pdf#page=8) span pages 8–10. The authors referred to Supplementary Table 8, which appears as [Extended Data Table 8](https://www.nature.com/articles/s41586-025-09841-y/tables/8) in the published article. The sample letter is a retrospective rewrite. It supplies no independent evaluation of the skill.

## What the checks measure

The [decision guide](../academic-response/references/decision.md#english) helps authors decide which additional information might change their response. The [review guide](../academic-response/references/assessment.md#english) distinguishes factual support, the location of a change in the manuscript and the status of that change. The seven-part rubric is a drafting aid. Its scores cannot predict an editorial decision.

### Finding a relevant check

Each of the 98 checks has an example question in both English and Chinese. Each example retrieved its own check first. This tests whether the lookup table and its examples agree.

During development, separate sessions generated new questions from the table without access to the search implementation. Each question had one target check. The following results describe that exercise with the search logic shipped in v1.0. A top-three match means the target appeared among the first three suggestions.

| Synthetic questions | First choice | Top three | No suggestion |
|---|---:|---:|---:|
| Set 1, 49 English and 49 Chinese | 42/98 | 57/98 | 14 |
| Set 2, English | 62/98 | 79/98 | 12 |
| Set 2, Chinese | 55/98 | 76/98 | 4 |
| Set 2, both languages | 117/196 | 155/196 | 16 |

Set 1 informed development. Set 2 was held back until the search code was fixed. Of 40 additional questions outside the scope of the guide, three triggered a suggestion. The prompts and target labels came from one model family. Read the full comment and check for multiple requests and negations even when the first suggestion looks relevant.

### Drafting and reviewing replies

In an exploratory exercise, one session split 30 questions into 84 requests, drafted replies and judged 72 requests fully addressed and 12 partly addressed. It judged 20 of the 30 replies complete. No independent assessor reviewed the answers, and the software had previously processed the material. These figures describe development work. They cannot establish how accurately the skill will answer a new letter.

Two text-only trials used fictional material. The Chinese trial flagged an unsupported claim that all 120 items had been assessed when only 90 had, along with a premature claim about submission. The English trial preserved the scope of a forecast and used an alternative the reviewer allowed. Both used the same model family. No independent author trial has tested the skill across providers.

The [skill folder](../academic-response/SKILL.md) follows the [Agent Skills format](https://agentskills.io/specification). Python helpers are optional. In a chat that cannot load a skill, paste the [standalone prompt](../academic-response/references/chat.md#english) and de-identified excerpts. The prompt alone cannot access the case library, files or scoring scripts.

## Release checks

Run these commands from the project root with Git and Python 3 available. The build requires a new output path.

```sh
python3 -B scripts/check_repo.py --paths-and-sizes
python3 -B scripts/build_skill.py --paths-and-sizes --zip dist/academic-response-v1.0.2.zip
```

Pushes to `main` use the same inventory checks with `--staged`. They run the source tests and compare paths and byte counts. Equal-size changes can go undetected. The ZIP contains only the 27 runtime files under `academic-response/`. The release check runs locally with `--require-private` to screen the candidate against reserved records. The private database and source documents stay off GitHub.

### Refreshing the README chart

The [workflow](../.github/workflows/check.yml) is scheduled daily at 15:17 UTC. GitHub may start it later when the queue is busy. The [GitHub stargazers endpoint](https://docs.github.com/en/rest/activity/starring#list-stargazers) provides dates for current stars. The chart groups them by UTC day and excludes removed stars. The workflow publishes only [the SVG](stars.svg), with no usernames or account identifiers. It skips repeat runs for the same UTC date and count. If `main` moves before publication, the write fails safely.

To refresh on demand, open **Actions → Check development build → Run workflow** on `main` and select **Refresh only the README star chart on main**. For a local preview, sign in to GitHub CLI with read access and run `python3 -B scripts/update_stars.py`.

# Academic Response v1.0.2 · Sources and evaluation

[Project overview](../README.md) · [Skill instructions](../academic-response/SKILL.md) · [Release](https://github.com/peiyanggao/academic-response-skill/releases/tag/v1.0.2)

## Review material

### What we indexed

The [local index](../corpus/README.md#english) covers **2,427 papers in 24 journals**. We counted each DOI once across the main set of 2,411 papers and a separate set of 16 earlier papers. The main set includes 23 papers that had no case card in the original collection.

For each paper we kept the position of every nonempty passage we could extract from the available review files, in its original order. This includes editorial requests, minor comments, unnumbered points and follow-up rounds. We kept passages even when we could find no corresponding reply, published passage or matching check.

The automated search flagged 248,728 possible reviewer passages in the main set and 1,353 in the earlier set. One request can span several passages, and a single passage can contain several requests. Quotations can repeat the same point. We therefore have no verified count of distinct questions. We have not manually matched every request to a reply and a change in the paper. Missing attachments and pages with little extractable text also limit what we can recover.

### How we counted the original examples

The original collection contained **2,511 case cards from 2,388 papers**. Each card recorded a selected exchange and could include several requests. For example, a reviewer might ask the authors to report the sample size and explain the exclusions in the same comment. A single card could cover both.

Of the 2,388 papers, 2,285 had one card, 90 had two, nine had three, three had four and one had seven. The new index flags multiple possible reviewer passages in 2,281 of the 2,285 papers that had one card. The old search favored comments quoted in a reply near a description of what the authors did. It could miss short, unquoted or unanswered points and later rounds. A card numbered “01” could come from anywhere in a letter.

The first group contributed 2,145 cards from 2,095 papers in 22 journals. The second contributed 366 cards from 293 papers and added *Nature Biotechnology* and *Nature Chemical Engineering*. In the first group, the earlier search found multiple possible pairs for 1,049 papers that had one card. We could locate a single unambiguous match for 1,008 of the single-card papers using the positions of the comment and reply. In 485 of those cases the match came after the first candidate.

### Coverage by journal

The indexed total includes the earlier papers. The last two columns describe the original selection from the main set. Each paper counts once regardless of the number of review rounds.

| Journal | Indexed papers | Earlier papers included | Papers with original cards | Original cards |
|---|---:|---:|---:|---:|
| Nature | 1,439 | 3 | 1,433 | 1,471 |
| Nature Genetics | 287 | 3 | 278 | 295 |
| Nature Methods | 221 | 2 | 215 | 230 |
| Nature Immunology | 112 | 0 | 111 | 121 |
| Nature Cell Biology | 91 | 0 | 86 | 86 |
| Nature Medicine | 73 | 5 | 68 | 84 |
| Nature Biomedical Engineering | 63 | 1 | 61 | 61 |
| Nature Computational Science | 45 | 0 | 44 | 52 |
| Nature Aging | 26 | 2 | 24 | 28 |
| Nature Nanotechnology | 10 | 0 | 10 | 10 |
| Nature Metabolism | 9 | 0 | 8 | 15 |
| Nature Machine Intelligence | 8 | 0 | 8 | 11 |
| Nature Cancer | 7 | 0 | 7 | 7 |
| Nature Chemistry | 6 | 0 | 6 | 6 |
| Nature Materials | 6 | 0 | 6 | 7 |
| Nature Photonics | 6 | 0 | 6 | 6 |
| Nature Geoscience | 4 | 0 | 4 | 4 |
| Nature Catalysis | 3 | 0 | 3 | 4 |
| Nature Climate Change | 3 | 0 | 3 | 3 |
| Nature Neuroscience | 3 | 0 | 2 | 2 |
| Nature Food | 2 | 0 | 2 | 4 |
| Nature Biotechnology | 1 | 0 | 1 | 1 |
| Nature Chemical Engineering | 1 | 0 | 1 | 1 |
| Nature Water | 1 | 0 | 1 | 2 |
| Total | 2,427 | 16 | 2,388 | 2,511 |

### How we developed the guidance

A model assigned the first 2,095 papers to 28 fields, allowing multiple labels per paper. Examples supporting the [98 checks](../academic-response/references/patterns.md#english) spanned 27 fields. The core set comprised 450 cards from 405 papers, including 64 unresolved cases that illustrate where an inference should stop. We later mapped another 1,695 cards to checks. The 366 cards in the second group were outside that mapping.

The [journal guide](../academic-response/references/journals.md#english) gives two examples each for 21 journals. The [format guide](../academic-response/references/formats.md#english) covers seven article types. Neither guide establishes a journal's requirements. The [case library](../knowledge/index.md#english) presents 64 issues from the 16 earlier papers. The original review files, full-text index and individual evaluation records remain outside the repository.

These records come from published papers with accessible review files. They cannot tell us how often a particular reply led to acceptance.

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

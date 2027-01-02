# Academic Response v1.1.0 · Sources and evaluation

[Project overview](../README.md) · [Skill instructions](../academic-response/SKILL.md) · [Earlier release v1.0.2](https://github.com/peiyanggao/academic-response-skill/releases/tag/v1.0.2)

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

### Revising figures

The [figure guide](../academic-response/references/figures.md#english) draws on existing cases about labels, placement and inconsistent figures. The candidate adds figure-specific search cues. The historical search trials above do not evaluate these additions. The [source tests](../scripts/test_figures.py) use fictional inputs to exercise literal edits, panel swaps, rejection of ambiguous changes, placed-size calculations, bilingual prompts and optional file readers. PDF and raster integration tests need PyMuPDF and Pillow. Without those libraries the associated tests are skipped.

In a fictional Python example, one unit label was wrong, large markers obscured interval endpoints and the series relied on color. We changed the script, caption and Results excerpt. For each version we checked ten plotted means and twenty interval endpoints against the supplied summaries. We also checked the interval positions in the exported PDF and inspected both series in grayscale. At the chosen width of 89 mm the tick labels increased from 5.5 to 7.5 points. This exercise used a local test width and verified summaries. It did not evaluate statistical estimation or journal compliance.

A separate session of the same model tried an earlier candidate with a fictional R chart and a panel swap. It changed the R function, text and response while keeping the original review quotation. R was unavailable, so rendering and assembly remained unverified. In an SVG label exercise, font substitution in one viewer crowded the original and revised labels. Check the rendering in the intended application. These exercises establish neither general accuracy nor an advantage over earlier releases. No human author participated.

In a second fictional trial, another session of the same model reviewed a two-panel proof. The editor allowed a legend correction only. The session kept the axes intact, gave the sample size at each site and distinguished means with standard deviations in seconds from medians with quartiles in minutes. It removed unsupported claims of additional observations, approval and submission. Its note to the author flagged the missing manuscript. The English reply would be clearer if it explicitly limited its finding to the supplied axes and legend. Neither trial establishes that the manuscript was checked throughout.

### What we checked for v1.1.0-rc2

We used earlier development material to refine the figure guide. We screened existing position and topic records for 400 papers. Software loaded the review text, including replies, for ten of them. The model first saw selected reviewer passages from these ten and recorded the checks to make for three papers. It then compared the three comments with the authors’ replies, published figures, legends and nearby text. All three papers had contributed to earlier development. This exercise added no papers to the counts above. We did not open reserved cases.

Three distinctions mattered. One panel can have its own problem as well as a problem shared by a whole row. A band around a theoretical prediction does not tell us the uncertainty of each measurement. Authors may omit error bars for different reasons in adjacent panels. We revised the guidance and search cues on these examples. Five PDF pages supplied 16 selected regions for checking labels. Two image regions required visual inspection. A separate crop showed why text crossing a boundary needs a warning. The model chose the regions and inspected the results. This exercise cannot estimate performance on new reviews.

For a separate fictional exercise, a fresh session of the same model received a three-panel proof, a script, supplied means and a draft reply. It corrected a unit and a duplicated legend entry, kept the new panel order, and narrowed a claim about every setting to 12 of 15 filtered means. The reply used 136 words including headings. We checked all 30 plotted means and three tolerance bands in each exported PDF against the supplied summaries and figure specification. Individual runs were unavailable. When we placed the old figure under the revised wording, the panel checks flagged the two affected regions. When we reduced the revised figure from 183 mm to 146 mm, all three panels fell below the example’s 7-point threshold. These placement checks used a mock manuscript. No independent author or journal evaluated the revision.

We also reversed two legend labels on purpose. A search over the panel found both names and gave no warning. After checking the series definitions, we selected one region per symbol and specified the expected label in each. The helper flagged both reversed labels. The legend had shifted when text widths changed, so we checked the region boundaries against the new export. This test depends on an author or model supplying the correct mapping and inspecting the symbols.

### What changed in v1.1.0-rc3

The [reply guide](../academic-response/references/reply.md#english) checks each action and object at each claimed destination. The optional local wording check uses selected line ranges and literal phrases. A missing phrase can be a paraphrase. A match can have a different subject, scope or direction. A separate local helper marks short plain-text changes for review. The figure tool flags possible collisions between PDF text boxes even when a reader extracts two labels as one line. Grayscale, visibility and correct associations still require inspection at the intended width.

The [fictional tests](../scripts/test_revision.py) distinguish live text from deletions, earlier wording from new content and an existing label from a legible one. They also check both readings of short inline changes. Run `python3 -I -B scripts/test_revision.py`. Five placement tests require PyMuPDF. These tests check specific behaviors and do not estimate accuracy on new manuscripts.

### What changed in v1.1.0-rc4

The [reply guide](../academic-response/references/reply.md#english) now starts from the source comments. The [coverage helper](../academic-response/scripts/review_coverage.py) screens numbered points, unlabelled lines, skipped material and explicitly mapped subparts. It reports possible gaps and does not infer what counts as a sufficient scientific answer. An answer may be justified without performing the requested extra analysis.

The [marking helper](../academic-response/scripts/revision_marks.py) can compare a simple, actually rendered HTML fragment with the intended original, new text and exact marked spans. The [wording helper](../academic-response/scripts/reply_check.py) can use a separate accepted passage as the current text. These tools do not fetch files or run a browser. Manual inspection remains essential for visual claims, spacing, equations, provenance, complex markup and the author's target application.

Run `python3 -I -B scripts/test_delivery.py` for [fictional regression cases](../scripts/test_delivery.py). The checks cover different speakers using the same number, headings without answers, missed parts, cross-references, escaped symbols and the loss of live text or formatting. New evaluation manuscripts, drafts and ratings remain outside the package.

### What changed in v1.1.0-rc5

Draft each claim from its final passage, then test whether the passage could be true while the letter is wrong. Check whether the reviewer gets the actual answer without the heading or author notes. For a disputed figure, verify both the meaning of a mark and whether it belongs there. The [reply guide](../academic-response/references/reply.md#english) includes optional local checks. They compare wording and selected clauses, flag potential changes in scientific meaning and require separate evidence locations for disputed layers when a layer record is supplied. They cannot verify semantics, authorial intent or scientific truth.

Run `python3 -I -B scripts/test_meaning.py` for [fictional regression tests](../scripts/test_meaning.py). These exercise claim comparisons, limits of evidence, figure records, direct answer locations and counterexamples. Language cues are fallible, particularly outside English. Inspection of the source, the actual final copy and each independent request remains necessary.

### What changed in v1.1.0-rc6

Give a recoverable answer to every requested decision, reason, operation and consequence. Attach each scientific statement to the smallest sufficient passage or visible feature. Check each additional location separately, including the action claimed there. Use the short examples and optional tools in the [reply guide](../academic-response/references/reply.md#english). The narrower queues identify potential statement, site, subquestion and panel mismatches for reading. The broad language cues remain available. A missing or quiet signal cannot establish support, final rendering or completeness.

Run `python3 -I -B scripts/test_alignment.py` for [fictional contrasts](../scripts/test_alignment.py). They exercise clipped qualifications, borrowed evidence, object-specific answers, attribution of tests, disputed marks and comparator rendering. These are developer checks. They provide no estimate of accuracy on independent manuscripts. Independent test material, drafts and scores stay outside the skill.

### What changed in v1.1.0-rc7

Check an assertion against both its scientific source and the edited copy. When an answer describes a change in position, verify the old wording independently. Match each limitation to its own subject and time window. Read past the last quoted part of a request. Check the requested location on the exported page. A separate answer and output check can distinguish an explanation from a completed task.

The optional [reply comparison](../academic-response/scripts/reply_check.py) flags possible shifts in objects, conditions, interval definitions, agreement claims and previous positions. The [coverage check](../academic-response/scripts/review_coverage.py) can call attention to overlooked text between quoted requests and a possible mismatch in the requested output. The [figure check](../academic-response/scripts/figure_check.py) can distinguish matching text elsewhere on a PDF page. All three tools depend on source selection. Absence of an alert does not validate an answer. The [guide](../academic-response/references/reply.md#english) describes the limits.

### What changed in v1.1.0-rc8

The coverage check recognizes explicit completed labelling actions and distinguishes an entire figure from a request for a location inside the artwork. Validation used a frozen runtime. Development examples test the behavior of diagnostic cues. They do not measure the accuracy of replies to new papers.

### What we checked for v1.1.0

Two models from one provider each drafted a reply and proposed edits for the same five public first submissions. Each saw all 11 available first-round referee reports across those five papers, one paper per fresh session. The task excluded later replies and revisions. A separate model session for each paper assessed both drafts with model labels hidden. The scoring plan and 176 component requests were fixed before drafting. A coordinator checked flagged material and sampled supported statements against the sources. Several requests share the same evidence.

In the frozen rc8 trial, reviewers rated 307 of 352 responses complete and 45 partial. A justified limitation could count as a complete answer. Of 247 statements describing specific scientific content in a proposed revision, 219 were supported, 24 exceeded the evidence and four conflicted with the material. Of 32 figure-related judgments, 22 had independent support, seven identified an evidence gap, two lacked support and one conflicted with the diagram. These counts describe model judgments on this sample. They cannot establish typical accuracy, independent expert agreement or readiness for submission.

The release adds checks for deletions that cross source boundaries, values attributed to the wrong section, ambiguous counting units and changes in evidence strength. When reading a diagram, trace each connector to its actual destination. Separate targeted exercises follow the original trial. The original scores remain unchanged. No source papers, individual evaluations or responses from these exercises ship in the skill.

## Release checks

Run these commands from the project root with Git and Python 3 available. The build requires a new output path.

```sh
python3 -B scripts/check_repo.py --paths-and-sizes
python3 -B scripts/build_skill.py --paths-and-sizes --zip dist/academic-response-v1.1.0.zip
```

Pushes to `main` use the same inventory checks with `--staged`. They run the source tests and compare paths and byte counts. Equal-size changes can go undetected. The ZIP contains only the 36 runtime files under `academic-response/`. The release check runs locally with `--require-private` to screen the candidate against reserved records. The private database and source documents stay off GitHub.

### Refreshing the README chart

The [workflow](../.github/workflows/check.yml) is scheduled daily at 15:17 UTC. GitHub may start it later when the queue is busy. The [GitHub stargazers endpoint](https://docs.github.com/en/rest/activity/starring#list-stargazers) provides dates for current stars. The chart groups them by UTC day and excludes removed stars. The workflow publishes only [the SVG](stars.svg), with no usernames or account identifiers. It skips repeat runs for the same UTC date and count. If `main` moves before publication, the write fails safely.

To refresh on demand, open **Actions → Check development build → Run workflow** on `main` and select **Refresh only the README star chart on main**. For a local preview, sign in to GitHub CLI with read access and run `python3 -B scripts/update_stars.py`.

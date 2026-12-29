# SkillTrail
[العربية](README.ar.md)

**Find out what breaks when someone installs just one AI skill.**

A skill links to a guide. That guide loads a sibling skill. The full repository works, but the single-folder download leaves the user stranded. SkillTrail follows local references across Markdown files and shows the shortest discovered trail to each problem, down to the line.

Python 3.10+ · Standard library only · Offline · No skill execution

## Try it in a browser

[Download the English / Arabic inspector](https://github.com/MoTaher77/SkillTrail/raw/refs/heads/main/docs/index.html) and open the HTML file locally. Paste SKILL.md and list relative file paths, or select a folder containing SKILL.md. The inspector reads the entry file and filenames locally. It checks direct links only. Review exported paths before sharing JSON.

## Run with npx

Requires Node 18+, Git and Python 3.10+ on PATH. The launcher forwards arguments and exit codes to the Python CLI. This command installs from GitHub, without a registry release.

```sh
npx --yes github:MoTaher77/SkillTrail skills my-tool --strict
```

For reproducible runs, append # followed by a reviewed commit SHA to the GitHub package spec. The CLI follows nested Markdown references.

## Try a broken release

From the extracted project directory, run

```sh
python3 skilltrail.py examples publish --html review.html
```

Open review.html locally. The command intentionally exits 1. The demo has two sibling dependencies, a missing approval file and a capitalization mistake. To fix the two file errors in a disposable copy, change Brand.md to brand.md in examples/publish/references/review.md and create approval.md next to it. Run again with a fresh report filename. Strict mode still flags the dependencies on format and shared.

## Check your own collection

For a skill at skills/my-tool/SKILL.md, use the parent collection and the folder name.

```sh
python3 skilltrail.py skills my-tool
python3 skilltrail.py skills my-tool --strict --json > findings.json
python3 -m unittest -v
```

Use the second command as a CI step to require single-folder portability. Exit 0 means no detected blockers, 1 means findings, 2 means invalid input or an I/O failure. Reports never overwrite an existing HTML file. JSON includes files, referenced_siblings (top-level entries outside the chosen folder), errors, standalone and links with source, line, chain, target and status. Review paths before sharing reports.

## Scope

Checks inline Markdown links and images relative to the containing file. Also recognizes common plain paths beginning with ../, ./, references/, assets/ or scripts/. Follows Markdown transitively and visits each document once. Ignores fenced examples and remote URLs. Use a static local checkout with regular UTF-8 Markdown files of at most 2 MB each. Use Linux for consistent path semantics. Symlinks and directory targets are flagged for review.

This is a heuristic, not a full Markdown parser or runtime simulator. Prose examples may cause false positives. Dynamic paths, reference-style links, anchors, package dependencies and installer-specific path rewrites may be missed. A referenced file list is not a complete packaging manifest.

## Background

- [Selective installation problem in vercel-labs/skills](https://github.com/vercel-labs/skills/issues/860)
- [Nested guide links in agent-skills](https://github.com/addyosmani/agent-skills/issues/585)

Independent project by Mohammed Taher. Feedback is most useful with a minimal folder tree, a sample link and the expected result.

## Review a fix before applying it

Run from the collection directory with SkillTrail installed via `python3 -m pip install .` from the project root, or install the supplied wheel offline.

```sh
skilltrail . my-tool --patch ../case.diff
cat ../case.diff
git apply --check ../case.diff
git apply ../case.diff
skilltrail . my-tool
```

Only apply a reviewed nonempty patch. The scanner exits with findings even when a patch is generated. It only proposes simple ASCII case corrections with one occurrence per line. It skips complex or ambiguous links and never creates missing dependencies. Diff context can contain private text.

## Field check · 0.2.0

Tested with 11 SKILL.md files from [googleworkspace/cli](https://github.com/googleworkspace/cli/tree/main/skills). No Google code is bundled. The Drive sample reached 3 files and Gmail reached 9, sharing one prerequisite. In isolation, Drive had 2 unresolved references and Gmail had 8. Both explicitly mark gws-shared as a prerequisite. Helper links are references, not proof of runtime requirements. The prerequisite label uses a line-level English keyword heuristic. Strict mode conservatively flags every sibling. JSON key required_siblings was renamed to referenced_siblings in 0.2.0.

# SkillTrail

[العربية](README.ar.md) · [Download the offline inspector](https://github.com/MoTaher77/SkillTrail/raw/refs/heads/main/docs/index.html) · [How it's tested](#verification)

**Installed a skill in Codex but can't find it in Claude Code?** Compare the actual files in your project, preview what would change, and copy only missing files. If a destination file has different content, the entire plan stops.

Python 3.10+ · No third-party Python packages · No skill execution · MIT

## See it in 30 seconds

Open the [single HTML file](https://github.com/MoTaher77/SkillTrail/raw/refs/heads/main/docs/index.html) locally and choose **Try a collection**. Select the brief skill.

| Destination in the sample ZIP | What you'll see |
| --- | --- |
| Codex + Cursor · `.agents/skills` | All three files match |
| Claude Code · `.claude/skills` | Three missing files. Select this card to download a checked project ZIP |
| Cursor · `.cursor/skills` | A local edit. Export to this layout is blocked |

The comparison covers paths in the selected ZIP, not the computer that will receive it. Unpack into a fresh directory first. Inspect scripts and instructions before exposing them to a coding agent.

## Diagnose a project

From a checkout of SkillTrail run

```sh
python3 skilltrail.py doctor --root /path/to/project
```

Or from the project you want to check, with Git, Node 18+ and Python 3.10+ installed

```sh
npx --yes github:MoTaher77/SkillTrail doctor
```

The npx launcher may contact GitHub to fetch the tool. Once installed, the CLI works locally. The commands below assume you have installed SkillTrail with `python3 -m pip install .` and changed to your project directory.

```sh
skilltrail doctor --json
skilltrail sync brief --from agents --to claude
# Only after inspecting the source and preview
skilltrail sync brief --from agents --to claude --apply
skilltrail doctor
```

Replace brief with a folder reported by doctor. Use `--root "$HOME"` explicitly to inspect user-level folders. Without --root, only the current directory is examined. The tool never searches parent directories, restores remote packages or edits lock files.

| Command | Behavior |
| --- | --- |
| doctor | Compares regular files by content, including unlinked scripts. Reports paths added, removed or changed relative to the first readable copy in agents, claude, cursor order. Flags broken references, duplicate simple name fields, unresolved links and entries missing locally from skills-lock.json or .agents/.skill-lock.json. |
| sync | Previews one skill and its detected sibling skills. Lists files to create, files already identical and conflicts. The source defaults to agents. Use agents, claude or cursor as explicit targets. |
| sync --apply | Recomputes the plan, creates absent files exclusively, preserves target-only files and rechecks the result. Attempts to remove its own new files on failure. No existing file is rewritten. No continuous sync. |

Doctor returns 1 for detected divergence, broken or unsupported entries, unrepresented lock entries and warnings. An optional missing directory alone is normal. Sync returns 1 for conflicting file contents. Invalid inputs and refused operations generally return 2. Run on a static trusted checkout without concurrent writers. A process kill can leave a partial copy. Review the next preview before retrying.

[Codex](https://developers.openai.com/codex/skills/), [Claude Code](https://code.claude.com/docs/en/skills) and [Cursor](https://cursor.com/docs/context/skills) may also use other scopes and settings. Cursor can use the shared agents layout, so a separate Cursor copy is often unnecessary. Presence means files were found. It does not prove a particular client loaded a skill. Links are reported separately and never used as writable destinations. Lock checks compare folder names only. A matching name cannot establish a trusted version.

**Scope differences.** Sync includes supported sidecar files in each selected folder, even when they aren't mentioned in Markdown. Review the full plan. Hidden directories, unsupported types, symlinks, sensitive-looking names and conflicts can block copying. Referenced sibling skills can include optional helpers. ZIP export includes detected references only. The filename filters do not inspect file contents for secrets.

## Verification

Run `python3 -m unittest -v` and `node test_web.cjs` (tested with Node 24). The suite exercises cyclic dependencies, auxiliary files, local edits, lock gaps, write failures, repeated sync, and ZIP interoperability. The demo uses original synthetic skills. Local tests on 11 Google Workspace skill documents exercised both Drive and Gmail dependency graphs without running the Google CLI.

Motivating reports include [Vercel skills #683](https://github.com/vercel-labs/skills/issues/683), [#1138](https://github.com/vercel-labs/skills/issues/1138) and [Codex #31592](https://github.com/openai/codex/issues/31592). Some reports are historical. See [Vercel's commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) for registry restoration. SkillTrail focuses on comparing and recovering copies that already exist locally.

## Package a skill in your browser

[Download SkillTrail](https://github.com/MoTaher77/SkillTrail/raw/refs/heads/main/docs/index.html) and open the HTML file locally. Choose **Try a collection**. The brief example pulls in a nested guide and a shared skill. Switch to draft to see why export is blocked.

For real projects, open a GitHub source ZIP and select a SKILL.md. Review the paths, then download the checked ZIP. The browser reopens the output and follows the links again. Original layout preserves the source paths. Destination cards map a named skill and its linked siblings into a project layout, stripping the repository wrapper. Unpack to a fresh directory and keep the relative layout. The text editor below is a separate direct-link check. It never changes your ZIP.

## Build a checked ZIP from disk

```sh
python3 skilltrail.py examples format --json
python3 skilltrail.py examples format --bundle format.zip
python3 -m zipfile -l format.zip
```

The example includes format/SKILL.md and shared/SKILL.md. The CLI repeats its audit in an isolated directory and tests ZIP integrity before writing. Broken links block packaging. Existing destinations are never overwritten. Use a static trusted checkout. Inspect the JSON file list before exporting.

**Limits.** Both packers include only detected local references, including optional links. Dynamic imports, code fences, setup requirements, permissions and unlinked licenses may be missed. Review private content and redistribution rights before sharing. Common sensitive filenames, hidden files, symlinks and unsupported extensions can block export. Filename rules cannot detect secrets in file contents. A successful export only checks detected paths and archive integrity. Neither tool runs the skill.

Up to 500 selected files and 25 MB combined, with 2 MB per Markdown document. The browser accepts single-volume UTF-8 ZIPs up to 40 MB and 12,000 entries, with stored or deflate compression. Use a modern browser with DecompressionStream support. Browser exports omit executable bits. Browser and CLI parsers may differ on complex Markdown.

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

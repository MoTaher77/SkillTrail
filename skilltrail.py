"""SkillTrail — trace the local files an agent skill needs, without running it."""
import argparse
import io
import tempfile
import unicodedata
import zipfile
import json
import difflib
import posixpath
import re
import sys
from collections import deque
from html import escape
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r'\]\(\s*(?:<([^>]+)>|((?:[^\s()]|\([^()]*\))+))(?:\s+"[^"]*")?\s*\)')
BARE = re.compile(r'(?<![\w/.:~-])((?:(?:\.\.?/)+|(?:references|scripts|assets)/)[\w./+@-]+\.[\w-]+(?:#[\w-]+)?)')


def references(body):
    fence = None
    for number, line in enumerate(body.splitlines(), 1):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            tag = marker[1]
            if not fence:
                fence = tag
            elif tag.startswith(fence):
                fence = None
            continue
        if fence:
            continue
        for match in LINK.finditer(line):
            yield number, match[1] or match[2]
        rest = LINK.sub(' ', line)
        rest = re.sub(r'\b[\w+.-]+://[^\s`]+', ' ', rest)
        for match in BARE.finditer(rest):
            yield number, match[1]


def resolve(root, base, path):
    parts = list(base.parts)
    for part in Path(path).parts:
        if part == '..':
            if not parts:
                return None, 'outside'
            parts.pop()
        else:
            parts.append(part)
    current = root
    changed = False
    for part in parts:
        if not current.is_dir():
            return Path(*parts), 'missing'
        names = [p.name for p in current.iterdir()]
        if part not in names:
            similar = [n for n in names if n.casefold() == part.casefold()]
            if len(similar) != 1:
                return Path(*parts), 'missing'
            part = similar[0]
            changed = True
        current = current / part
        if is_link(current):
            return Path(*parts), 'symlink'
    return current.relative_to(root), 'case' if changed else 'ok'


def audit(root, skill):
    root = Path(root).resolve(strict=True)
    if not skill or skill in ('.', '..') or Path(skill).name != skill:
        raise ValueError('Choose a direct child folder by name')
    entry = Path(skill, 'SKILL.md')
    if resolve(root, Path(), str(entry))[1] != 'ok':
        raise ValueError(f'Expected {entry} with exact spelling and no symlinks')
    queue = deque([(entry, [str(entry)])])
    visited, files, extras, rows = set(), set(), set(), []
    while queue:
        source, chain = queue.popleft()
        if source in visited:
            continue
        visited.add(source)
        file = root / source
        if not file.is_file() or file.stat().st_size > 2_000_000:
            raise ValueError(f'Expected a regular Markdown file up to 2 MB: {source}')
        files.add(str(source))
        body = file.read_text(encoding='utf-8-sig')
        lines = body.splitlines()
        for line, raw in references(body):
            prerequisite = bool(re.search(r'(?i)\bprerequisites?\b', lines[line-1]))
            path = unquote(re.split('[?#]', raw)[0])
            if not path or re.match(r'^(?:[\w+.-]{2,}:|//)', path):
                continue
            if re.match(r'^(?:/|[A-Za-z]:)', path) or '\\' in path or '\x00' in path:
                target, status = None, 'nonportable'
            else:
                target, status = resolve(root, source.parent, path)
            if status in ('ok', 'case'):
                if not (root / target).is_file():
                    status = 'directory'
                else:
                    files.add(str(target))
                    if target.parts[0] != skill:
                        extras.add(target.parts[0])
                        if status == 'ok':
                            status = 'external'
                    if target.suffix.lower() in ('.md', '.markdown'):
                        queue.append((target, chain + [str(target)]))
            rows.append(dict(source=str(source), line=line, link=raw,
                             target=str(target) if target is not None else None,
                             status=status, chain=chain, prerequisite=prerequisite))
    errors = sum(r['status'] not in ('ok', 'external') for r in rows)
    return dict(skill=skill, files=sorted(files), referenced_siblings=sorted(extras),
                prerequisite_links=sorted({r['link'] for r in rows if r['prerequisite']}),
                errors=errors, standalone=not errors and not extras, links=rows)


HINT = dict(external='Check whether this sibling is needed for your workflow.',
            missing='Restore the file or correct the link.', case='Match the spelling shown below.',
            outside='Move this dependency inside the collection.', symlink='Review manually. Link skipped.',
            nonportable='Use a relative path.', directory='Point to a specific file.', ok='Resolved.')


def report(data):
    def e(value):
        return escape(str(value))
    rows = []
    for row in data['links']:
        status = row['status']
        rows.append(f"""<article data-state="{status}"><b>{status.upper()}</b>
        <div><small>{e(' → '.join(row['chain']))} · L{row['line']}{' · PREREQUISITE' if row['prerequisite'] else ''}</small>
        <h3 dir="auto">{e(row['link'])}</h3>{HINT[status]}
        <code>{e(row['target'] or '')}</code></div></article>""")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SkillTrail / {e(data['skill'])}</title>
<style>
*{{box-sizing:border-box}}body{{background:#f4f6f9;color:#14283a;margin:0;font:16px/1.5 system-ui;overflow-wrap:anywhere}}
main{{margin:auto;max-width:920px;padding:26px 5%}}header,nav,section{{display:flex;align-items:center;justify-content:space-between;gap:8px}}
header{{font-weight:800;font-size:21px}}small,footer{{color:#566a7b;font-size:13px;font-weight:500}}
aside{{background:#10273a;color:white;padding:26px;margin:26px 0;border-radius:20px}}h1{{margin:6px 0 20px;font-size:clamp(24px,5vw,40px);line-height:1.2}}
strong{{display:block;font-size:26px;color:#67ebcb}}section{{font-size:14px}}aside span{{color:#9edbff;font:15px monospace}}
article,details{{background:white;border:1px solid #dfe5eb;padding:18px;border-radius:14px;margin:10px 0}}
article{{display:grid;grid-template-columns:112px 1fr;gap:8px}}b{{color:#ae3a27;font-size:12px;letter-spacing:1px}}
[data-state=external] b{{color:#835500}}[data-state=ok] b{{color:#067358}}h3{{margin:4px 0;font:600 16px monospace}}
code{{display:block;color:#426280;margin-top:6px}}select{{padding:8px;border-radius:8px;background:white;color:inherit}}
summary{{cursor:pointer;font-weight:650}}footer{{margin-top:24px}}@media(max-width:570px){{article{{display:block}}header small{{font-size:11px}}}}
</style><main><header>↳ SkillTrail <small>OFFLINE / 0.5.0</small></header>
<aside><span>{e(data['skill'])}/SKILL.md</span><h1>{'No detected blockers' if data['standalone'] else 'Needs attention before sharing'}</h1>
<section><div><strong>{len(data['files'])}</strong>Files</div><div><strong>{len(data['referenced_siblings'])}</strong>Siblings</div><div><strong>{data['errors']}</strong>Issues</div></section></aside>
<details><summary>Referenced files · {len(data['files'])}</summary>
{''.join('<code>'+e(x)+'</code>' for x in data['files'])}</details>
<nav><h2>Link trail</h2><select aria-label="Filter links" onchange="for(const a of document.querySelectorAll('article'))a.style.display=this.value==='all'||this.value===a.dataset.state?'':'none'">
<option value="all">All links</option>{''.join(f'<option>{s}</option>' for s in sorted(set(r['status'] for r in data['links'])))}</select></nav>
{''.join(rows) or 'No local links detected.'}
<footer>SkillTrail · Mohammed Taher · Static checks only. Dynamic paths and anchors are not verified.</footer></main></html>"""


def case_patch(root, data):
    """Emit only unambiguous ASCII path edits. Never edit the original files."""
    changes = {}
    for row in data['links']:
        if row['status'] != 'case':
            continue
        source, raw = row['source'], row['link']
        path = re.split('[?#]', raw)[0]
        if not all(re.fullmatch(r'[a-zA-Z0-9._/-]+', x)
                   for x in (source, path, row['target'])):
            continue
        fixed = posixpath.relpath(row['target'], posixpath.dirname(source))
        if path.startswith('./'):
            fixed = './' + fixed
        if path.lower() != fixed.lower():
            continue
        changes.setdefault(source, []).append((row['line'] - 1, raw, fixed + raw[len(path):]))
    for source, edits in changes.items():
        before = (Path(root) / source).read_bytes().decode('utf-8').splitlines(True)
        after = before.copy()
        for index, old, new in edits:
            if after[index].count(old) == 1:
                after[index] = after[index].replace(old, new)
        for part in difflib.unified_diff(before, after, 'a/' + source, 'b/' + source):
            yield part
            if not part.endswith('\n'):
                yield '\n\\ No newline at end of file\n'


ALLOWED = set('md markdown txt csv tsv json yaml yml toml xml html css js mjs cjs ts tsx jsx py sh ps1 rb go rs sql j2 svg png jpg jpeg webp gif pdf'.split())


def check_member(name, seen):
    """Reject ambiguous, sensitive-looking and non-portable archive entries."""
    for part in name.split('/'):
        if (not part or part.startswith('.') or part.endswith((' ', '.'))
                or re.search(r'[\x00-\x1f<>:"\\|?*]', part)
                or re.match(r'(?i)^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\.|$)', part)
                or re.search(r'(?i)(^|[_. -])(secrets?|credentials?|tokens?|passwords?|private[-_]?key)([_. -]|$)', part)):
            raise ValueError(f'Excluded path: {name!r}')
    if Path(name).suffix.lower()[1:] not in ALLOWED:
        raise ValueError(f'Unsupported file type: {name!r}')
    for i in range(1, len(name.split('/')) + 1):
        prefix = '/'.join(name.split('/')[:i])
        key = unicodedata.normalize('NFC', prefix).casefold()
        if seen.setdefault(key, prefix) != prefix:
            raise ValueError(f'Case or Unicode collision: {name!r}')


def bundle(root, data, destination):
    if data['errors']:
        raise ValueError('Resolve broken or ambiguous references before packing')
    if len(data['files']) > 500:
        raise ValueError('More than 500 files')
    root = Path(root).resolve(strict=True)
    total, seen = 0, {}
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as temp, zipfile.ZipFile(buf, 'w') as archive:
        for local in data['files']:
            name = Path(local).as_posix()
            check_member(name, seen)
            file = root / local
            if resolve(root, Path(), local)[1] != 'ok' or not file.is_file():
                raise ValueError(f'File changed: {name!r}')
            total += file.stat().st_size
            if total > 25_000_000:
                raise ValueError('Bundle exceeds 25 MB')
            payload = file.read_bytes()
            if len(payload) != file.stat().st_size:
                raise ValueError('Source changed during scan')
            copy = Path(temp, local)
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(payload)
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100755 if file.stat().st_mode & 0o111 else 0o100644) << 16
            archive.writestr(info, payload)
        if audit(temp, data['skill']) != data:
            raise ValueError('Isolated audit differs from source. Recheck files.')
    with zipfile.ZipFile(buf) as archive:
        if archive.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
    with Path(destination).open('xb') as output:
        output.write(buf.getbuffer())
    return dict(path=str(destination), bytes=buf.tell(), files=len(data['files']), checked=True)


# Project-local layouts. Cursor can also use the shared .agents location.
LAYOUTS = {'agents': '.agents/skills', 'claude': '.claude/skills', 'cursor': '.cursor/skills'}


def portable_key(value):
    return unicodedata.normalize('NFC', value).casefold()


def is_link(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def checked_path(root, relative):
    current = root
    for part in Path(relative).parts:
        if part in ('', '.', '..') or Path(part).anchor:
            raise ValueError(f'Unsafe component: {part!r}')
        if current.exists():
            if not current.is_dir():
                raise ValueError(f'Not a directory: {current.name!r}')
            if any(p.name != part and portable_key(p.name) == portable_key(part)
                   for p in current.iterdir()):
                raise ValueError(f'Path spelling conflict: {part!r}')
        current = current / part
        if is_link(current):
            raise ValueError(f'Linked path, review manually: {current.name!r}')
    return current


def fingerprint(file):
    import hashlib
    if is_link(file) or not file.is_file() or file.stat().st_size > 25_000_000:
        raise ValueError(f'Unsupported file: {file.name!r}')
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inventory(folder):
    """Include sidecar files even when paths are constructed at runtime."""
    pending = [folder]
    files, seen = {}, {}
    total = 0
    while pending:
        for path in sorted(pending.pop().iterdir()):
            name = path.relative_to(folder).as_posix()
            if is_link(path) or len(path.relative_to(folder).parts) > 30:
                raise ValueError(f'Linked or deeply nested entry: {name!r}')
            if path.is_dir():
                if path.name.startswith('.'):
                    raise ValueError(f'Hidden directory: {name!r}')
                pending.append(path)
                continue
            check_member(name, seen)
            total += path.stat().st_size
            if len(files) >= 500 or total > 25_000_000:
                raise ValueError('Skill exceeds 500 files or 25 MB')
            files[name] = fingerprint(path)
    if 'SKILL.md' not in files:
        raise ValueError('Missing SKILL.md')
    return files


def delta(left, right):
    return dict(added=sorted(right.keys() - left.keys()),
                removed=sorted(left.keys() - right.keys()),
                changed=sorted(k for k in left.keys() & right.keys() if left[k] != right[k]))


def diagnose(root):
    entries, warnings, declared = {}, [], {}
    for agent, relative in LAYOUTS.items():
        try:
            base = checked_path(root, relative)
            if not base.exists():
                continue
            for folder in sorted(base.iterdir()):
                if folder.name.startswith('.'):
                    continue
                try:
                    if is_link(folder):
                        target = folder.resolve(strict=True)
                        if target not in [root / loc / folder.name for loc in LAYOUTS.values()]:
                            raise ValueError('Link points outside recognized layouts')
                        if not target.is_dir() or not (target / 'SKILL.md').is_file() or is_link(target / 'SKILL.md'):
                            raise ValueError('Linked skill has no regular SKILL.md')
                        record = dict(status='linked', target=target.relative_to(root).as_posix())
                    elif folder.is_dir():
                        files = inventory(folder)
                        scan = audit(base, folder.name)
                        broken = [f"{r['source']}:{r['line']} {r['link']}" for r in scan['links']
                                  if r['status'] not in ('ok', 'external')]
                        record = dict(status='broken' if broken else 'present', files=files, issues=broken)
                        body = (folder/'SKILL.md').read_text(encoding='utf-8-sig')
                        if body.startswith('---\n'):
                            header = body.split('\n---', 1)[0]
                            match = re.search(r'^name:[ \t]*([a-z0-9_-]+)[ \t]*$', header, re.M | re.I)
                            if match:
                                declared.setdefault(portable_key(match[1]), set()).add(folder.name)
                    else:
                        continue
                except (ValueError, OSError, RuntimeError) as exc:
                    record = dict(status='blocked', reason=str(exc))
                entries.setdefault(folder.name, {})[agent] = record
        except (OSError, ValueError) as exc:
            warnings.append(f'{agent}: {exc}')
    for label, folders in declared.items():
        if len(folders) > 1:
            warnings.append(f'Duplicate declared name {label!r}: {sorted(folders)!r}')
    locked = set()
    for path in ['skills-lock.json', '.agents/.skill-lock.json']:
        try:
            file = checked_path(root, path)
            if not file.exists():
                continue
            if not file.is_file() or file.stat().st_size > 2_000_000:
                raise ValueError('Expected regular lock file up to 2 MB')
            info = json.loads(file.read_text(encoding='utf-8-sig'))
            if not isinstance(info, dict) or not isinstance(info.get('skills'), dict):
                raise ValueError('Expected a skills object')
            locked.update(info['skills'])
        except (ValueError, OSError, RecursionError) as exc:
            warnings.append(f'{path}: {exc}')
    rows = []
    for name in sorted(set(entries) | locked):
        copies = entries.get(name, {})
        baseline = next((k for k in LAYOUTS if 'files' in copies.get(k, {})), None)
        first = copies[baseline]['files'] if baseline else {}
        for agent, info in copies.items():
            if 'files' in info:
                files = info.pop('files')
                if files != first:
                    info['diff'] = delta(first, files)
                    if info['status'] == 'present':
                        info['status'] = 'different'
                info['count'] = len(files)
        for agent in LAYOUTS:
            copies.setdefault(agent, {'status': 'missing'})
        suggestion = None
        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', name):
            states = {k: v['status'] for k, v in copies.items()}
            if states['agents'] == 'present' and states['claude'] == 'missing':
                suggestion = f'skilltrail sync {name} --to claude'
            elif states['claude'] == 'present' and states['agents'] == 'missing':
                suggestion = f'skilltrail sync {name} --from claude --to agents'
        rows.append(dict(name=name, locked=name in locked, baseline=baseline, copies=copies, preview=suggestion))
    return dict(skills=rows, warnings=warnings)


def plan_sync(root, source, target, skill):
    if source == target:
        raise ValueError('Choose two different layouts')
    src = checked_path(root, LAYOUTS[source])
    dst = checked_path(root, LAYOUTS[target])
    if not re.fullmatch(r'[\w][\w.-]*', skill) or skill.endswith('.'):
        raise ValueError('Expected one skill folder name')
    scan = audit(src, skill)
    if scan['errors']:
        raise ValueError('Resolve broken source references before copying. Run doctor.')
    names = sorted({Path(x).parts[0] for x in scan['files']})
    selected, conflicts, seen = {}, [], {}
    total = 0
    for name in names:
        folder = checked_path(src, name)
        if not (folder / 'SKILL.md').is_file():
            raise ValueError(f'Non-skill sibling {name!r}. Use --bundle for this layout.')
        for part, digest in inventory(folder).items():
            rel = f'{name}/{part}'
            check_member(rel, seen)
            total += (src/rel).stat().st_size
            if total > 25_000_000 or len(selected) >= 500:
                raise ValueError('Plan exceeds 500 files or 25 MB')
            output = checked_path(dst, rel)
            if output.exists():
                status = 'same' if fingerprint(output) == digest else 'conflict'
            else:
                status = 'create'
            if status == 'conflict':
                conflicts.append(rel)
            selected[rel] = dict(status=status, digest=digest)
    return dict(source=source, target=target, skill=skill, folders=names,
                files=selected, conflicts=conflicts, applied=False)


def apply_sync(root, plan):
    if plan['conflicts']:
        raise ValueError('Conflicting destination files')
    src = LAYOUTS[plan['source']]
    dst = LAYOUTS[plan['target']]
    created, dirs = [], []
    try:
        # Publish entry points last. Existing files are never opened for writing.
        for rel, item in sorted(plan['files'].items(), key=lambda pair: pair[0].endswith('/SKILL.md')):
            if item['status'] != 'create':
                continue
            file = checked_path(root, f'{src}/{rel}')
            if fingerprint(file) != item['digest']:
                raise ValueError(f'Source changed: {rel!r}')
            dest = checked_path(root, f'{dst}/{rel}')
            for parent in reversed(dest.parents):
                if parent.is_relative_to(root) and not parent.exists():
                    parent.mkdir()
                    dirs.append(parent)
            with dest.open('xb') as handle:
                created.append((dest, dest.stat()))
                handle.write(file.read_bytes())
            if file.stat().st_mode & 0o111:
                dest.chmod(0o755)
        after = plan_sync(root, plan['source'], plan['target'], plan['skill'])
        if (after['files'].keys() != plan['files'].keys()
                or any(item['status'] != 'same' or item['digest'] != plan['files'][rel]['digest']
                       for rel, item in after['files'].items())
                or audit(root/dst, plan['skill'])['errors']):
            raise ValueError('Verification failed')
        plan['applied'] = True
    except BaseException:
        for path, original in reversed(created):
            try:
                if not is_link(path) and path.stat().st_ino == original.st_ino:
                    path.unlink()
            except OSError:
                pass
        for path in reversed(dirs):
            try:
                path.rmdir()
            except OSError:
                pass
        raise


def workspace_cli():
    parser = argparse.ArgumentParser(description='Compare and repair local skill layouts')
    parser.add_argument('action', choices=['doctor', 'sync'])
    parser.add_argument('--root', type=Path, default=Path.cwd(), help='Project folder or explicit home directory')
    parser.add_argument('--json', action='store_true')
    if sys.argv[1] == 'sync':
        parser.add_argument('skill')
        parser.add_argument('--from', dest='source', choices=LAYOUTS, default='agents')
        parser.add_argument('--to', dest='target', choices=LAYOUTS, required=True)
        parser.add_argument('--apply', action='store_true', help='Create missing files only')
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError('Expected a directory')
        if args.action == 'doctor':
            data = diagnose(root)
            failed = bool(data['warnings'])
            if not args.json:
                print('Skill | agents | claude | cursor')
            for row in data['skills']:
                states = [row['copies'][k]['status'] for k in LAYOUTS]
                failed |= any(x in ('different', 'broken', 'blocked') for x in states) or all(x == 'missing' for x in states)
                if not args.json:
                    print(repr(row['name']), *states, sep=' | ')
                    for agent, info in row['copies'].items():
                        for key in ('issues', 'diff', 'reason', 'target'):
                            if info.get(key):
                                print(f"  {agent} {key}: {info[key]!r}")
                    if row['preview']:
                        print('  Preview from this root:', row['preview'])
                    if all(x == 'missing' for x in states):
                        print('  Lock entry without a local copy')
            if not args.json:
                for warning in data['warnings']:
                    print(f'Warning: {warning!r}')
                print('Folder inventory only. Cursor can use agents. Missing optional layouts are normal.')
        else:
            data = plan_sync(root, args.source, args.target, args.skill)
            failed = bool(data['conflicts'])
            if args.apply and not failed:
                apply_sync(root, data)
            if not args.json:
                print(f"{LAYOUTS[args.source]} -> {LAYOUTS[args.target]}")
                for rel, info in data['files'].items():
                    print(f"{info['status']:10} {rel!r}")
                print('Blocked. No writes.' if failed else 'Verified.' if data['applied'] else 'Preview only. Review all files before --apply.')
        if args.json:
            print(json.dumps(data, indent=2))
        return int(failed)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


def main():
    if len(sys.argv) > 1 and (sys.argv[1] == 'sync' or
                              (sys.argv[1] == 'doctor' and (len(sys.argv) == 2 or sys.argv[2].startswith('-')))):
        return workspace_cli()
    parser = argparse.ArgumentParser(description=__doc__, epilog='Also: skilltrail doctor --help | skilltrail sync --help')
    parser.add_argument('collection', type=Path)
    parser.add_argument('skill')
    parser.add_argument('--bundle', type=Path, help='Create a checked ZIP of reachable files')
    parser.add_argument('--patch', type=Path, help='Write a reviewable case-fix diff')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--html', type=Path, help='Create a new offline report')
    parser.add_argument('--strict', action='store_true', help='Fail for sibling dependencies too')
    args = parser.parse_args()
    try:
        data = audit(args.collection, args.skill)
        if args.bundle and args.strict and data['referenced_siblings']:
            raise ValueError('Strict mode excludes siblings. Omit --strict to include them.')
        if args.bundle and not data['errors']:
            data['bundle'] = bundle(args.collection, data, args.bundle)
        if args.patch:
            with args.patch.open('x', encoding='utf8', newline='') as patch:
                patch.writelines(case_patch(args.collection, data))
        if args.html:
            with args.html.open('x', encoding='utf8') as out:
                out.write(report(data))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(data, ensure_ascii=True, indent=2))
    else:
        print(f"{len(data['files'])} files | {data['errors']} issues | siblings: {data['referenced_siblings']!r}")
        if args.bundle:
            print(f'Checked bundle: {args.bundle}' if 'bundle' in data else 'Bundle blocked by unresolved links')
        for row in data['links']:
            if row['status'] != 'ok':
                label = 'prerequisite' if row['prerequisite'] else 'reference'
                print(f"{row['status']:12} {label:12} {row['source']!r}:{row['line']} {row['link']!r} -> {row['target']!r}")
    return int(bool(data['errors'] or (args.strict and data['referenced_siblings'])))


if __name__ == '__main__':
    sys.exit(main())

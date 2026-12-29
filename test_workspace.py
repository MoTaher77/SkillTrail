import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skilltrail import apply_sync, diagnose, plan_sync


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/'.agents/skills'
        self.dst = self.root/'.claude/skills'
        self.write(self.src/'one/SKILL.md', 'Read [guide](references/start.md)')
        self.write(self.src/'one/references/start.md', 'Read ../../two/SKILL.md')
        self.write(self.src/'two/SKILL.md', 'Read ../one/SKILL.md')
        self.write(self.src/'one/scripts/run.py', 'raise Exception("never run")')
        self.write(self.src/'three/SKILL.md', 'Unrelated')

    def write(self, file, text):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding='utf8')

    def cli(self, *args):
        return subprocess.run([sys.executable, str(Path(__file__).with_name('skilltrail.py')),
                               *args,'--root', str(self.root)], text=True, capture_output=True)

    def plan(self):
        return plan_sync(self.root, 'agents', 'claude', 'one')

    def test_preview_never_writes(self):
        result = self.cli('sync','one','--to','claude','--json')
        self.assertEqual(json.loads(result.stdout)['folders'], ['one', 'two'])
        self.assertFalse(self.dst.parent.exists())

    def test_cycle_and_unlinked_sidecar(self):
        apply_sync(self.root, self.plan())
        self.assertTrue((self.dst/'one/scripts/run.py').is_file())
        self.assertFalse((self.dst/'three').exists())
        self.assertEqual({r['status'] for r in self.plan()['files'].values()}, {'same'})
        apply_sync(self.root, self.plan())

    def test_conflict_blocks_every_write(self):
        self.write(self.dst/'two/SKILL.md','local change')
        result = self.cli('sync','one','--to','claude','--apply')
        self.assertEqual(result.returncode,1)
        self.assertFalse((self.dst/'one').exists())
        self.assertEqual((self.dst/'two/SKILL.md').read_text(),'local change')

    def test_partial_target(self):
        self.write(self.dst/'one/SKILL.md',(self.src/'one/SKILL.md').read_text())
        self.write(self.dst/'one/mine.txt','kept')
        apply_sync(self.root, self.plan())
        self.assertEqual((self.dst/'one/mine.txt').read_text(),'kept')

    def test_compare_sidecar(self):
        apply_sync(self.root, self.plan())
        self.write(self.dst/'one/scripts/run.py','changed')
        row=diagnose(self.root)['skills'][0]['copies']['claude']
        self.assertEqual(row['diff']['changed'],['scripts/run.py'])

    def test_linked_target(self):
        self.dst.mkdir(parents=True)
        (self.dst/'one').symlink_to(self.src/'one', target_is_directory=True)
        self.assertEqual(diagnose(self.root)['skills'][0]['copies']['claude']['status'],'linked')
        with self.assertRaises(ValueError):
            self.plan()

    def test_linked_parent(self):
        (self.root/'.claude').symlink_to(self.src.parent, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.plan()

    def test_broken_symlink(self):
        (self.src/'one/scripts/broken').symlink_to(self.root/'gone')
        self.assertEqual(diagnose(self.root)['skills'][0]['copies']['agents']['status'],'blocked')
        with self.assertRaises(ValueError):
            self.plan()

    def test_lock(self):
        self.write(self.root/'skills-lock.json','{"skills":{"absent":{}}}')
        res=self.cli('doctor','--json')
        self.assertEqual(res.returncode,1)
        self.assertTrue(json.loads(res.stdout)['skills'][0]['locked'])

    def test_duplicate(self):
        for name in ['one','two']:
            self.write(self.src/name/'SKILL.md','---\nname: duplicate\n---\n')
        self.assertIn('Duplicate',diagnose(self.root)['warnings'][0])

    def test_changed_during_copy(self):
        plan=self.plan()
        self.write(self.src/'two/SKILL.md','changed')
        with self.assertRaises(ValueError):
            apply_sync(self.root,plan)
        self.assertFalse(self.dst.exists())

    def test_rollback_on_write_error(self):
        plan=self.plan()
        original=Path.open
        def fail(file,*args,**kwargs):
            if file==self.dst/'one/SKILL.md' and args==('xb',):
                raise OSError('disk error')
            return original(file,*args,**kwargs)
        with patch.object(Path,'open',fail),self.assertRaises(OSError):
            apply_sync(self.root,plan)
        self.assertFalse(self.dst.parent.exists())

    def test_missing_reference(self):
        (self.src/'two/SKILL.md').unlink()
        with self.assertRaises(ValueError):
            self.plan()

    def test_bad_path(self):
        for name in ['..','../one','/tmp','bad/name']:
            with self.assertRaises(ValueError):
                plan_sync(self.root,'agents','claude',name)

    def test_no_hidden_sidecars(self):
        self.write(self.src/'one/.env','private')
        with self.assertRaises(ValueError):
            self.plan()

    def test_reverse_sync(self):
        apply_sync(self.root,self.plan())
        plan=plan_sync(self.root,'claude','cursor','one')
        apply_sync(self.root,plan)
        self.assertEqual((self.root/'.cursor/skills/one/SKILL.md').read_bytes(),
                         (self.src/'one/SKILL.md').read_bytes())

    def test_link_to_empty_folder(self):
        self.dst.mkdir(parents=True)
        (self.src/'empty').mkdir()
        (self.dst/'empty').symlink_to(self.src/'empty',target_is_directory=True)
        report=diagnose(self.root)
        row=next(row for row in report['skills'] if row['name']=='empty')
        self.assertEqual(row['copies']['claude']['status'],'blocked')

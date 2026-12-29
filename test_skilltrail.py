import tempfile
import unittest
from pathlib import Path
from skilltrail import audit, report


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.entry = self.root / 'drive/SKILL.md'
        self.entry.parent.mkdir()

    def scan(self, body):
        self.entry.write_text(body, encoding='utf8')
        return audit(self.root, 'drive')

    def test_selective_install(self):
        result = self.scan('Read `../gws-shared/SKILL.md` before use.')
        self.assertEqual(result['errors'], 1)
        self.assertEqual(result['links'][0]['target'], 'gws-shared/SKILL.md')

    def test_cycle(self):
        (self.root/'other').mkdir()
        (self.root/'other/SKILL.md').write_text('[back](../drive/SKILL.md)')
        result = self.scan('../other/SKILL.md')
        self.assertEqual(len(result['links']), 2)
        self.assertEqual(result['referenced_siblings'], ['other'])
        self.assertFalse(result['standalone'])

    def test_unicode(self):
        (self.entry.parent/'دليل عربي.md').touch()
        self.assertTrue(self.scan('[guide](دليل%20عربي.md#part)')['standalone'])

    def test_examples(self):
        data = audit(Path(__file__).parent/'examples', 'publish')
        self.assertEqual(data['referenced_siblings'], ['format','shared'])
        self.assertEqual([r['status'] for r in data['links']], ['external','ok','external','case','missing'])

    def test_skip(self):
        self.assertFalse(self.scan('~~~\n../ghost/SKILL.md\n~~~\nhttps://site/references/x.md [x](https://site)')['links'])

    def test_escape(self):
        self.assertEqual(self.scan('[x](%2e%2e/../file.md)')['links'][0]['status'], 'outside')

    def test_escaped_report(self):
        self.assertNotIn('<script>alert', report(self.scan('[x](%3Cscript%3Ealert.md)')))

    def test_symlink(self):
        (self.entry.parent/'jump').symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.scan('[x](jump/drive/SKILL.md)')['links'][0]['status'],'symlink')

    def test_nested(self):
        (self.entry.parent/'a.md').write_text('[x](lost.md)')
        result = self.scan('[a](a.md)')
        self.assertEqual(result['links'][1]['chain'], ['drive/SKILL.md','drive/a.md'])

    def test_bad_entry(self):
        with self.assertRaises(ValueError):
            audit(self.root, '..')

    def test_prerequisite(self):
        data = self.scan('**PREREQUISITE:** Read ../base/SKILL.md\n[helper](../help/SKILL.md)')
        self.assertEqual(data['prerequisite_links'], ['../base/SKILL.md'])

    def test_patch(self):
        from skilltrail import case_patch
        (self.entry.parent/'more.md').touch()
        body = '[guide](More.md#help)'
        diff = ''.join(case_patch(self.root, self.scan(body)))
        self.assertIn('+[guide](more.md#help)', diff)
        self.assertEqual(self.entry.read_text(), body)

    def test_patch_ambiguous(self):
        from skilltrail import case_patch
        (self.entry.parent/'more.md').touch()
        self.assertFalse(list(case_patch(self.root, self.scan('[More.md](More.md)'))))

    def test_drive_letter(self):
        self.assertEqual(self.scan('[guide](C:/foo.md)')['links'][0]['status'], 'nonportable')

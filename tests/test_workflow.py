from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/bid-copilot/scripts'
sys.path.insert(0, str(ROOT / 'tools'))
import build

class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ('采购依据','参考资料'):
            (self.root / name).mkdir()
        self.source = self.root / '采购依据/要求.md'
        self.source.write_text('模拟要求',encoding='utf8')
        self.out = self.root / '03-技术标成果'
        self.call('bid','init')

    def call(self, script, action, *args, code=0):
        result = subprocess.run([sys.executable, str(SCRIPTS / (script+'.py')), action, str(self.root), *args],
                                capture_output=True, encoding='utf8')
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout

    def test_roundtrip(self):
        doc = self.out / '03-技术标/样稿.md'
        doc.write_text('第一稿',encoding='utf8')
        record = self.root / 'round.json'
        record.write_text(json.dumps(dict(基于='R00000',阶段='模拟',变更='初稿',核验='未审核',
            下一步='复核',审阅=['03-技术标/样稿.md'])),encoding='utf8')
        self.call('rounds','save','--record',record)
        self.call('rounds','save','--record',record,code=1)
        doc.write_text('第二稿',encoding='utf8')
        self.assertIn('修改 03-技术标/样稿.md', self.call('rounds','status'))
        self.call('rounds','recover','--round','R00001')
        old = next(self.out.glob('06-协作记录/恢复-*/03-技术标/样稿.md'))
        self.assertEqual(old.read_text(encoding='utf8'),'第一稿')
        self.assertEqual(doc.read_text(encoding='utf8'),'第二稿')

    def test_changed_input(self):
        self.source.write_text('模拟澄清',encoding='utf8')
        self.call('bid','check',code=1)
        self.assertIn('输入已变化',(self.out/'04-质检/关联检查.md').read_text(encoding='utf8'))

    def test_package(self):
        original = (build.SOURCE / 'SKILL.md').read_bytes()
        archive = build.build(self.root)
        first = archive.read_bytes()
        self.assertEqual(first,build.build(self.root).read_bytes())
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()),set(build.FILES))
            self.assertIn(b'slug: bid-copilot-cn',z.read('SKILL.md'))
        self.assertEqual(original,(build.SOURCE / 'SKILL.md').read_bytes())
        self.assertNotIn(b'slug:',original)

"""Build a local SkillHub archive. No network calls or publishing."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import hashlib
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'skills' / 'bid-copilot'
FILES = (
    'SKILL.md', 'references/design.md', 'references/delivery.md',
    'references/prototype.md', 'references/rounds.md',
    'scripts/bid.py', 'scripts/derive.py', 'scripts/rounds.py',
)

def build(dest):
    version = (ROOT / 'VERSION').read_text().strip()
    if not re.fullmatch(r'(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}', version):
        raise ValueError('VERSION must be X.Y.Z')
    payload = {}
    for name in FILES:
        file = SOURCE / name
        if file.is_symlink() or not file.resolve().is_relative_to(SOURCE.resolve()):
            raise ValueError(name)
        data = file.read_bytes()
        if name == 'SKILL.md':
            source = data.decode('utf-8')
            if not source.startswith('---\nname: bid-copilot\n'):
                raise ValueError('Check SKILL.md frontmatter')
            meta = ('slug: bid-copilot-cn\n'
                    f'version: {version}\n'
                    'homepage: https://github.com/candyzty/bid-copilot\n'
                    'displayName: Bid Copilot 投标协作助手\n'
                    'summary: 从采购依据和参考资料制作技术标、交互原型和数据设计，支持跨会话审阅与版本恢复。\n')
            data = (source[:4] + meta + source[4:]).encode()
        payload[name] = data
    dest.mkdir(exist_ok=True, parents=True)
    package = dest / f'bid-copilot-cn-{version}.zip'
    with ZipFile(package, 'w') as z:
        for name, data in payload.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED)
    with ZipFile(package) as z:
        if z.testzip() or any(z.read(n) != b for n,b in payload.items()):
            raise ValueError('Archive check failed')
    checksum = hashlib.sha256(package.read_bytes()).hexdigest()
    package.with_suffix('.zip.sha256').write_text(f'{checksum}  {package.name}\n', encoding='utf-8')
    return package

if __name__ == '__main__':
    print(build(ROOT / 'dist'))

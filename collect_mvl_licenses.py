"""Collect local build evidence for the MVL 1.1 Windows licence review.
Run from the existing build environment. Does not install or modify MVL.
"""
from pathlib import Path
from importlib import metadata
import json
import platform
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / 'dist' / 'MagmaViscoLab'
BUILD = ROOT / 'build'
OUT = ROOT / 'MVL_license_audit.zip'
if not BUNDLE.is_dir() or not (BUNDLE / 'MagmaViscoLab.exe').is_file():
    raise SystemExit('Missing dist/MagmaViscoLab/MagmaViscoLab.exe. Place this script in the Windows build project, not the GitHub clone.')


def is_notice(path):
    p = Path(path)
    terms = [v.lower() for v in p.parts]
    name = p.name.lower()
    return (any(v in ('licenses', 'licences', 'license', 'licence') for v in terms[:-1])
            or name.startswith(('license', 'licence', 'copying', 'copyright', 'notice', 'third_party', 'third-party', 'thirdparty', 'credits', 'lgpl', 'gpl-'))
            or name in ('about_credits.html', 'qt_attribution.json', 'qt_attributions.json'))


def clean(text):
    for p, label in [(ROOT, '<PROJECT>'), (Path(sys.base_prefix), '<PYTHON>'), (Path.home(), '<HOME>')]:
        text = re.sub(re.escape(str(p)), lambda _: label, text, flags=re.IGNORECASE)
    return text


skipped = []
count = 0
seen = set()
with zipfile.ZipFile(OUT, 'w', compression=zipfile.ZIP_DEFLATED) as z:
    def add_notice(path, arc):
        global count
        arc = str(arc).replace('\\', '/')
        if arc in seen:
            return
        if not path.is_file():
            skipped.append(f'Missing: {arc}')
            return
        if path.stat().st_size > 16 * 1024 * 1024:
            skipped.append(f'Over 16 MiB: {arc}')
            return
        try:
            z.write(path, arc)
            seen.add(arc)
            count += 1
        except OSError as e:
            skipped.append(f'Cannot read {arc}: {type(e).__name__}')

    z.writestr('environment.txt', f'Python: {sys.version}\nPlatform: {platform.platform()}\n')
    files = sorted(p for p in BUNDLE.rglob('*') if p.is_file())
    z.writestr('bundle_files.tsv', 'Relative path\tBytes\n' + '\n'.join(f'{p.relative_to(BUNDLE).as_posix()}\t{p.stat().st_size}' for p in files))
    for p in files:
        rel = p.relative_to(BUNDLE)
        if is_notice(rel):
            add_notice(p, Path('bundle_notices') / rel)
    packages = []
    for d in sorted(metadata.distributions(), key=lambda d: (d.metadata.get('Name') or '').lower()):
        name = d.metadata.get('Name') or 'unknown'
        safe = re.sub(r'[^A-Za-z0-9._-]', '_', name + '-' + d.version)
        packages.append({'name': name, 'version': d.version,
                         'license_expression': d.metadata.get('License-Expression'),
                         'license': d.metadata.get('License'),
                         'license_files': d.metadata.get_all('License-File') or [],
                         'license_classifiers': [v for v in d.metadata.get_all('Classifier', []) if v.startswith('License ::')],
                         'home_page': d.metadata.get('Home-page'),
                         'project_urls': d.metadata.get_all('Project-URL') or []})
        for f in d.files or []:
            rel = Path(str(f))
            if rel.is_absolute() or '..' in rel.parts:
                continue
            if is_notice(rel):
                add_notice(Path(d.locate_file(f)), Path('installed_package_notices') / safe / rel)
    z.writestr('installed_package_metadata.json', json.dumps(packages, indent=2, ensure_ascii=False))
    for p in Path(sys.base_prefix).iterdir():
        if p.is_file() and is_notice(p.name):
            add_notice(p, Path('python_runtime_notices') / p.name)
    # PyInstaller's tables distinguish collected files from installed packages.
    for p in sorted(BUILD.rglob('*.toc')):
        if p.name.startswith(('Analysis-', 'COLLECT-', 'PYZ-', 'PKG-', 'EXE-')):
            z.writestr('pyinstaller_tables/' + p.relative_to(BUILD).as_posix(), clean(p.read_text(encoding='utf-8', errors='replace')))
    for p in sorted(BUILD.rglob('warn-*.txt')):
        z.writestr('pyinstaller_tables/' + p.relative_to(BUILD).as_posix(), clean(p.read_text(encoding='utf-8', errors='replace')))
    for p in (ROOT/'MagmaViscoLab.spec', ROOT/'installer'/'MagmaViscoLab.iss', ROOT/'requirements-windows.txt'):
        if p.is_file():
            z.writestr('build_configuration/' + p.relative_to(ROOT).as_posix(), clean(p.read_text(encoding='utf-8', errors='replace')))
    z.writestr('audit_notes.txt', 'Evidence only; not a legal compliance certificate. Installed packages may not be redistributed. Embedded binary notices and corresponding source obligations require separate review.\n' + f'Notice files collected: {count}\n' + '\n'.join(skipped))
print(f'Created: {OUT}')
print(f'Bundled files: {len(files)} | Installed distributions: {len(packages)} | Notice files: {count}')

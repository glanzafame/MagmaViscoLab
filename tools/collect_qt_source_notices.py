"""Collect upstream Qt/PySide source archives and notice evidence for MVL 1.1.
No code installation or execution from downloaded archives. Sources are retained
locally under build/qt_source_audit. The output ZIP is evidence, not a complete
legal compliance package. Optional --download fetches the listed archives.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import tarfile
import zipfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / 'build' / 'qt_source_audit'
OUT = ROOT / 'MVL_qt_source_notices.zip'
VERSION = '6.12.1'
BASE = f'https://download.qt.io/official_releases/qt/6.12/{VERSION}/submodules/'
URLS = [BASE + f'{module}-everywhere-src-{VERSION}.tar.xz' for module in ('qtbase','qtdeclarative','qtsvg','qtimageformats','qttranslations')]
URLS += [f'https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-{VERSION}-src/pyside-setup-everywhere-src-{VERSION}.zip']


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(1024*1024), b''):
            h.update(data)
    return h.hexdigest()


def is_notice(name, size):
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or size > 16*1024*1024 or not size:
        return False
    s = p.name.lower()
    if p.suffix.lower() in {'.py','.pyc','.cpp','.c','.h','.hpp','.dll','.pyd','.exe','.ttf','.otf','.woff','.woff2','.png','.jpg','.gif','.svg','.pdf','.o','.a','.so'}:
        return False
    return ('licenses' in [part.lower() for part in p.parts[:-1]] or s.startswith(('license','licence','copying','notice','copyright','authors','credits','third-party','third_party')) or s in ('qt_attribution.json','qt_attributions.json','reuse.toml','about_credits.html') or s.endswith(('.spdx.json','.spdx')))


def download(url, path):
    tmp = path.with_suffix(path.suffix + '.part')
    print('Downloading', url, flush=True)
    with urllib.request.urlopen(url, timeout=120) as r, tmp.open('wb') as f:
        while data := r.read(1024*1024):
            f.write(data)
    tmp.replace(path)


def collect(path, out):
    count = 0
    prefix = 'upstream_notices/' + path.name + '/'
    if path.suffix == '.zip':
        with zipfile.ZipFile(path) as src:
            for i in src.infolist():
                if not i.is_dir() and is_notice(i.filename, i.file_size):
                    data = src.read(i)
                    if b'\x00' not in data[:4096]:
                        out.writestr(prefix+i.filename, data); count += 1
    else:
        with tarfile.open(path, 'r|*') as src:
            for i in src:
                if i.isfile() and is_notice(i.name, i.size):
                    f = src.extractfile(i)
                    if f is not None:
                        data = f.read()
                        if b'\x00' not in data[:4096]:
                            out.writestr(prefix+i.name, data); count += 1
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--download', action='store_true')
    args = p.parse_args()
    STORE.mkdir(parents=True, exist_ok=True)
    missing = []
    for url in URLS:
        path = STORE/url.rsplit('/',1)[1]
        if not path.is_file():
            if args.download:
                try: download(url, path)
                except Exception as e:
                    print('Download failed:', type(e).__name__, str(e))
            if not path.is_file(): missing.append(url)
    if missing:
        print('Download missing archives manually into build/qt_source_audit, or retry --download:')
        print('\n'.join(missing))
        raise SystemExit('Source archive collection incomplete.')
    records = []
    temp = OUT.with_suffix('.tmp')
    with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED) as out:
        for url in URLS:
            path = STORE/url.rsplit('/',1)[1]
            print('Reading',path.name, flush=True)
            n = collect(path,out)
            records.append({'archive':path.name,'source_url':url,'bytes':path.stat().st_size,'sha256':sha256(path),'notice_files':n})
            print('Notice files:',n,flush=True)
        out.writestr('source_archive_manifest.json',json.dumps(records,indent=2))
        out.writestr('README.txt','Upstream source and attribution evidence for review. Not a certification of correspondence or completeness. Full archives are kept locally in build/qt_source_audit. Do not publish this evidence ZIP as a substitute for corresponding sources.\n')
    temp.replace(OUT)
    print('Created:',OUT.name)

if __name__=='__main__':
    main()

"""Generate the standalone package from the canonical desktop source tree.
Usage: python tools/build_python.py --out /path/to/new/staging_directory
Then: python -m pip wheel --no-deps /path/to/new/staging_directory -w dist
"""
import argparse
import hashlib
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def generate(out):
    out = out.resolve()
    if out.exists():
        raise FileExistsError(f"Choose a new staging directory: {out}")
    out.mkdir(parents=True)
    target = out / 'src' / 'magmaviscolab'
    target.mkdir(parents=True)
    template = ROOT / 'python_api'
    for fn in ('api.py','__init__.py','sample_api.py','simple.py','model_catalog.py','selectors.py','plotting.py'):
        shutil.copyfile(template / fn, target / fn)
    shutil.copyfile(ROOT / 'templates' / 'MVL_input_template.csv', target / 'input_template.csv')
    for fn in ('README.md','pyproject.toml'):
        shutil.copyfile(template / fn, out / fn)
    shutil.copyfile(ROOT / 'LICENSE', out / 'LICENSE')
    for folder in ('examples','tests'):
        shutil.copytree(template / folder, out / folder, ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copytree(ROOT / 'resources' / 'user_guide', out / 'docs' / 'user_guide')
    files = list((ROOT/'src'/'models').rglob('*.py'))
    files += [ROOT/'src'/'core'/fn for fn in ('__init__.py','sample.py','version.py','parameter_limits.py','calibration_validator.py','viscosity_engine.py')]
    files += [ROOT/'src'/'data_io'/fn for fn in ('__init__.py','data_reader.py','excel_reader.py','csv_reader.py','input_template.py')]
    manifest=[]
    for src in sorted(files):
        rel=src.relative_to(ROOT/'src')
        dst=target/rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        original=src.read_bytes()
        content=original.decode('utf-8')
        # Only qualify absolute import statements and registry module strings.
        content=re.sub(r'(?m)^(\s*from )(models|core|data_io)(?=\.)',r'\1magmaviscolab.\2',content)
        content=re.sub(r'(["\'])(models\.(?:melt|corrections\.(?:crystals|vesicles)))',r'\1magmaviscolab.\2',content)
        dst.write_bytes(content.encode('utf-8'))
        manifest.append(f'{hashlib.sha256(original).hexdigest()}  src/{rel.as_posix()}')
    (out/'desktop_source_sha256.txt').write_text('\n'.join(manifest)+'\n')
    print(f'Generated {len(files)} canonical Python files in {out}')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',required=True,type=Path); generate(p.parse_args().out)

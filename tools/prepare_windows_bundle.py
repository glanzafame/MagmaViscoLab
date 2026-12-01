"""Prepare an existing MVL 1.1 Windows bundle by optionally pruning Qt files.
Dry-run by default. The default group is Qt PDF and Virtual Keyboard.
Select --software-opengl separately to review removal of opengl32sw.dll.
Each group has an independent backup; --apply removes only its named files.
Static PE checks cannot establish whether a library is loaded dynamically.
Re-run the checks and functional tests after each PyInstaller build.
No source or calculation changes.
"""
from pathlib import Path
import argparse
import zipfile
import hashlib

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'dist' / 'MagmaViscoLab'
BACKUP = ROOT / 'build' / 'MVL_optional_qt_backup.zip'
OPENGL_BACKUP = ROOT / 'build' / 'MVL_optional_opengl_backup.zip'
OPENGL_TARGETS = ('src/PySide6/opengl32sw.dll',)
TARGETS = (
    'src/PySide6/plugins/imageformats/qpdf.dll',
    'src/PySide6/Qt6Pdf.dll',
    'src/PySide6/plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll',
    'src/PySide6/Qt6VirtualKeyboard.dll',
)


def check_imports(bundle, targets):
    import pefile
    names = {p.name.lower() for p in targets}
    references = []
    count = 0
    for p in sorted(bundle.rglob('*')):
        if not p.is_file() or p in targets or p.suffix.lower() not in ('.exe', '.dll', '.pyd'):
            continue
        pe = pefile.PE(str(p), fast_load=True)
        try:
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'], pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT']])
            count += 1
            for attr in ('DIRECTORY_ENTRY_IMPORT', 'DIRECTORY_ENTRY_DELAY_IMPORT'):
                for entry in getattr(pe, attr, []):
                    name = entry.dll.decode('ascii', errors='replace').lower()
                    if name in names:
                        references.append((p.relative_to(bundle).as_posix(), name))
        finally:
            pe.close()
    return count, references


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--apply', action='store_true')
    modes.add_argument('--restore', action='store_true')
    parser.add_argument('--software-opengl', action='store_true',
                        help='Select only the optional software OpenGL renderer; use a separate backup.')
    args = parser.parse_args()
    selected = OPENGL_TARGETS if args.software_opengl else TARGETS
    backup = OPENGL_BACKUP if args.software_opengl else BACKUP
    if not (BUNDLE/'MagmaViscoLab.exe').is_file():
        raise SystemExit('Missing dist/MagmaViscoLab/MagmaViscoLab.exe. Use the original build folder.')
    if args.restore:
        if not backup.is_file():
            raise SystemExit(f'Missing backup: {backup}. Restore the original manual backup separately if applicable.')
        with zipfile.ZipFile(backup) as z:
            if z.testzip() is not None or not set(z.namelist()).issubset(selected):
                raise SystemExit('Invalid backup archive.')
            entries = [(BUNDLE / name, z.read(name)) for name in z.namelist()]
            for p, data in entries:
                if p.exists() and p.read_bytes() != data:
                    raise SystemExit(f'Refusing to overwrite changed file: {p.relative_to(BUNDLE)}')
            for p, data in entries:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
        print('Original optional Qt files restored.')
        return
    targets = {BUNDLE / name for name in selected if (BUNDLE/name).is_file()}
    if not targets:
        print('Selected optional Qt files already absent. No changes.')
        return
    # Refuse even a partially absent pair if a retained binary imports it.
    count, references = check_imports(BUNDLE, {BUNDLE/name for name in selected})
    print(f'Checked {count} retained PE binaries (normal and delay-load imports).')
    if references:
        for path, name in references:
            print(f'RETAINED DEPENDENCY: {path} -> {name}')
        raise SystemExit('No files removed. Review retained dependencies.')
    for p in sorted(targets):
        print('Optional:', p.relative_to(BUNDLE), hashlib.sha256(p.read_bytes()).hexdigest())
    if not args.apply:
        print('Dry-run passed. Use --apply to back up and remove only these files.')
        return
    backup.parent.mkdir(parents=True, exist_ok=True)
    if backup.exists():
        # Never overwrite the earlier backup, and never delete a different build's files.
        with zipfile.ZipFile(backup) as z:
            for p in targets:
                name = p.relative_to(BUNDLE).as_posix()
                if name not in z.namelist() or z.read(name) != p.read_bytes():
                    raise SystemExit('Existing backup differs; move it to a safe location before retrying.')
    else:
        with zipfile.ZipFile(backup, 'x', compression=zipfile.ZIP_DEFLATED) as z:
            for p in sorted(targets):
                z.write(p, p.relative_to(BUNDLE).as_posix())
    with zipfile.ZipFile(backup) as z:
        if z.testzip() is not None:
            raise SystemExit('Backup CRC verification failed. Nothing removed.')
        for p in targets:
            if z.read(p.relative_to(BUNDLE).as_posix()) != p.read_bytes():
                raise SystemExit('Backup verification failed. Nothing removed.')
    for p in sorted(targets):
        p.unlink()
    print(f'Removed {len(targets)} optional files. Backup: {backup.relative_to(ROOT).as_posix()}')
    print('Static check only. Test the GUI, help, plot windows and exports before packaging.')
    if args.software_opengl:
        print('Also test on systems without adequate hardware OpenGL acceleration; restore if needed.')

if __name__ == '__main__':
    main()

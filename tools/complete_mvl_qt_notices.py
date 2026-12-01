"""Complete the Qt notice inventory for MagmaViscoLab 1.1.

Run from the existing Windows build environment. No network access, no DLL
changes, no execution of code from source archives. Requires the original
MVL_qt_source_notices.zip and six archives under build/qt_source_audit.
Copies notice material into licenses/Qt and creates a review ZIP.
This is evidence collection, not a legal compliance certification.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import posixpath
import tarfile
import zipfile
import sys
import ssl
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "build" / "qt_source_audit"
INPUT = ROOT / "MVL_qt_source_notices.zip"
DEST = ROOT / "licenses" / "Qt"
REVIEW = ROOT / "MVL_qt_final_review.zip"
EXPECTED = [{'archive': 'qtbase-everywhere-src-6.12.1.tar.xz', 'source_url': 'https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/qtbase-everywhere-src-6.12.1.tar.xz', 'bytes': 51507200, 'sha256': 'cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53', 'notice_files': 290}, {'archive': 'qtdeclarative-everywhere-src-6.12.1.tar.xz', 'source_url': 'https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/qtdeclarative-everywhere-src-6.12.1.tar.xz', 'bytes': 39178196, 'sha256': '91853e52d7ba958bfd85ea46b5efcf4a3b28b02e7bcd0e7c97a7b797ed6d1ecc', 'notice_files': 45}, {'archive': 'qtsvg-everywhere-src-6.12.1.tar.xz', 'source_url': 'https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/qtsvg-everywhere-src-6.12.1.tar.xz', 'bytes': 2342960, 'sha256': '6a7157a9a0556a129ae6582c7fbe57a0d6c0b83083cfcbd38d5d4a93b30c46e1', 'notice_files': 12}, {'archive': 'qtimageformats-everywhere-src-6.12.1.tar.xz', 'source_url': 'https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/qtimageformats-everywhere-src-6.12.1.tar.xz', 'bytes': 1847108, 'sha256': '20a40732228cf0734c5b2335d4a816c1cab97dcdcc6d13073c0b1065e1c6c608', 'notice_files': 17}, {'archive': 'qttranslations-everywhere-src-6.12.1.tar.xz', 'source_url': 'https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/qttranslations-everywhere-src-6.12.1.tar.xz', 'bytes': 1770004, 'sha256': '5d537a0b849df9a0586fb20435ce232bc3e21e95025134f6ea8f5cc19622158a', 'notice_files': 5}, {'archive': 'pyside-setup-everywhere-src-6.12.1.zip', 'source_url': 'https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.zip', 'bytes': 23466149, 'sha256': 'caf0ce32dc884bd9da97b1d66a2a98a33b2d5dea0dfaf5fc8994e2719db79d9e', 'notice_files': 27}]
LIMIT = 16 * 1024 * 1024
BLOCKED = {".ttf", ".otf", ".woff", ".woff2", ".dll", ".exe", ".pyd",
           ".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf", ".so", ".a", ".o"}

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def safe(name):
    p = PurePosixPath(name)
    return (not p.is_absolute() and ".." not in p.parts and "\\" not in name
            and ":" not in name and p.suffix.lower() not in BLOCKED)

def attribution_records(data):
    for name in sorted(data):
        if name.endswith(("qt_attribution.json", "qt_attributions.json")):
            obj = json.loads(data[name], strict=False)
            for record in obj if isinstance(obj, list) else [obj]:
                if isinstance(record, dict):
                    yield name, record

def references(name, record):
    for key in ("LicenseFile", "LicenseFiles", "CopyrightFile", "CopyrightFiles"):
        val = record.get(key, [])
        for item in [val] if isinstance(val, str) else (val or []):
            if isinstance(item, str) and item:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), item))
                if safe(target) and target.split("/")[:3] == name.split("/")[:3]:
                    yield key, target
                else:
                    raise ValueError(f"Unexpected reference: {item!r} in {name}")

def recover(path, wanted):
    prefix = "upstream_notices/" + path.name + "/"
    found = {}
    if not wanted:
        return found
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as src:
            for info in src.infolist():
                key = prefix + info.filename
                if key in wanted and not info.is_dir() and info.file_size <= LIMIT:
                    data = src.read(info)
                    if b"\x00" not in data:
                        found[key] = data
    else:
        with tarfile.open(path, "r|*") as src:
            for info in src:
                key = prefix + info.name
                if key in wanted and info.isfile() and info.size <= LIMIT:
                    f = src.extractfile(info)
                    if f is not None:
                        data = f.read()
                        if b"\x00" not in data:
                            found[key] = data
    return found

def native_report():
    import pefile
    bundle = ROOT / "dist" / "MagmaViscoLab"
    if not (bundle / "MagmaViscoLab.exe").is_file():
        raise FileNotFoundError("Cannot find the existing Windows distribution.")
    out = ["Final bundle native component inventory",
           "File metadata is evidence of identity, not proof of source correspondence.",
           "Python build environment: " + sys.version.replace("\n", " "),
           "OpenSSL reported by build interpreter: " + ssl.OPENSSL_VERSION,
           "SQLite reported by build interpreter: " + sqlite3.sqlite_version]
    try:
        from PySide6.QtCore import qVersion
        out.append("Qt reported by build environment: " + qVersion())
    except Exception as e:
        out.append("Qt version could not be queried: " + type(e).__name__)
    out += ["", "Relative path | bytes | SHA-256 | PE metadata"]
    for p in sorted(bundle.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".dll", ".pyd", ".exe"):
            continue
        meta = {}
        pe = None
        try:
            pe = pefile.PE(str(p), fast_load=True)
            pe.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
            for group in getattr(pe, "FileInfo", []):
                for block in group if isinstance(group, list) else [group]:
                    for table in getattr(block, "StringTable", []):
                        for k, v in table.entries.items():
                            k = k.decode(errors="replace") if isinstance(k, bytes) else str(k)
                            if k in {"CompanyName", "FileDescription", "FileVersion",
                                     "ProductName", "ProductVersion", "OriginalFilename",
                                     "LegalCopyright"}:
                                meta[k] = v.decode(errors="replace") if isinstance(v, bytes) else str(v)
        except Exception as e:
            meta["metadata_error"] = type(e).__name__
        finally:
            if pe is not None:
                pe.close()
        out.append(f"{p.relative_to(bundle).as_posix()} | {p.stat().st_size} | "
                   f"{digest(p)} | {json.dumps(meta, ensure_ascii=False)}")
    return "\n".join(out) + "\n"

def main():
    if not INPUT.is_file():
        raise FileNotFoundError("Keep MVL_qt_source_notices.zip in the build root.")
    with zipfile.ZipFile(INPUT) as src:
        if src.testzip() is not None:
            raise ValueError("Invalid notice ZIP.")
        manifest = json.loads(src.read("source_archive_manifest.json"))
        if manifest != EXPECTED:
            raise ValueError("Manifest differs from the previously reviewed archive.")
        data = {n: src.read(n) for n in src.namelist()
                if n.startswith("upstream_notices/") and safe(n)
                and not n.endswith("/") and src.getinfo(n).file_size <= LIMIT}
    for item in manifest:
        p = STORE / item["archive"]
        if not p.is_file():
            raise FileNotFoundError(p.name)
        if p.stat().st_size != item["bytes"] or digest(p) != item["sha256"]:
            raise ValueError(f"Local archive differs from reviewed manifest: {p.name}")
        print("Verified local archive:", p.name, flush=True)
    records = list(attribution_records(data))
    wanted = {target for name, rec in records for _, target in references(name, rec)}
    missing = wanted - data.keys()
    print("Referenced notice files not collected previously:", len(missing))
    for item in manifest:
        data.update(recover(STORE / item["archive"], missing - data.keys()))
    unresolved = sorted(wanted - data.keys())
    DEST.mkdir(parents=True, exist_ok=True)
    archive = DEST / "UPSTREAM_NOTICES.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as dst:
        for name, content in sorted(data.items()):
            dst.writestr(name, content)
        dst.writestr("source_archive_manifest.json", json.dumps(manifest, indent=2))
    lines = ["Qt and Qt for Python 6.12.1 — upstream attribution inventory",
             "This is a conservative collection, including upstream examples and",
             "platform-specific components that may not be in the MVL Windows binary.",
             "Original files are preserved in UPSTREAM_NOTICES.zip.",
             "Presence of a notice does not mean that component was distributed.",
             "Archive paths below are relative to that ZIP.", ""]
    for name, rec in records:
        lines += ["=" * 72, str(rec.get("Name", rec.get("Id", ""))), name]
        for k, val in rec.items():
            lines.append(k + ": " + ("\n" + "\n".join(map(str, val)) if isinstance(val, list) else str(val)))
        for key, target in references(name, rec):
            lines.append(f"{key} resolved: {target}" + (" [NOT RECOVERED]" if target in unresolved else ""))
        lines.append("")
    attributions = DEST / "ATTRIBUTIONS.txt"
    attributions.write_text("\n".join(lines), encoding="utf-8")
    sources = DEST / "SOURCE_ARCHIVES.txt"
    lines = ["Qt / PySide6 6.12.1 — upstream source archive references",
             "These are upstream archives, not independently established exact",
             "corresponding sources for every binary. Hashes were verified against",
             "the local collection manifest, not independently against publisher hashes.",
             "For public distribution, ensure source availability and build correspondence.",
             "The source archives are not included in this notice ZIP.", ""]
    for item in manifest:
        lines += [item["archive"], item["source_url"], "SHA-256: " + item["sha256"], ""]
    sources.write_text("\n".join(lines), encoding="utf-8")
    report = ("Qt upstream attribution records: " + str(len(records)) +
              "\nReferenced notice files: " + str(len(wanted)) +
              "\nRecovered additional files: " + str(len(missing) - len(unresolved)) +
              "\nUnresolved references: " + str(len(unresolved)) + "\n" +
              "\n".join(unresolved) + "\n\n" + native_report())
    with zipfile.ZipFile(REVIEW, "w", zipfile.ZIP_DEFLATED) as dst:
        for p in (archive, attributions, sources):
            dst.write(p, p.relative_to(ROOT).as_posix())
        dst.writestr("REVIEW.txt", report)
    print("Unresolved references:", len(unresolved))
    print("Created:", REVIEW.name)
    print("No changes to executable files or installer.")
    print("Review evidence only; not a legal compliance certification.")

if __name__ == "__main__":
    main()

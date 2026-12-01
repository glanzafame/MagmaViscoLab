# Windows distribution audit — MagmaViscoLab 1.1

Status: 1 December 2026. Engineering review in progress; not a legal compliance certificate.
The Windows installer is a locally tested release candidate, not cleared for public binary distribution.

## Historical baseline and changes

The initial audit recorded Python 3.14.6 x64, PyInstaller 6.22.3, 27 installed Python distributions (including pip), 1,253 distribution files, 1,152 COLLECT-00.toc entries and 1,225 PYZ entries. These are historical counts, not counts for the pruned bundle. MVL_build_requirements.txt records the virtual environment, not the set of redistributed components.

- Qt PDF and Virtual Keyboard were removed using the original preparation script (four named DLLs, backed up in build/MVL_optional_qt_backup.zip). A static PE import review was performed. Qt WebEngine runtime was not observed in the initial inventory; the final installed payload still needs to be checked as part of the release review.
- The software OpenGL renderer (src/PySide6/opengl32sw.dll) was subsequently removed manually and backed up at build/optional_opengl_backup/opengl32sw.dll. It is not part of the current candidate. Do not remove the backup. Hardware/driver configurations not represented by the two test PCs remain untested.
- The 37 retained PySide6 DLLs compared with .venv were identical. A later comparison of 47 DLL/PYD files under PySide6 and shiboken6 against the downloaded Windows x64 wheels for 6.12.1 found 47 identical hashes. This does not independently authenticate the wheels against publisher hashes or prove corresponding-source completeness.
- The upstream Qt notice review recorded 109 attribution records and no unresolved notice references. The notices are in licenses/Qt/. This is a conservative collection and does not establish coverage of every retained component.
- Six Qt/PySide6 6.12.1 source archives were collected under build/qt_source_audit. They were packaged separately in MVL_1.1_Qt_PySide6_6.12.1_Sources.zip; reported SHA-256:
  79607C8DF45EB4D2C8D1F30BEAFB5BA2162A5A0F854DDFE9163788754481A39C
  See licenses/Qt/SOURCE_ARCHIVES.txt for the individual archives. The source/build relationship, patches, scripts and publisher hashes still require review.
- OpenSSL 3.5.7 licence and Python 3.14.6 CRT conditions were obtained. The Windows runtime DLL signature/hash report is retained locally. A valid signature and a matching wheel do not establish redistribution permission.
- The revised Inno Setup script includes LICENSE, THIRD_PARTY_LICENSES.txt and the recursive licenses/ directory. The author reports successful installer tests on two Windows PCs and a positive installed-file presence check on the primary PC. No independent Windows test was performed during this documentation review.
- No scientific model code is changed by the audit tools.

## Reproducing the preparation on a future Windows build

Run from the root of the build project, using its own .venv. The commands below are for future builds or deliberate review, not instructions to reprocess the current tested candidate. Retain the exact source revision and build inputs. Preserve earlier backups outside the new build before replacing it.

1. Build the Windows application with the documented build procedure and the appropriate dependencies. Do not confuse packages installed in the environment with the actual distribution. Close MVL before pruning.
2. Collect baseline evidence with `.\.venv\Scripts\python.exe collect_mvl_licenses.py`.
3. Dry-run `.\.venv\Scripts\python.exe tools\prepare_windows_bundle.py`. If the check passes and the same optional components are not needed, repeat with `--apply`. The default group contains only the four PDF/Virtual Keyboard files. `--restore` restores this group's backup.
4. For the optional software OpenGL renderer, run `.\.venv\Scripts\python.exe tools\prepare_windows_bundle.py --software-opengl`. Review the dry-run, then use `--software-opengl --apply` only if removal is appropriate. `--software-opengl --restore` restores the separate ZIP created by this new mode. The original 1.1 manual backup uses a different path (see above); the new mode does not modify or restore that manual backup. Static PE import checks do not detect all dynamically loaded dependencies. Test the GUI, help, calculations, plots, exports and installation, including systems without adequate hardware acceleration where possible. Restore the renderer if necessary.
5. For this exact Qt/PySide6 version, `.\.venv\Scripts\python.exe tools\collect_qt_source_notices.py --download` collects the listed upstream archives, retaining them in build/qt_source_audit. Then `.\.venv\Scripts\python.exe tools\complete_mvl_qt_notices.py` verifies against the recorded local manifest and writes the Qt notices and review archive. Inspect the reported unresolved-reference count; a successful process exit does not by itself establish zero unresolved references. The completion script contains a fixed manifest for the original v1.1 audit and must be reviewed before reuse with different upstream archives or versions. Do not publish the evidence ZIP as a substitute for corresponding sources.
6. Reconcile all retained binaries and bundled Python modules with their licence notices and source obligations; regenerate any stale manifests, source package and checksums as needed. Review the distribution-specific Microsoft conditions and the unresolved source/build relationship. Preserve original notices.
7. Generate the installer from the reviewed dist directory using the documented installer-only procedure (`build_windows.py --installer`, with the appropriate `--iscc` argument if required, or compile installer/MagmaViscoLab.iss directly in Inno Setup). Do not rerun PyInstaller merely to update notices. Test the final installed contents and application on Windows.

## Release gate

Before public binary distribution, establish the applicable source/build correspondence and access for all required components, resolve the Microsoft redistribution permissions and applicable end-user conditions, and finalise THIRD_PARTY_LICENSES.txt. Verify the licence terms and the actual final installer contents, then create the release checksum and tag the exact MVL source/build configuration. If notices or packaging change after candidate testing, regenerate the installer from the reviewed dist directory and retest it.

Keep build/, dist/, .venv/, downloaded wheels and internal audit archives outside normal Git tracking. Provide the required corresponding sources through the release or another documented distribution mechanism. Do not describe the preliminary source package or this audit as a certification of compliance.

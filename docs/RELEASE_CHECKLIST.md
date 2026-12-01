# Release preparation — MagmaViscoLab 1.1

This is a repository preparation snapshot, not an uploaded release. Keep the existing Git history. Work on `release-1.1`, review the diff and merge only after testing.

## Before publishing

- Compare this tree with the current repository. Retain all original copyright and licence notices and confirm the existing GPL-3.0 licence terms. Merge the original CITATION.cff author/ORCID metadata with the draft; add the real version DOI later. No DOI or publication date has been invented.
- Review the supplied example workbooks and outputs before making them public. Retain only examples intended for release.
- Keep the tested Windows installer separate as a GitHub Release asset. The supplied setup configuration installs 1.1 independently of 1.0.0. If an in-place upgrade is required, recover the original installer AppId/scope/path and rebuild/test. Ensure the GPL licence and corresponding source accompany the binary; the already tested installer has not been rebuilt with licence changes.
- The current tested wheel is retained byte-for-byte in `web/vendor`. Before PyPI publication, verify licence metadata and include the GPL text in the distribution; regenerate the wheel if needed, replace the vendor snapshot and test the identical final artefact before uploading. PyPI does not permit replacing the same published filename.
- The remaining Giordano molar-mass and calibration-boundary numerical issues have not been changed. Any future numerical changes must be synchronised through the canonical `src/` and all artefacts rebuilt.
- Python User Guide Word file is the last supplied revision; proposed wording and working-directory clarifications discussed afterwards are not silently incorporated into it. Update before the final release if desired.

## Streamlit Community Cloud

From the repository root, install `requirements.txt` in a fresh environment and run `python -m streamlit run streamlit_app.py`. This exercises the same entry point as cloud deployment. `web/requirements.txt` is for the standalone local Web workflow only. The root entry point selects the root requirements file and uses the vendored wheel. The theme is stored in root `.streamlit/config.toml`.

When deploying, choose the GitHub repository, branch `release-1.1` for the trial, entry point `streamlit_app.py`, and Python 3.13 (if available). Verify deployment logs, all pages, representative calculations, multi-surface charts, upload/download and the guide. The Cloud deployment has not been run here. On final release, deploy from `main` and verify the resulting public URL. Documentation: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization

## Distribution

1. Review and test branch `release-1.1`.
2. Prepare final licence, citation and artefact hashes. Test PyPI distribution locally or on TestPyPI before publishing the version `1.1`.
3. Merge approved changes into `main` and tag `v1.1`.
4. Publish the GitHub release with the tested installer and Python distribution; ensure licence and corresponding source are available.
5. Publish the final wheel to PyPI; configure Streamlit with the same approved source snapshot.
6. Create a new version of the existing Zenodo record (or use its configured GitHub integration, not both). Record the real version DOI and update citation and distribution links. Keep the DOI for the previous release intact.

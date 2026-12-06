# Windows developer build — 0.12.6
Use Windows x64, Python 3.12 or 3.13 and Inno Setup 6/7. Run BUILD_INSTALLER.bat, then SIGN_RELEASE.bat on the original signing PC. Publish the three installer-output assets under tag v0.12.6. Keep the signing private key outside source control. End users do not need Python or Inno Setup.

BUILD_WINDOWS.bat produces a standalone folder; distribute the entire folder if testing without the installer. START.bat is the developer browser fallback. Never run both against the same data simultaneously. The installer fetches RockSniffer v0.5.0, .NET 8 and the WebView2 bootstrapper. Retain upstream license notices; complete dependency license and runtime lifecycle review before public distribution. Windows installer compilation and clean-machine testing remain release gates.

Run source tests with `set PYTHONPATH=core` then `py -m unittest discover -s tests -v`. See BETA_TEST.md for manual validation.

## Independent builds
Run BUILD_WINDOWS.bat to build locally. It creates a local signing key if one does not exist; keep it private. Independent builds do not automatically trust official updates. Do not run SIGN_RELEASE.bat with the expectation of producing official releases. The extractor CLI requires an explicit --game path. The current build downloads dependencies and is not reproducible byte-for-byte. See SECURITY.md and SOURCE_REVIEW.md.

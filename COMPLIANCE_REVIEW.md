# v0.12.6 release gate

This is a documentation and build-audit update, not legal clearance.

- proxy_tools 0.1.0: PyPI labels it MIT, but upstream LICENSE.txt is BSD and credits Armin Ronacher and Jonathan Tushman. The collector retrieves the original upstream text and records its URL/hash. Verify correspondence to the 2014 release; do not substitute a generic MIT notice.
- Python: preserve the installed Python LICENSE.txt and verify its bundled third-party notices against actual native versions (OpenSSL, libffi, zlib, SQLite, Tcl/Tk). Tcl/Tk license.terms files are additionally collected where available.
- Review frozen distribution-inventory.json and PyInstaller TOC, including embedded modules. Inspect actual notice contents, not merely counts.
- Review installer-dependency-inventory.json (includes staging files not necessarily shipped) and RockSniffer release notices and transitive dependencies. Preserve their required notices in the installed package.
- Microsoft Visual C++ runtime: confirm redistribution entitlement under applicable Visual Studio terms, including VCRUNTIME140 and VCRUNTIME140_1. See https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files .
- Verify applicable WebView2 SDK/runtime and .NET runtime redistribution terms and notices for actual versions.
- Verify actual Inno Setup compiler terms using installer-compiler-version.json and https://jrsoftware.org/ .
- Verify installed notices, fresh installation, update and tray on Windows. Do not sign/publish until outstanding obligations are resolved.

Sources: https://pypi.org/project/proxy_tools/0.1.0/ ; https://github.com/jtushman/proxy_tools/blob/master/LICENSE.txt .

# Rocksmith Lifetime Tracker — 0.12.6 beta preparation

A local Windows companion for Rocksmith 2014. Tracks notes, sessions, personal records, achievements, ranks and Ghost comparisons, with customizable OBS overlays.

## Installation
Run RocksmithLifetimeTracker_Setup.exe from the official GitHub release. Python is not required for installed users. The installer bundles RockSniffer and handles required runtimes; internet access may be required. Windows may warn about the unsigned installer. Close Rocksmith before updating. Do not uninstall first.

On first launch choose whether to import history or start from zero. For import select the folder containing Rocksmith2014.exe and your own PRFLDB profiles. Identical profile files are counted once. Large CDLC libraries can take several minutes. Historical notes are estimates, not exact counts; missing charts and difficulty affect accuracy. New tracked notes come from RockSniffer counters.

## Everyday use
Open RLT from Start or the notification area. Closing the window hides it; Exit RLT in the tray stops tracking. Enable or disable tracking from the navigation bar. Start Rocksmith and play a song. Overview shows lifetime and session progress. Ghost comparisons require eligible prior tracked runs of the same arrangement; difficulty is not independently verified.

## OBS
Open Widget Studio, select a widget or saved design and copy its URL into an OBS Browser Source. Use the dimensions shown in Studio. Keep RLT running. The server listens on 127.0.0.1:8765; do not expose it to the internet. Test alerts in Studio do not unlock real achievements or ranks.

## Data and privacy
Statistics, imported profile snapshots, cache, overlays, backups and embedded browser settings live under %LOCALAPPDATA%\RocksmithLifetimeTracker. Uninstall preserves this folder. Settings offers a downloadable backup; automatic snapshots retain seven recent archives. Restore manually with RLT closed: preserve a copy of the current data folder, then restore the archive's data folder. Never overwrite your only copy. Update checks contact GitHub; installation may contact Microsoft and GitHub for dependencies. No account or telemetry service is implemented. Raw diagnostics and logs can contain song information or local paths; review before sharing. Use Settings support report for a reduced diagnostic summary.

## Troubleshooting
- No live notes: enable tracking, check RockSniffer is running and addons are enabled on port 9938, then play a song.
- Blank desktop: use Open in browser from the tray; verify WebView2 is installed.
- Update blocked: close Rocksmith and retry. Keep a backup and the previous installer.
- Import failed: check rlt.log and the newest cache/import-* folder; retry with the correct game and profiles. Do not delete existing data.
- Port conflict: close another RLT instance or other software using 8765.

See README_BUILD.md for developer builds and BETA_TEST.md for validation. This is not yet a public production release.

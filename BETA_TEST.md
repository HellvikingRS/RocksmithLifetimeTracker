# External beta acceptance checklist
Use a separate Windows account or VM for clean installation; never delete your main data.

- Clean Windows 10/11 x64 without Python: install, launch, start from zero, track a song.
- Import a small and large CDLC library; cancel setup, retry failed import, select identical profile copies.
- Upgrade from 0.11.0 via signed OTA; compare lifetime, ranks, achievements and saved overlays before/after.
- Test external and managed RockSniffer, disable/enable, disconnect/reconnect, pause/resume and song restart.
- Test desktop close/reopen, browser fallback, clipboard, backup download and multiple monitors.
- OBS: test each widget, transparent backgrounds, saved layouts and alert transitions; run several sources simultaneously.
- Measure CPU/RAM in Task Manager at idle, during songs, with multiple OBS sources, and after two hours. Record hardware and library size; check database and log growth.
- Verify backups and restore in an isolated account. Test uninstall/reinstall preserving data.
- Report version, Windows version, reproduction steps, expected/actual behavior and reviewed support report. Do not send profiles or raw logs without reviewing private information.

Release gates: successful clean install, OTA, OBS, long-session tracking, backup/restore, dependency/license audit and external feedback. No production readiness claim until these pass.

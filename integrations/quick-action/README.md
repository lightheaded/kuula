# Finder Quick Action

Right-click any audio or video file in Finder -> Quick Actions -> **Transcribe with kuula**. The transcript is written next to the file and macOS notifications report start/finish.

The `.workflow` bundle is generated, not checked in. Install or reinstall it with:

```sh
kuula setup        # guided, offers the Quick Action step
```

or directly:

```sh
python3 -c "from kuula.quick_action import install_quick_action; install_quick_action()"
```

Details:

- Installed to `~/Library/Services/Transcribe with kuula.workflow`.
- Runs `kuula transcribe` with default settings (auto language detection, senko diarization, markdown output).
- Output and errors are logged to `~/Library/Logs/kuula-quick-action.log`.
- If the menu entry does not appear immediately, log out and back in, or run `/System/Library/CoreServices/pbs -update`.

Uninstall:

```sh
python3 -c "from kuula.quick_action import uninstall_quick_action; uninstall_quick_action()"
```

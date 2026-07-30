# Voice Memos share-sheet Shortcut

Transcribe a recording straight from the Voice Memos app (or any app with a share sheet). Apple requires Shortcuts to be created in the Shortcuts app, so this is a 2-minute manual setup:

1. Open **Shortcuts**, create a new shortcut, name it **Transcribe with kuula**.
2. Add the action **Run Shell Script**:
   - Shell: `zsh`
   - Pass Input: **as arguments**
   - Script:

     ```sh
     export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
     kuula transcribe "$@" -o "$HOME/Downloads"
     ```

3. Open the shortcut's details (the ⓘ panel):
   - Tick **Use as Quick Action** and **Services Menu** (and **Share Sheet** if available).
   - Set **Receive** to files/media input.

Use it:

- **Voice Memos (Mac)**: select a recording -> right-click or app menu -> Services -> Transcribe with kuula. The transcript lands in `~/Downloads`.
- **iPhone**: this same shortcut syncs via iCloud; note that `Run Shell Script` only executes on a Mac. For phone recordings, AirDrop or save the file to the Mac and use the Finder Quick Action, or run `kuula transcribe` on the synced file.

Tip: `kuula memos` needs no Shortcut at all - it reads the Voice Memos library directly:

```sh
kuula memos            # list recordings
kuula memos --latest   # transcribe the newest
kuula memos "standup"  # transcribe by title
```

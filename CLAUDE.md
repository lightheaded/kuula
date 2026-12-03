# kuula

## Releases

Homebrew users get only tagged releases, so `main` and the tap drift apart until somebody cuts a release.

- After a user-facing change lands on `main` (a fix, a new feature, a changed default), offer to cut a release. Patch for fixes, minor for features.
- Release only with `scripts/release.sh X.Y.Z`. It bumps the version, signs the commit and the tag, creates the GitHub release and updates `Formula/kuula.rb` in the tap.
- Never move, delete or re-create a pushed tag. The tarball checksum in the formula changes, and every `brew install` fails.
- After a release, run `brew update && brew upgrade kuula && kuula --version` to check the tap.

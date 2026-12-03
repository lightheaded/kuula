#!/usr/bin/env bash
# Cut a kuula release and point the Homebrew tap at it.
#
#   scripts/release.sh 0.3.0
#
# Bumps the version, makes a signed commit and a signed tag, pushes both,
# creates the GitHub release, then updates Formula/kuula.rb in a local clone
# of lightheaded/homebrew-tap (default: ../homebrew-tap next to this repo,
# override with KUULA_TAP_DIR) and pushes a signed commit there.
#
# Never move or re-create a tag after it is pushed: the tarball checksum in
# the formula changes with it and every `brew install` fails.
set -euo pipefail

version="${1:?usage: scripts/release.sh X.Y.Z}"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "version must be X.Y.Z" >&2; exit 1; }
tag="v$version"

repo="$(cd "$(dirname "$0")/.." && pwd)"
tap="${KUULA_TAP_DIR:-$repo/../homebrew-tap}"
formula="$tap/Formula/kuula.rb"
tarball="https://github.com/lightheaded/kuula/archive/refs/tags/$tag.tar.gz"

cd "$repo"
[[ "$(git branch --show-current)" == main ]] || { echo "run from main" >&2; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo "working tree not clean" >&2; exit 1; }
[[ -f "$formula" ]] || { echo "tap formula not found: $formula (set KUULA_TAP_DIR)" >&2; exit 1; }
[[ -z "$(git -C "$tap" status --porcelain)" ]] || { echo "tap working tree not clean" >&2; exit 1; }
git fetch -q --tags origin
git rev-parse -q --verify "refs/tags/$tag" >/dev/null && { echo "tag $tag already exists" >&2; exit 1; }
git merge-base --is-ancestor origin/main HEAD || { echo "main is behind origin/main; pull first" >&2; exit 1; }
prev="$(git describe --tags --abbrev=0 2>/dev/null || true)"

# 1. Bump the version in every place that carries it.
sed -i '' -E "s/^version = \"[^\"]+\"/version = \"$version\"/" pyproject.toml
sed -i '' -E "s/^__version__ = \"[^\"]+\"/__version__ = \"$version\"/" src/kuula/__init__.py
uv lock -q
git diff --stat

# 2. Signed commit, push main.
git add pyproject.toml src/kuula/__init__.py uv.lock
git commit -S -q -m "Release $version"
git push -q origin main

# 3. Signed tag, push it.
git tag -s "$tag" -m "kuula $version"
git push -q origin "$tag"

# 4. GitHub release from the tag that now exists on the remote.
notes="$(git log --format='- %s' ${prev:+"$prev"..}"$tag"^ )"
gh release create "$tag" -R lightheaded/kuula --verify-tag --title "kuula $version" --notes "$notes"

# 5. Checksum of the tarball that Homebrew downloads.
sha="$(curl -fsSL "$tarball" | shasum -a 256 | cut -d' ' -f1)"
[[ "$sha" =~ ^[0-9a-f]{64}$ ]] || { echo "could not compute sha256" >&2; exit 1; }

# 6. Update the tap.
git -C "$tap" pull -q --ff-only
sed -i '' -E \
  -e "s|^  url \"[^\"]+\"|  url \"$tarball\"|" \
  -e "s|^  sha256 \"[^\"]+\"|  sha256 \"$sha\"|" \
  "$formula"
grep -q "$sha" "$formula" || { echo "formula update failed" >&2; exit 1; }
git -C "$tap" add Formula/kuula.rb
git -C "$tap" commit -S -q -m "kuula $version"
git -C "$tap" push -q origin HEAD

echo "Released $tag (sha256 $sha)."
echo "Check: brew update && brew upgrade kuula && kuula --version"

#!/usr/bin/env bash
# Build ttlab-coh-metrix from the committed state (HEAD) and upload it to TestPyPI or PyPI.
#
#   ./release.sh build    build and check only; the files land in dist/
#   ./release.sh test     build, upload to TestPyPI, install it from there into a fresh venv and smoke test it
#   ./release.sh pypi     build, upload to PyPI (asks for confirmation), then tag the commit v<version> (annotated, local)
#
# Tokens (next to this script, never committed): pypi_token_test.txt (TestPyPI), pypi_token.txt (PyPI).
set -euo pipefail

TARGET=${1:-}
case "$TARGET" in build|test|pypi) ;; *) sed -n '2,8p' "$0"; exit 2 ;; esac

ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT"
NAME=ttlab-coh-metrix
TWINE=twine==7.0.0
PYTHON=3.14

die() { echo "error: $*" >&2; exit 1; }
step() { echo; echo "==> $*"; }

case "$TARGET" in
  test) INDEX=https://test.pypi.org; UPLOAD=https://test.pypi.org/legacy/; TOKEN_FILE=$ROOT/pypi_token_test.txt ;;
  pypi) INDEX=https://pypi.org;      UPLOAD=https://upload.pypi.org/legacy/; TOKEN_FILE=$ROOT/pypi_token.txt ;;
  build) INDEX= ;;
esac

# ------------------------------------------------------------------ 1. what is released: the commit, not the working tree
COMMIT=$(git rev-parse HEAD)
VERSION=$(git show HEAD:pyproject.toml | sed -n 's/^version = "\(.*\)"$/\1/p')
[ -n "$VERSION" ] || die "no version in pyproject.toml"
step "$NAME $VERSION from commit ${COMMIT:0:7} ($(git branch --show-current))"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  git status --short --untracked-files=no
  [ "$TARGET" = pypi ] && die "uncommitted changes to tracked files; commit them first (they would not be in the release)"
  echo "warning: the uncommitted changes above are NOT in this build (it uses the commit)"
fi

TAG=v$VERSION
if [ "$TARGET" = pypi ] && git rev-parse -q --verify "refs/tags/$TAG" > /dev/null; then
  [ "$(git rev-parse "$TAG^{commit}")" = "$COMMIT" ] || die "tag $TAG exists on another commit ($(git rev-parse --short "$TAG^{commit}"))"
fi

if [ -n "$INDEX" ]; then
  [ -s "$TOKEN_FILE" ] || die "token file missing or empty: $TOKEN_FILE"
  [ "$(stat -c %a "$TOKEN_FILE")" = 600 ] || [ "$(stat -c %a "$TOKEN_FILE")" = 400 ] || die "$TOKEN_FILE is readable by others: chmod 600 $TOKEN_FILE"
  CODE=$(curl -s -o /dev/null -w '%{http_code}' "$INDEX/pypi/$NAME/$VERSION/json")
  [ "$CODE" = 404 ] || die "$NAME $VERSION already exists on $INDEX (HTTP $CODE); a version can be uploaded only once, raise the version"
fi

# ------------------------------------------------------------------ 2. build from a clean clone
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
git clone -q --no-local "$ROOT" "$WORK/src"
git -C "$WORK/src" -c advice.detachedHead=false checkout -q "$COMMIT"
step "build"
uv build -q -o "$WORK/dist" "$WORK/src"
ls -l "$WORK/dist"

# ------------------------------------------------------------------ 3. checks
step "twine check"
uvx -q "$TWINE" check --strict "$WORK/dist"/*

step "contents"
uv run -q --no-project -p "$PYTHON" python - "$WORK/dist" "$VERSION" <<'EOF'
import sys, tarfile, zipfile
from pathlib import Path
dist, version = Path(sys.argv[1]), sys.argv[2]
whl = next(dist.glob("*.whl")); sdist = next(dist.glob("*.tar.gz"))
names = zipfile.ZipFile(whl).namelist()
problems = []
if any(not (n.startswith("ttlab_coh_metrix/") or n.startswith(f"ttlab_coh_metrix-{version}.dist-info/")) for n in names):
    problems.append("wheel: files outside the package")
data = [n for n in names if "/resources/" in n]
if len([n for n in data if "/easability/" in n]) != 10: problems.append("wheel: not 10 easability models")
if "ttlab_coh_metrix/resources/depedit/clearnlp_additions.ini" not in data: problems.append("wheel: clearnlp_additions.ini missing")
if any("stan2uni" in n for n in data): problems.append("wheel: stan2uni.ini must not be shipped")
meta = zipfile.ZipFile(whl).read(f"ttlab_coh_metrix-{version}.dist-info/METADATA").decode()
if f"\nVersion: {version}\n" not in meta: problems.append("wheel: version mismatch")
top = f"ttlab_coh_metrix-{version}/"
allowed = (top + "src/ttlab_coh_metrix/", top + "README.md", top + "LICENSE", top + "pyproject.toml", top + ".gitignore", top + "PKG-INFO")
members = [m.name for m in tarfile.open(sdist).getmembers() if m.isfile()]
problems += [f"sdist: unexpected {m}" for m in members if not m.startswith(allowed)]
print(f"wheel: {len(names)} files, sdist: {len(members)} files")
if problems:
    sys.exit("\n".join(problems))
EOF

rm -rf "$ROOT/dist"; mkdir -p "$ROOT/dist"
cp "$WORK/dist"/* "$ROOT/dist/"
(cd "$ROOT/dist" && sha256sum ./*)
[ "$TARGET" = build ] && { step "done (not uploaded): $ROOT/dist"; exit 0; }

# ------------------------------------------------------------------ 4. upload
if [ "$TARGET" = pypi ]; then
  echo
  echo "Upload $NAME $VERSION (commit ${COMMIT:0:7}) to the REAL PyPI? This version can never be uploaded again."
  read -r -p "Type the version to confirm: " ANSWER
  [ "$ANSWER" = "$VERSION" ] || die "not confirmed"
fi
step "upload to $INDEX"
(
  UV_PUBLISH_TOKEN=$(tr -d '[:space:]' < "$TOKEN_FILE")
  export UV_PUBLISH_TOKEN
  uv publish --publish-url "$UPLOAD" "$WORK/dist"/*
)
echo "$INDEX/project/$NAME/$VERSION/"

# ------------------------------------------------------------------ 5. install it from the index into a fresh venv
step "install from $INDEX into a fresh Python $PYTHON venv"
VENV=$WORK/venv
uv venv -q -p "$PYTHON" "$VENV"
if [ "$TARGET" = test ]; then
  # the package from TestPyPI, its dependencies from PyPI (TestPyPI has no trustworthy copies of them)
  for i in $(seq 1 20); do
    uv pip install -q -p "$VENV" --no-cache --no-deps --index-url https://test.pypi.org/simple/ "$NAME==$VERSION" && break
    [ "$i" = 20 ] && die "not installable from TestPyPI after 5 minutes"
    echo "not on the index yet, retrying in 15 s"; sleep 15
  done
  "$VENV/bin/python" -c "from importlib.metadata import requires; print('\n'.join(requires('$NAME')))" > "$WORK/deps.txt"
  uv pip install -q -p "$VENV" -r "$WORK/deps.txt"
else
  for i in $(seq 1 20); do
    uv pip install -q -p "$VENV" --no-cache "$NAME==$VERSION" && break
    [ "$i" = 20 ] && die "not installable from PyPI after 5 minutes"
    echo "not on the index yet, retrying in 15 s"; sleep 15
  done
fi
uv pip check -p "$VENV"
"$VENV/bin/ttlab-coh-metrix" --help > /dev/null
(cd "$WORK" && env -u TTLAB_COH_METRIX_DATA_DIR "$VENV/bin/python" -W ignore -c "
import ttlab_coh_metrix as t
assert t.__version__ == '$VERSION', t.__version__
print('installed', t.__version__, '-', len(t.CohMetrix().catalog()), 'indices in the catalog')" 2>/dev/null)

# ------------------------------------------------------------------ 6. tag the released commit (PyPI only; pushing stays manual)
if [ "$TARGET" = pypi ]; then
  step "tag $TAG"
  if git rev-parse -q --verify "refs/tags/$TAG" > /dev/null; then
    echo "$TAG already on ${COMMIT:0:7}"
  else
    git tag -a "$TAG" "$COMMIT" -m "$NAME $VERSION"
    echo "tagged ${COMMIT:0:7} as $TAG"
  fi
fi

step "done"
if [ "$TARGET" = pypi ]; then
  echo "push the commit and the tag yourself:"
  echo "  git push origin main $TAG"
fi

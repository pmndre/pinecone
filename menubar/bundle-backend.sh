#!/bin/zsh
# Put the scheduler, media server and standalone Python runtime(s) inside Pinecone.app so the app is
# self-contained. Called by build.sh (this Mac's architecture) and pack.sh (both arm64 and x86_64).
#
#     menubar/bundle-backend.sh <Pinecone.app> <arch> [arch ...]
set -euo pipefail
setopt nullglob
HERE=${0:A:h}
ROOT=${HERE:h}
PYTHON_VERSION=3.13

if (( $# < 2 )); then
    echo "usage: bundle-backend.sh <Pinecone.app> <arch> [arch ...]" >&2
    exit 2
fi
APP=$1
shift
ARCHES=("$@")

UV=$(command -v uv || true)
for candidate in "$HOME/.local/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
    [[ -z $UV && -x $candidate ]] && UV=$candidate
done
if [[ -z $UV ]]; then
    echo "bundle-backend.sh: uv is required to bundle Python (brew install uv)" >&2
    exit 1
fi

# ---- backend scripts and first-start examples ----
BACKEND="$APP/Contents/Resources/backend"
rm -rf "$BACKEND"
mkdir -p "$BACKEND/scheduler" "$BACKEND/media_mcp"
cp "$ROOT/envfile.py" "$ROOT/config.example.json" "$ROOT/.env.example" "$BACKEND/"
cp "$ROOT/scheduler/scheduler.py" "$ROOT/scheduler/install-gpu-limit.sh" "$BACKEND/scheduler/"
chmod 755 "$BACKEND/scheduler/install-gpu-limit.sh"
cp "$ROOT/media_mcp/server.py" "$BACKEND/media_mcp/"

# ---- standalone Python runtime and dependencies for each architecture ----
PY_CACHE="$HERE/.build/python-cache"
mkdir -p "$PY_CACHE"
rm -rf "$APP/Contents/Resources/runtime"

for arch in "${ARCHES[@]}"; do
    case "$arch" in
        arm64)  uv_arch=aarch64 ;;
        x86_64) uv_arch=x86_64 ;;
        *) echo "bundle-backend.sh: unsupported arch \"$arch\"" >&2; exit 1 ;;
    esac

    "$UV" python install --no-bin --no-registry --install-dir "$PY_CACHE" "cpython-${PYTHON_VERSION}-macos-${uv_arch}-none"
    src=$(readlink -f "$PY_CACHE/cpython-${PYTHON_VERSION}-macos-${uv_arch}-none")
    dest="$APP/Contents/Resources/runtime/$arch"
    mkdir -p "${dest:h}"
    cp -R "$src" "$dest"

    # Trim what the scheduler and media server never use (headers, Tcl/Tk, IDLE, pip, test suite, duplicate libpython).
    # python-build-standalone links libpython statically into bin/python3.13, and macOS C extensions use dynamic_lookup.
    rm -rf \
        "$dest/BUILD" "$dest/include" "$dest/share" "$dest/lib/pkgconfig" \
        "$dest/bin/idle"* "$dest/bin/pip"* "$dest/bin/pydoc"* "$dest/bin/"*-config \
        "$dest/lib/libpython"* "$dest/lib/libtcl"* "$dest/lib/libtk"* \
        "$dest/lib/tcl"* "$dest/lib/tk"* "$dest/lib/itcl"* "$dest/lib/thread"* \
        "$dest/lib/python${PYTHON_VERSION}/ensurepip" \
        "$dest/lib/python${PYTHON_VERSION}/idlelib" \
        "$dest/lib/python${PYTHON_VERSION}/tkinter" \
        "$dest/lib/python${PYTHON_VERSION}/turtledemo" \
        "$dest/lib/python${PYTHON_VERSION}/pydoc_data" \
        "$dest/lib/python${PYTHON_VERSION}/test" \
        "$dest/lib/python${PYTHON_VERSION}/lib-dynload/_tkinter"* \
        "$dest/lib/python${PYTHON_VERSION}/site-packages"

    sp="$dest/lib/python${PYTHON_VERSION}/site-packages"
    mkdir -p "$sp"
    "$UV" pip install \
        --python-version "$PYTHON_VERSION" \
        --python-platform "${uv_arch}-apple-darwin" \
        --only-binary :all: \
        --target "$sp" \
        -r "$ROOT/requirements.txt"
    rm -rf "$sp/bin"
    find "$dest" -type d -name __pycache__ -exec rm -rf {} +
done

# Pre-compile bytecode before signing so runtime stays read-only (-B) and cold start is fast.
HOST_ARCH=$(uname -m)
COMPILE_PY="$APP/Contents/Resources/runtime/$HOST_ARCH/bin/python3"
if [[ -x $COMPILE_PY ]]; then
    "$COMPILE_PY" -s -m compileall -q -f -d "" "$BACKEND"
    for arch in "${ARCHES[@]}"; do
        "$COMPILE_PY" -s -m compileall -q -f -d "" "$APP/Contents/Resources/runtime/$arch/lib/python${PYTHON_VERSION}"
    done
fi

# Verify every Mach-O binary in the bundled runtimes is relocatable (only system libs or @-relative paths).
"${COMPILE_PY:-python3}" -B -s - "$APP/Contents/Resources/runtime" "$PYTHON_VERSION" <<'PY'
import os, subprocess, sys
root, pyver = sys.argv[1], sys.argv[2]
MAGICS = {b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca"}
bad = []
count = 0
for dp, _, fns in os.walk(root):
    for fn in fns:
        p = os.path.join(dp, fn)
        if os.path.islink(p):
            continue
        with open(p, "rb") as f:
            if f.read(4) not in MAGICS:
                continue
        count += 1
        own_ids = {ln.strip() for ln in subprocess.check_output(["otool", "-D", p], text=True).splitlines()
                   if ln.strip() and not ln.endswith(":")}
        for line in subprocess.check_output(["otool", "-L", p], text=True).splitlines():
            if not line.startswith("\t"):
                continue
            dep = line.strip().split(" (")[0]
            if dep in own_ids:
                continue
            if not (dep.startswith("/usr/lib/") or dep.startswith("/System/Library/") or dep.startswith("@")):
                bad.append((os.path.relpath(p, root), dep))
if bad:
    for rel, dep in bad:
        print(f"bundle-backend.sh: non-relocatable dependency: {rel} -> {dep}", file=sys.stderr)
    sys.exit(1)
print(f"bundled backend + Python {pyver} ({count} Mach-O files checked)")
PY

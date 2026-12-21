#!/bin/zsh
# Build Pinecone.app into ./build (needs only the Xcode Command Line Tools; bundles the scheduler,
# media server and standalone Python for this Mac when uv is installed).
#
#     menubar/build.sh           # self-contained app for this Mac (if uv is installed)
#     menubar/build.sh --thin    # menu bar app only (skip bundling Python)
set -euo pipefail
cd "$(dirname "$0")"
THIN=0
[[ ${1:-} == --thin ]] && THIN=1

swift build -c release
APP=build/Pinecone.app
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp .build/release/Pinecone "$APP/Contents/MacOS/Pinecone"
cp Info.plist "$APP/Contents/Info.plist"
cp icon.icns "$APP/Contents/Resources/icon.icns"

UV=$(command -v uv || true)
for candidate in "$HOME/.local/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
    [[ -z $UV && -x $candidate ]] && UV=$candidate
done

if (( ! THIN )) && [[ -n $UV ]]; then
    ARCH=$(uname -m)
    ./bundle-backend.sh "$APP" "$ARCH"
    "$APP/Contents/Resources/runtime/$ARCH/bin/python3" -B -s - "$APP/Contents/Resources/runtime" python.entitlements <<'PY'
import os, subprocess, sys
root, ent = sys.argv[1], sys.argv[2]
MAGICS = {b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca"}
libs, exes = [], []
for dp, _, fns in os.walk(root):
    for fn in fns:
        p = os.path.join(dp, fn)
        if os.path.islink(p): continue
        with open(p, "rb") as f:
            if f.read(4) not in MAGICS: continue
        (exes if os.path.basename(dp) == "bin" else libs).append(p)
for p in libs:
    subprocess.check_call(["codesign", "--force", "--sign", "-", p], stderr=subprocess.DEVNULL)
for p in exes:
    subprocess.check_call(["codesign", "--force", "--options", "runtime", "--entitlements", ent, "--sign", "-", p], stderr=subprocess.DEVNULL)
PY
elif (( ! THIN )); then
    echo "note: uv not found; built menu bar app without bundled backend (install uv to bundle)" >&2
fi

codesign --force --sign - "$APP"
echo "built $APP"

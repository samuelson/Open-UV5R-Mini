# The pinned outside pieces the container can fetch (docs/CONTAINER.md). Run it from your clone:
#
#   sh container/target.sh                     # into $HOME/deps (put that on a volume, see compose.yaml)
#   DEST=/somewhere sh container/target.sh     # anywhere you can write
#
# It fetches, at the versions .github/workflows/pages.yml and release.yml build with (keep them in step):
#   pi32v2-llvm   the Linux x64 release, SHA-256 checked        -> $DEST/pi32v2-llvm/bin  (make TOOLCHAIN=...)
#   pi32v2-isa    jvitkauskas' CPU and board for the emulator    -> $DEST/pi32v2-isa       (--isa)
#   JieLi's SDK   cpu/br23/liba at the CI's commit, the pieces tools/sdk/fm_libs.sh copies -> build/sdk/
#
# It writes into your clone only what the build ignores (build/sdk/): nothing here goes into git.
set -eu

LLVM_TAG=${LLVM_TAG:-pi32v2-23.1.6-2}
LLVM_SHA256=${LLVM_SHA256:-b9aa6878a3e9863d54f7dea96ec5dd2e4f438b02a1503f7b042fa601bb5e4c22}
JIELI_SDK_COMMIT=${JIELI_SDK_COMMIT:-fdc018de81629e21e594d677cf05f87d288be0f0}
ISA_REPO=${ISA_REPO:-https://github.com/jvitkauskas/pi32v2-isa}
DEST=${DEST:-$HOME/deps}
HERE=$(cd "$(dirname "$0")" && pwd)

WORKFLOWS="$HERE/../.github/workflows"
if [ -f "$WORKFLOWS/pages.yml" ] && ! grep -q "$LLVM_TAG" "$WORKFLOWS/pages.yml"; then
	echo "note: $LLVM_TAG is not the tag the workflows build with any more (grep LLVM_TAG in $WORKFLOWS)" >&2
fi

mkdir -p "$DEST"

if [ -x "$DEST/pi32v2-llvm/bin/clang" ]; then
	echo "== pi32v2-llvm: already at $DEST/pi32v2-llvm"
else
	echo "== pi32v2-llvm $LLVM_TAG"
	url="https://github.com/jvitkauskas/pi32v2-llvm/releases/download/$LLVM_TAG/pi32v2-llvm-${LLVM_TAG#pi32v2-}-linux-x64.tar.xz"
	curl -sSL -o "$DEST/llvm.tar.xz" "$url"
	echo "$LLVM_SHA256  $DEST/llvm.tar.xz" | sha256sum -c -
	mkdir -p "$DEST/pi32v2-llvm"
	tar xJf "$DEST/llvm.tar.xz" -C "$DEST/pi32v2-llvm" --strip-components=1
	rm -f "$DEST/llvm.tar.xz"
fi

if [ -d "$DEST/pi32v2-isa/.git" ]; then
	echo "== pi32v2-isa: already at $DEST/pi32v2-isa"
else
	echo "== pi32v2-isa"
	git clone -q --depth 1 "$ISA_REPO" "$DEST/pi32v2-isa"
fi

echo "== JieLi's libraries (Apache-2.0) into build/sdk/"
SDK="$DEST/jieli-sdk"
if [ ! -f "$SDK/cpu/br23/liba/cpu.a" ]; then
	git init -q "$SDK"
	git -C "$SDK" remote add origin https://github.com/Jieli-Tech/fw-AC63_BT_SDK.git
	git -C "$SDK" sparse-checkout set cpu/br23/liba
	git -C "$SDK" fetch -q --depth 1 origin "$JIELI_SDK_COMMIT"
	git -C "$SDK" checkout -q FETCH_HEAD
fi
sh tools/sdk/fm_libs.sh "$SDK"

cat <<EOF

Ready. From the top of your clone:
  make -j4 TOOLCHAIN=$DEST/pi32v2-llvm/bin           # build/fw/firmware.bin
  make ufw TOOLCHAIN=$DEST/pi32v2-llvm/bin           # build/open-uv5r-mini.ufw (your firmware/ stock file)
  make ufw-nrfb TOOLCHAIN=$DEST/pi32v2-llvm/bin      # the NRFB (stock V0.04) file
  make matching TOOLCHAIN=$DEST/pi32v2-llvm/bin ISA=$DEST/pi32v2-isa
  python emu/uv5r_emu.py --isa $DEST/pi32v2-isa --steps 2000000
EOF

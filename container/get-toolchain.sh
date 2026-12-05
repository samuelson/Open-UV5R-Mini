#!/bin/sh
# The compiler the page needs (toolchain/), copied from the project's published site.
#
#   sh container/get-toolchain.sh [build/site-partial]
#
# llvm.wasm depends on the LLVM version only, not on our sources (docs/WEB-FLASHER.md: "every version is built with the
# site's toolchain"), so this is the same compiler the public page uses — no two-hour build of your own. It prints what
# the site was built from and the SHA-256 of what it saved; the page picks it up on a reload.
#
# It never touches the stock files or the firmware: these are three compiler files plus their licence.
set -eu
SITE=${SITE:-https://megathelegend.github.io/Open-UV5R-Mini}
cd "$(dirname "$0")/.."
DIR=${1:-build/site-partial}

[ -d "$DIR" ] || { echo "no $DIR: run sh container/serve.sh once first (it makes the site)" >&2; exit 1; }

echo "site: $SITE"
printf 'built from: '
curl -fsSL "$SITE/meta.json" | tr -d '\n' || echo '(meta.json not readable)'
echo
mkdir -p "$DIR/toolchain"
for f in llvm.wasm.gz clang-include.json libclang_rt.builtins.a LICENSE.TXT; do
	printf '== %-26s ' "$f"
	if curl -fsSL -o "$DIR/toolchain/$f" "$SITE/toolchain/$f"; then
		echo "$(wc -c < "$DIR/toolchain/$f" | tr -d ' ') bytes"
	else
		echo "not on the site"
	fi
done
sha256sum "$DIR/toolchain/llvm.wasm.gz"
echo
echo "toolchain in $DIR/toolchain — reload http://localhost:8770/flash.html and BUILD works"

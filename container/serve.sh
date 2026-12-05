#!/bin/sh
# Serve the page for a browser on this machine (docs/CONTAINER.md).
#
#   sh container/serve.sh [PORT]            # then open http://localhost:8770/flash.html
#
# It serves build/site when that has been made properly (python web/tools/mksite.py, as the CI does), and otherwise
# makes build/site-partial (container/mksite-partial.py): the real page, the version list and the .ufw checks, but no
# compiler, so BUILD is not available — YOUR OWN FILE and STOCK are.
#
# Web Serial needs a secure page: http://localhost is one, a LAN address is not. So open it on this machine.
set -eu
PORT=${1:-8770}
cd "$(dirname "$0")/.."

if [ -f build/site/toolchain/llvm.wasm.gz ]; then
	DIR=build/site
	echo "serving $DIR (the full site)"
else
	DIR=build/site-partial
	echo "serving $DIR"
	python container/mksite-partial.py "$DIR"
	if [ ! -f "$DIR/toolchain/llvm.wasm.gz" ]; then
		echo "no compiler in it, so BUILD is out: YOUR OWN FILE and STOCK work."
		echo "To build in the page: sh container/get-toolchain.sh   (the project's published llvm.wasm, 20 MB)"
	fi
fi
echo
echo "http://localhost:$PORT/flash.html"
exec python -m http.server "$PORT" --directory "$DIR" --bind 0.0.0.0

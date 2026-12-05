#!/usr/bin/env python3
"""A site good enough to look at the page and flash a file you already have, without llvm.wasm.

  python container/mksite-partial.py build/site-partial

What it makes: the real page (web/, minus its own tools), meta.json, versions/ (the generator's own, from this clone's
git) and sdk/. What is missing is the compiler (toolchain/, about two hours to build: sh web/toolchain/build-wasm.sh)
and the ready-built apps (market/): so BUILD does not work, but step 1 (your radio and files), step 2 (the switches),
step 4 with YOUR OWN FILE or STOCK, and the .ufw checks all do. docs/CONTAINER.md.
"""
import glob
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'web', 'tools'))
import mksite  # noqa: E402


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'site-partial'))
    # keep a compiler and ready-built apps that were fetched or made in there before (container/get-toolchain.sh):
    # move them out of the way first, since the fresh site replaces the whole folder
    kept, tmp = {}, None
    for name in ('toolchain', 'market'):
        src = os.path.join(out, name)
        if os.path.isdir(src):
            tmp = tmp or tempfile.mkdtemp()
            kept[name] = os.path.join(tmp, name)
            shutil.move(src, kept[name])
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    for name, path in kept.items():
        shutil.move(path, os.path.join(out, name))
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    for p in glob.glob(os.path.join(ROOT, 'web', '**', '*'), recursive=True):
        rel = os.path.relpath(p, os.path.join(ROOT, 'web'))
        if os.path.isfile(p) and not rel.startswith(('tools' + os.sep, 'toolchain' + os.sep)) \
                and not rel.startswith(('toolchain' + os.sep, 'market' + os.sep)):
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            shutil.copy(p, os.path.join(out, rel))
    index = mksite.make_versions(out, 5)
    with open(os.path.join(out, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump({'build': index['built'], 'repo': index['repo'], 'head': index['head']}, f, indent=1)
    os.makedirs(os.path.join(out, 'sdk'), exist_ok=True)
    for n in ('cpu.a', 'media.a', 'btctrler.a', 'LICENSE.jieli', 'VERSION.txt'):
        src = os.path.join(ROOT, 'build', 'sdk', n)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out, 'sdk', n))
    tc = 'no toolchain, so BUILD is not available (sh container/get-toolchain.sh)'
    if os.path.isdir(os.path.join(out, 'toolchain')):
        tc = 'toolchain kept: BUILD works'
    print('made %s (%s)' % (out, tc))


if __name__ == '__main__':
    main()

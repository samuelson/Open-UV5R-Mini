#!/usr/bin/env python3
"""Roadmap 1.9: tests of the flasher's update-mode guard (tools/uv5r_flasher.py), on the PC.

    python tests/flasher_guard.py

Checks that the marker of each kind of radio (src/variant/*.c) names exactly the windows src/driver/flash.c may write
with that kind's values, that the guard accepts it only with the rescue warning, refuses markers that reach into VM
or the rest of PRCT, and refuses an app with neither marker nor the stock update mode. Also that the flasher's two
kinds (KINDS: stock file, app windows, loaders, the update mode's windows, VM address) agree with web/lib/ufw.js's,
that an image's kind is read from its app area's directory, and that the page's loader-speed selector, its starting
rate, web/lib/flasher.js's fallback and this tool's LOADER_BAUD agree. With your own stock file in firmware/, it
also checks that the stock app passes as the stock update mode and that a change in its update code is caught.
"""
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import uv5r_flasher as F  # noqa: E402

fails = 0


def check(cond, what):
    global fails
    print('%-60s %s' % (what, 'ok' if cond else 'FAIL'))
    fails += not cond


def main():
    # the windows flash.c allows: the app area and the loader slot of the kind linked in (update.h: vm_end - 0x4000)
    flash = open(os.path.join(ROOT, 'src', 'driver', 'flash.c'), encoding='utf-8').read()
    upd = open(os.path.join(ROOT, 'src', 'update', 'update.h'), encoding='utf-8').read()
    w = re.findall(r'#define WRITABLE\(a, n\) (.*?)\s*$', flash, re.M)
    check(w == ['(IN_AREA(a, n, MAP_FL(MAP_SYSTEM), MAP_FL(MAP_STAGE_END)) || IN_AREA(a, n, UPDATE_STORE_LO, UPDATE_VM_END))',
                'IN_AREA(a, n, MAP_FL(MAP_MODULES), MAP_FL(MAP_STAGE_END))'],
          'src/driver/flash.c WRITABLE: the core never itself, the system never the core')
    m = open(os.path.join(ROOT, 'src', 'module', 'map.h'), encoding='utf-8').read()
    mp = {k: int(v, 16) for k, v in re.findall(r'#define (MAP_\w+)\s+0x([0-9A-Fa-f]+)u', m)}
    core = (mp['MAP_SYSTEM'] - mp['MAP_XIP'] + mp['MAP_FLASH'], mp['MAP_STAGE_END'] - mp['MAP_XIP'] + mp['MAP_FLASH'])
    check(core == (0xA000, 0x7B000) and mp['MAP_CORE'] < mp['MAP_SYSTEM'] < mp['MAP_MODULES'] < mp['MAP_STAGE_END'],
          'src/module/map.h: the core is below everything that may be written')
    check(re.search(r'#define UPDATE_VM_END\s+\(gVariant\.vm_end\)', upd) is not None
          and re.search(r'#define UPDATE_STORE_LO\s+\(UPDATE_VM_END - 0x4000u\)', upd) is not None,
          'src/update/update.h: the slot is the last 16 KB of VM')
    markers = {}
    for kind_, want in (('nrf', (0x94000, 0xFE000)), ('nrfb', (0x95000, 0xFD000))):
        src = open(os.path.join(ROOT, 'src', 'variant', kind_ + '.c'), encoding='utf-8').read()
        val = {k: int(v, 16) for k, v in re.findall(r'\.(vm_addr|vm_end)\s*=\s*0x([0-9A-Fa-f]+)u', src)}
        check((val.get('vm_addr'), val.get('vm_end')) == want, '%s: VM area 0x%X-0x%X' % ((kind_,) + want))
        ms = re.findall(r'"(OPENUV5R-UPDATE-MODE/1 writes=[^"]*)"', src)
        check(len(ms) == 1, '%s: one marker' % kind_)
        markers[kind_] = ms[0].encode() if ms else b''
        spec = ms[0].split('=', 1)[1].rstrip(';') if ms else ''
        mwins = sorted(tuple(int(x, 16) for x in s.split('-')) for s in spec.split(',') if s)
        check(mwins == [core, (want[1] - 0x4000, want[1])], '%s: marker windows = WRITABLE: %s' % (kind_, spec))
    marker = markers['nrf']
    check(F.update_mode_status(markers['nrfb'], None)[0] == 'none', "the NRF windows refuse NRFB's marker")
    check(F.update_mode_status(marker, None, kind='nrfb')[0] == 'none', "the NRFB windows refuse NRF's marker")
    check(F.update_mode_status(markers['nrfb'], None, kind='nrfb')[0] == 'ours',
          "the NRFB windows accept NRFB's marker")

    # The two kinds: tools/uv5r_flasher.py and web/lib/ufw.js must check an image the same way, and the kind of a
    # flash.bin is read from its app area's directory (tools/mkufw.py base_vm, web/lib/ufw.js baseKind).
    js = open(os.path.join(ROOT, 'web', 'lib', 'ufw.js'), encoding='utf-8').read()
    for k, K in F.KINDS.items():
        blk = re.search(r'\n  %s: \{(.*?)\n  \},' % k, js, re.S)
        check(blk is not None, 'web/lib/ufw.js: the %s kind' % k)
        if blk is None:
            continue
        b = blk.group(1)

        def pairs(what):
            m = re.search(what + r': \[\[.*?\]\]', b)
            return sorted(tuple(int(x, 16) for x in a.split(', '))
                          for a in re.findall(r'\[([^\[\]]+)\]', m.group(0))) if m else None
        check(pairs('windows') == sorted(K['windows']), '%s: the app windows, tool and page' % k)
        check(pairs('writes') == sorted(K['writes']), "%s: the update mode's windows, tool and page" % k)
        vm = re.search(r'vm: (0x[0-9A-Fa-f]+)', b)
        sha = re.search(r"stockSha: '([0-9a-f]{64})'", b)
        base = re.search(r"base: '([^']+)'", b)
        check(vm is not None and int(vm.group(1), 16) == K['vm'], '%s: the VM address, tool and page' % k)
        check(sha is not None and sha.group(1) == K['stockSha'], '%s: the pinned stock file, tool and page' % k)
        check(base is not None and base.group(1) == K['base'], '%s: the patch base, tool and page' % k)
        check(sorted(re.findall(r"'([0-9a-f]{64})':", b)) == sorted(K['loaders']),
              '%s: the pinned loaders, tool and page' % k)

        area = bytearray(0x400)                             # an app area's directory, the way mkufw writes one
        area[0x40 + 16:0x40 + 19] = b'VM\0'
        struct.pack_into('<I', area, 0x40 + 4, K['vm'])
        flash = bytearray(0x7B000)
        flash[F.APP_AREA:F.APP_AREA + 0x400] = F.app_area_crypt(bytes(area), 0)
        check(F.kind_of_flash(bytes(flash)) == k, '%s: a flash.bin of this kind is read as %s' % (k, K['label']))
    check(F.kind_of_flash(bytes(0x7B000)) is None, 'a flash.bin with no app area directory: no kind')

    # The loader's speed: the page's selector, the rate it starts on, the JS fallback and the Python tool's default
    # must agree (an update that stops part-way is usually this: docs/UPDATE-MODE.md)
    html = open(os.path.join(ROOT, 'web', 'flash.html'), encoding='utf-8').read()
    page = open(os.path.join(ROOT, 'web', 'app.js'), encoding='utf-8').read()
    jsfl = open(os.path.join(ROOT, 'web', 'lib', 'flasher.js'), encoding='utf-8').read()
    sel = re.search(r'<select id="loader-baud"[^>]*>(.*?)</select>', html, re.S)
    check(sel is not None, 'web/flash.html: a loader-speed selector')
    rates = [int(x) for x in re.findall(r'<option value="(\d+)"', sel.group(1))] if sel else []
    check(rates == sorted(set(rates)) and (not rates or 9600 <= rates[0] and rates[-1] <= 115200),
          'its rates: %s' % ', '.join(str(r) for r in rates))
    start = re.search(r'<option value="(\d+)" selected>', sel.group(1)) if sel else None
    check(start is not None and int(start.group(1)) == F.LOADER_BAUD,
          'it starts on the tool\'s LOADER_BAUD (%d)' % F.LOADER_BAUD)
    dflt = re.search(r'opts\.loaderBaud \?\? (\d+)', jsfl)
    check(dflt is not None and int(dflt.group(1)) == F.LOADER_BAUD,
          'web/lib/flasher.js falls back to the same rate (%s)' % (dflt.group(1) if dflt else 'none found'))
    i = page.find('flashRadio(link, state.img')
    check(i >= 0 and "$('loader-baud')" in page and 'loaderBaud' in page[i:i + 500],
          'web/app.js reads the selector and passes the rate to flashRadio')
    # the radio's own first stage: the checkbox, and app.js passing it (9600 is where its reads time out)
    check(re.search(r'<input type="checkbox" id="app-baud"', html) is not None,
          'web/flash.html: "same speed for the first stage"')
    check("$('app-baud').checked" in page and 'appBaud' in page[i:i + 500],
          'web/app.js passes appBaud to flashRadio')

    app = b'\0' * 64 + marker + b'\0' * 64
    kind, detail = F.update_mode_status(app, None)
    check(kind == 'ours', 'our marker recognised: %s' % detail)
    checks = [('Update mode', kind != 'none', detail)]
    check(F.needs_rescue_warning(checks), 'our update mode still needs the rescue warning')
    for bad in (b'writes=1000-7C000,94000-FE000;', b'writes=1000-94000;', b'writes=FA000-FF000;', b'writes=;',
                b'writes=12;'):
        k, d = F.update_mode_status(b'OPENUV5R-UPDATE-MODE/1 ' + bad, None)
        check(k == 'none', 'refused: %s' % bad.decode())
    check(F.update_mode_status(b'\0' * 1000, None)[0] == 'none', 'no marker, no stock code: refused')
    check(F.update_mode_status(b'', None)[0] == 'none', 'no app: refused')

    stock = os.path.join(ROOT, 'firmware', 'stock-nrf-v0.27.ufw')
    if os.path.exists(stock):
        st = open(stock, 'rb').read()
        _, f = F.ufw_files(st)
        o, n, _ = f['flash.bin']
        _, sapp, _ = F.area_report(st[o:o + n])
        check(F.update_mode_status(sapp, sapp)[0] == 'stock', 'stock app: stock update mode')
        for lo, hi in F.STOCK_UPDATE_CODE:
            b = bytearray(sapp)
            b[(lo + hi) // 2 - F.APP_BASE] ^= 0x01
            if F.update_mode_status(bytes(b), sapp)[0] != 'none':
                check(False, 'change at 0x%08X caught' % ((lo + hi) // 2))
                break
        else:
            check(True, 'a change in any stock update-mode range is caught')
    else:
        print('(no firmware/stock-nrf-v0.27.ufw: stock checks skipped)')

    print('ALL OK' if not fails else '%d FAILED' % fails)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())

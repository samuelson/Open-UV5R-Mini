# A container for the PC side

Everything that doesn't need a radio: the tools, the PC tests, `make check`, and the page's own tests. It saves
installing Python, Node and gcc by hand and keeps them in the versions the project uses. It is **not** a way to turn a
container's browser into a flasher: Web Serial needs Chrome or Edge with the USB cable, on the machine you are sitting
at (see "Flashing", below).

Linux images: on Windows or macOS Docker runs a Linux machine, which is fine for building and testing.

## What is in it

| In | For |
| --- | --- |
| Python 3.11 (with `pyserial`) | `tools/`, `tests/`, `emu/`, `python tools/setup.py` |
| Node 22 | the web tests (`python tests/web_make_host.py`, `tests/*.mjs`) |
| gcc, make | `make check` and the tests that compile our C on the PC |
| git, curl | the repository, and fetching the pinned outside pieces below |

The radio's compiler is **not** in the image (it is a 100 MB download and most changes never need it):
`container/target.sh` fetches it, at the versions `.github/workflows/` builds with. Nothing of Baofeng's is in the
image and nothing of your clone is copied into it: `firmware/` and `build/` are left out (`.dockerignore`), and the
image has no `COPY` — you mount your clone.

## Use it

```sh
docker build -f container/Dockerfile -t open-uv5r-mini .
docker run --rm -v "$PWD":/w open-uv5r-mini make check          # the quick syntax check
docker run --rm -v "$PWD":/w open-uv5r-mini python tests/flasher_guard.py
docker run --rm -it -v "$PWD":/w open-uv5r-mini                 # a shell in your clone
```

Or with compose, which mounts the clone and keeps the fetched compiler in a volume (`compose.yaml`):

```sh
docker compose run --rm pc make check
docker compose run --rm pc python tests/web_make_host.py
docker compose run --rm pc                                      # a shell
```

## What runs, and what needs more

| Command | Needs |
| --- | --- |
| `make check` | nothing |
| `python tests/flasher_guard.py`, `uart_host.py`, `radio_host.py`, `settings_host.py`, `rds_host.py`, `aprs_host.py`, `ook_host.py`, `morse_host.py`, `fcopy_host.py`, `txt_host.py`, `btle_host.py` … | nothing |
| `python tests/web_make_host.py` (Node, reads the Makefile at every commit: the git history is in your mount) | nothing |
| `python tools/setup.py`, `make ufw`, `make ufw-nrfb`, `python tests/update_host.py`, `tools/uv5r_flasher.py` | **your** two files in `firmware/`, mounted (`docs/BUILDING.md` section 2). The image never holds them |
| `make`, `make ufw`, `make ufw-nrfb`, `make matching` | `container/target.sh` (the compiler), and for a flashable `.ufw` also your stock files |
| `emu/*.py` and the `*_emu.mjs` tests | `container/target.sh` (the ISA, as `--isa`), and some also `build/site` |

The stock files stay on your disk: mount the clone and put them in its `firmware/` as usual. AGENTS.md rule 1 (never
in git or an image) is why the image is built without them.

## The radio's compiler, and the other pinned pieces

```sh
docker run --rm -v "$PWD":/w -v open-uv5r-mini-deps:/home/node/deps open-uv5r-mini sh container/target.sh
```

That fetches, SHA-256 checked and at the versions `.github/workflows/pages.yml` and `release.yml` use:

| Piece | What for | Lands in |
| --- | --- | --- |
| pi32v2-llvm (`pi32v2-23.1.6-2`, Linux x64) | the compiler for the radio's CPU | `$HOME/deps/pi32v2-llvm/bin` |
| [pi32v2-isa](https://github.com/jvitkauskas/pi32v2-isa) | the CPU and board the emulator runs | `$HOME/deps/pi32v2-isa` |
| JieLi's SDK, `cpu/br23/liba` | the FM and Bluetooth libraries, through `tools/sdk/fm_libs.sh` | `build/sdk/` |

The volume keeps them between runs (`--rm` keeps nothing else). Then:

```sh
make -j4 TOOLCHAIN=$HOME/deps/pi32v2-llvm/bin           # build/fw/firmware.bin
make ufw TOOLCHAIN=$HOME/deps/pi32v2-llvm/bin           # with your firmware/stock-nrf-v0.27.ufw
python emu/uv5r_emu.py --isa $HOME/deps/pi32v2-isa --steps 2000000
```

With compose the same directory is the `deps` volume: `docker compose run --rm pc sh container/target.sh`, then the
commands above inside `docker compose run --rm pc`.

## Flashing

- **Over the cable, from the command line**: pass the port through and stay in the group that owns it (Linux; the
  group is `dialout` on Debian/Ubuntu, `uucp` on Arch):

  ```sh
  docker run --rm -it -v "$PWD":/w --device=/dev/ttyUSB0 \
      --group-add "$(getent group dialout | cut -d: -f3)" open-uv5r-mini \
      python tools/uv5r_flasher.py --cli --stock firmware/stock-nrfb-v0.04.ufw \
          --firmware build/open-uv5r-mini-nrfb.ufw --loader-baud 19200 --port /dev/ttyUSB0
  ```

  On Windows the cable is inside the Windows machine, so use the Windows `tools/uv5r_flasher.py` or the page there.
- **The web flasher** (`web/flash.html`) needs Chrome or Edge with Web Serial on the machine you plugged the cable
  into. A container's browser can't see the radio: build or download the `.ufw` in the container and flash it from
  your own browser (`docs/WEB-FLASHER.md`).
- No build is known to be safe to flash ([TESTING.md](TESTING.md)). A container proves nothing about a radio.

## Limits

- Your clone's files are written by uid 1000 (the image's `node`, as on most desktops). If yours differs, add
  `--user "$(id -u):$(id -g)" -e HOME=/tmp` and use `DEST=/tmp/deps` for `target.sh`.
- The page's tests that need `build/site` want the WebAssembly toolchain, which takes about two hours to build
  (`docs/WEB-FLASHER.md`); the container has Node, not that toolchain.
- `container/target.sh` prints a note if its `LLVM_TAG` is no longer the one `.github/workflows/` uses: keep the two in
  step.

## See the page locally

The page is `flash.html`, and it is served from a *site folder*, not straight from `web/`. `container/serve.sh` serves
`build/site` when you have it (the real site, from `python web/tools/mksite.py`), and otherwise makes
`build/site-partial` with `container/mksite-partial.py`: the real page, the version list, the `.ufw` checks and, until
you add it, no compiler.

```sh
sh container/serve.sh                    # on this machine, no container needed (needs python)
# or in the container, in front of your clone
docker run --rm -p 127.0.0.1:8770:8770 -v "$PWD":/w open-uv5r-mini sh container/serve.sh
# in the background, so you can keep the terminal:
docker run -d --name uv5r-web -p 127.0.0.1:8770:8770 -v "$PWD":/w open-uv5r-mini sh container/serve.sh
#   docker logs uv5r-web      # what it is serving
#   docker stop uv5r-web && docker rm uv5r-web
```

Open <http://localhost:8770/flash.html> **on the machine the cable is plugged into**: Web Serial needs a secure page,
`http://localhost` is one, and a LAN address is not — so a phone on the same network can look at the page but not
flash from it.

### BUILD in the page (the compiler)

Building firmware in the browser needs `toolchain/` (`llvm.wasm`, 20 MB), which `build-wasm.sh` takes about two hours to
make. If you don't need your own, copy the project's published one — **the compiler depends on the LLVM version, not on
our sources** (`docs/WEB-FLASHER.md`), so it is the same one the public page uses:

```sh
sh container/get-toolchain.sh            # fetches toolchain/ from the Pages site into build/site-partial/
```

It prints what the site was built from and the SHA-256 of what it saved (`78ee5c81…` on 2026-12-05, site build
`v1.0.21-11-g67669a8`). Reload the page afterwards and BUILD works; `container/mksite-partial.py` keeps the folder when
it regenerates the site. Checked with the repo's own test, in a container:

```sh
python tests/web_build_host.py --site build/site-partial --sets 1 --toolchain <pi32v2-llvm>/bin
# ok 67669a8 defaults: web 330592 bytes, native 330592 bytes, identical
# ok 67669a8 nrfb:     web 330592 bytes, native 330592 bytes, identical
```

That is the point of the test: the WebAssembly compiler produces exactly what `make` does, byte for byte, for both
kinds. It needs the native `pi32v2-llvm` of the same version as `llvm.wasm` (`container/target.sh` gives you one).

## What was tried

On Linux with Docker 29 (2026-12-05): the image builds (`node:22-bookworm-slim` + apt), and in it `make check`,
`python tests/flasher_guard.py`, `python tests/web_make_host.py` (2 commits, 8 runs, 0 differ) and a full
`make -j4 TOOLCHAIN=...` (`build/fw/firmware.bin`, exit 0) all pass; `container/target.sh` fetched the compiler
(SHA-256 checked), the ISA and JieLi's libraries. `container/serve.sh` in a container served `build/site-partial`, and
in Chromium the page came up with the build id from `meta.json`, 11 versions in the list and the loader-speed selector
on 19200 — with `toolchain/llvm.wasm.gz` 404 as expected, so BUILD is out there. Not tried: the compose file (that
machine had no compose plugin) — it is the same image and mounts as the `docker run` commands above; a radio; Windows
and macOS hosts.

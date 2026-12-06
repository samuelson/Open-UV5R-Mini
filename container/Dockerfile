# Open-UV5R-Mini: the PC side of the project in a container (docs/CONTAINER.md).
#
#   docker build -f container/Dockerfile -t open-uv5r-mini .
#   docker run --rm -it -v "$PWD":/w open-uv5r-mini                 # a shell in your clone
#   docker run --rm -v "$PWD":/w open-uv5r-mini make check          # the quick syntax check
#   docker run --rm -v "$PWD":/w open-uv5r-mini python tests/flasher_guard.py
#
# In it: Python 3.11 (the tools and the tests, and pyserial for the cable), Node 22 (the web tests), gcc and make
# (make check and the PC tests that compile our C), git and curl. The radio's own compiler is NOT in the image: run
# container/target.sh inside it when you want to build firmware (docs/CONTAINER.md).
#
# Nothing of Baofeng's is in here and nothing of yours is copied in: firmware/ and build/ are kept out by
# .dockerignore, and the image has no COPY — you mount your clone at /w. So it holds tools, never a stock file.
FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 LC_ALL=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# python-is-python3: the Makefile (PYTHON ?= python) and the docs say `python`, not `python3`
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential ca-certificates curl git python3 python-is-python3 python3-serial xz-utils \
 && rm -rf /var/lib/apt/lists/*

# Run as a normal user (the image's own node, uid 1000, as on most desktops): the tests write into the mounted clone
# and root would leave root-owned files there. --user "$(id -u):$(id -g)" overrides it (docs/CONTAINER.md).
# The deps directory is made now so that a named volume on it inherits this ownership.
RUN mkdir -p /home/node/deps /w && chown node:node /home/node/deps /w
USER node
WORKDIR /w

CMD ["bash", "-l"]

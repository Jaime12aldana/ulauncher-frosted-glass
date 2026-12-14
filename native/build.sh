#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -f native_blur.c ]]; then
  echo "Native source is not included in the public repository. See native/README.md." >&2
  exit 1
fi
XML=/usr/share/wayland-protocols/staging/ext-background-effect/ext-background-effect-v1.xml
mkdir -p build
wayland-scanner client-header "$XML" build/ext-background-effect-v1-client-protocol.h
wayland-scanner private-code "$XML" build/ext-background-effect-v1-protocol.c
cc -O2 -fPIC -shared -Wall -Wextra -Wno-missing-field-initializers \
  $(python3-config --includes) \
  $(pkg-config --cflags gtk+-3.0 gdk-wayland-3.0 pygobject-3.0 wayland-client) \
  -Ibuild native_blur.c build/ext-background-effect-v1-protocol.c \
  -o "build/native_blur$(python3-config --extension-suffix)" \
  $(pkg-config --libs gtk+-3.0 gdk-wayland-3.0 pygobject-3.0 wayland-client) -lm

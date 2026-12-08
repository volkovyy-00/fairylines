#!/usr/bin/env bash
# Fairy Lines toolchain for Cursor cloud agents. Toolchain only, no app dependencies.
# uv provides CPython 3.12.8; fnm provides the Node version in .node-version. Idempotent: safe to re-run on a prepared disk.
# Login and interactive shells get our tools first. Plain `bash -c` shells keep the agent daemon's PATH, which this script
# cannot change (on Cursor VMs /exec-daemon/node, v22, can come first there): that one case warns instead of failing.
set -euo pipefail
cd "$(dirname "$0")/.."
PY_VERSION="3.12.8"
NODE_VERSION="$(tr -d '[:space:]v' < .node-version)"

if ! command -v unzip >/dev/null 2>&1 || ! command -v xz >/dev/null 2>&1 || ! command -v curl >/dev/null 2>&1; then
  sudo apt-get update
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates curl unzip xz-utils
fi

mkdir -p "${HOME}/.local/bin"
link_bin() {  # symlink, used for uv, fnm and Node only
  sudo ln -sfn "$2" "/usr/local/bin/$1"
  if [ "$2" != "${HOME}/.local/bin/$1" ]; then ln -sfn "$2" "${HOME}/.local/bin/$1"; fi
}
wrap_bin() {  # exec wrapper, not a symlink: `python3 -m venv` breaks when uv's CPython runs through a symlink
  local tmp
  tmp="$(mktemp)"
  printf '#!/bin/sh\nexec "%s" "$@"\n' "$2" > "${tmp}"
  sudo rm -f "/usr/local/bin/$1"
  sudo install -m 755 "${tmp}" "/usr/local/bin/$1"
  rm -f "${HOME}/.local/bin/$1"
  install -m 755 "${tmp}" "${HOME}/.local/bin/$1"
  rm -f "${tmp}"
}

# Python 3.12.8 via uv
curl -LsSf https://astral.sh/uv/0.13.10/install.sh | env UV_NO_MODIFY_PATH=1 sh
if [ -n "${XDG_BIN_HOME:-}" ] && [ -x "${XDG_BIN_HOME}/uv" ]; then UV_BIN="${XDG_BIN_HOME}/uv"; else UV_BIN="${HOME}/.local/bin/uv"; fi
link_bin uv "${UV_BIN}"
if [ -x "$(dirname "${UV_BIN}")/uvx" ]; then link_bin uvx "$(dirname "${UV_BIN}")/uvx"; fi
"${UV_BIN}" python install "${PY_VERSION}" --no-bin
PY_BIN="$("${UV_BIN}" python find "${PY_VERSION}")"
PY_BIN="$(readlink -f "${PY_BIN}")"
test "$("${PY_BIN}" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')" = "${PY_VERSION}"
for name in python python3 python3.12; do wrap_bin "${name}" "${PY_BIN}"; done

# Node via fnm, version from .node-version
curl -fsSL https://fnm.vercel.app/install | bash -s -- --skip-shell
if [ -n "${XDG_DATA_HOME:-}" ] && [ -x "${XDG_DATA_HOME}/fnm/fnm" ]; then FNM_BIN="${XDG_DATA_HOME}/fnm/fnm"
elif [ -x "${HOME}/.local/share/fnm/fnm" ]; then FNM_BIN="${HOME}/.local/share/fnm/fnm"
else FNM_BIN="${HOME}/.fnm/fnm"; fi
link_bin fnm "${FNM_BIN}"
"${FNM_BIN}" install "${NODE_VERSION}" --progress never
"${FNM_BIN}" default "${NODE_VERSION}"
NODE_BIN="$("${FNM_BIN}" exec --using="${NODE_VERSION}" -- bash -c 'command -v node')"
NODE_DIR="$(dirname "${NODE_BIN}")"
test "$("${NODE_BIN}" --version)" = "v${NODE_VERSION}"
for name in node npm npx corepack; do
  if [ -e "${NODE_DIR}/${name}" ]; then link_bin "${name}" "${NODE_DIR}/${name}"; fi
done

# Put our tools first in login shells (profile.d) and in interactive shells (end of ~/.bashrc, after any image nvm).
printf 'export PATH="${HOME}/.local/bin:/usr/local/bin:${PATH}"\n' | sudo tee /etc/profile.d/fairylines-toolchain.sh >/dev/null
MARK='# fairylines-toolchain'
if ! grep -qF "${MARK}" "${HOME}/.bashrc" 2>/dev/null; then
  printf '\n%s\nexport PATH="${HOME}/.local/bin:/usr/local/bin:${PATH}"\n' "${MARK}" >> "${HOME}/.bashrc"
fi

# Strict checks (any failure exits 1): python3 in plain, login and interactive shells; node in login and interactive
# shells; venv + pip must work through the wrapper in a login shell.
for sh_flag in -c -lc -ic; do
  test "$(bash ${sh_flag} 'python3 --version' 2>/dev/null)" = "Python ${PY_VERSION}"
done
for sh_flag in -lc -ic; do
  test "$(bash ${sh_flag} 'node --version' 2>/dev/null)" = "v${NODE_VERSION}"
done
bash -lc 'd="$(mktemp -d)" && python3 -m venv "$d/v" && "$d/v/bin/python" -c "import encodings, ssl" && "$d/v/bin/pip" --version >/dev/null && rm -rf "$d"'

# Plain non-login shells (bash -c) inherit the agent daemon's PATH; no file written here changes a running daemon's
# environment, so a daemon Node that comes first there is reported, not fatal. Agents follow docs/PRE-DAY.md (bash -lc).
PLAIN_NODE="$(bash -c 'command -v node' 2>/dev/null || true)"
PLAIN_NODE_VERSION="$(bash -c 'node --version' 2>/dev/null || true)"
PLAIN_NOTE=""
if [ "${PLAIN_NODE_VERSION}" != "v${NODE_VERSION}" ]; then
  {
    echo "WARNING: in plain non-login shells (bash -c) node is ${PLAIN_NODE:-missing} (${PLAIN_NODE_VERSION:-no version}), not v${NODE_VERSION}."
    echo "WARNING: that PATH comes from the agent daemon and install.sh cannot change it; login and interactive shells use v${NODE_VERSION}."
    echo "WARNING: run node, npm and npx via bash -lc '...' or with PATH=\"\$HOME/.local/bin:/usr/local/bin:\$PATH\" (npm's shebang finds node on PATH)."
  } >&2
  PLAIN_NOTE=" (plain bash -c shells: see WARNING above)"
fi
echo "fairylines toolchain OK: Python ${PY_VERSION}, node $("${NODE_BIN}" --version), $("${UV_BIN}" --version)${PLAIN_NOTE}"

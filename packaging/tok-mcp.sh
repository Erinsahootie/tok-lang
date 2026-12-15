#!/bin/sh
# tok-mcp - run the Tok MCP server from an installed package.
# Points the server at the installed tool binaries and compiler
# unless the caller already set TOK_TOOLS_DIR / TOK_LANG_DIR.
set -eu
self=$(readlink -f "$0")
prefix=$(CDPATH= cd -- "$(dirname -- "$self")/.." && pwd)
export TOK_TOOLS_DIR=${TOK_TOOLS_DIR:-$prefix/bin}
export TOK_LANG_DIR=${TOK_LANG_DIR:-$prefix/share/tok}
export TOK_MCP_NO_AUTOBUILD=${TOK_MCP_NO_AUTOBUILD:-1}
exec python3 "$prefix/share/tok/mcp/tok_mcp_server.py" "$@"

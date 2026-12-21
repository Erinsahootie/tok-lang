#!/usr/bin/env python3
"""Version consistency: one family version, everywhere.

VERSION (this repo) is the single source of truth. Every sibling
repo's VERSION, every embedded --version string, the MCP server,
and every packaging definition that must carry a literal version
must agree with it. Packaging that can read VERSION at build time
(build-packages.sh, nfpm via substitution, the release workflow)
must do so instead of hardcoding. A stale hardcoded release
version anywhere else fails here.

Run: python3 tests/run_version.py   (siblings optional)
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT.parent
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name +
          (f"  {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


version = (ROOT / "VERSION").read_text().strip()
check("VERSION is semver", bool(re.fullmatch(r"\d+\.\d+\.\d+", version)),
      version)

for sib in ("tok-native-ide", "tok-web-ide"):
    p = WS / sib / "VERSION"
    if p.exists():
        check(f"{sib}/VERSION agrees", p.read_text().strip() == version,
              p.read_text().strip())
    else:
        print(f"SKIP {sib}/VERSION (sibling not present)")

# tokc.py actually reports it
out = subprocess.run([sys.executable, str(ROOT / "tokc.py"), "--version"],
                     capture_output=True, text=True)
check("tokc.py --version", out.stdout.strip() == f"tokc {version}",
      out.stdout + out.stderr)

# embedded --version strings in Tok sources (binaries are verified
# by packaging/build-packages.sh and the installed-package checks)
embedded = [
    (ROOT / "tokc.tok", f'print("tokc {version}\\n")'),
    (WS / "tok-native-ide/ide.tok", f'print("tok-ide {version}\\n")'),
]
for path, needle in embedded:
    if path.exists():
        check(f"{path.name} embeds --version",
              needle in path.read_text(), needle)
    else:
        print(f"SKIP {path} (not present)")

# tok-tools carries its own stage version (never downgraded to
# the family number); its embedded/MCP versions must agree with
# tok-tools/VERSION, and it must not lag the family version.
tools_version = version
tp = WS / "tok-tools/VERSION"
if tp.exists():
    tools_version = tp.read_text().strip()
    check("tok-tools/VERSION not behind family",
          tuple(map(int, tools_version.split(".")))
          >= tuple(map(int, version.split("."))), tools_version)
for src, name in [("pack", "tokpack"), ("index", "tokindex"),
                  ("digest", "tokdigest"), ("patch", "tokpatch"),
                  ("proof", "tokproof"), ("brief", "tokbrief"),
                  ("diag", "tokdiag")]:
    path = WS / f"tok-tools/{src}.tok"
    if path.exists():
        check(f"{path.name} embeds --version",
              f'print("{name} {tools_version}\\n")' in path.read_text())
mcp = WS / "tok-tools/mcp/tok_mcp_server.py"
if mcp.exists():
    sys.path.insert(0, str(mcp.parent))
    import tok_mcp_server
    check("MCP SERVER_VERSION",
          tok_mcp_server.SERVER_VERSION == tools_version,
          tok_mcp_server.SERVER_VERSION)
    sj = json.loads((mcp.parent / "server.json").read_text())
    check("mcp/server.json version", sj["version"] == tools_version,
          sj["version"])

# web IDE header carries it (build.py inlines VERSION)
idx = WS / "tok-web-ide/index.html"
if idx.exists():
    check("web IDE shows version", f"v{version}" in idx.read_text())

# packaging literals that cannot read VERSION must agree
literals = [
    ("packaging/rpm/tok.spec", rf"^Version:\s+{re.escape(version)}$"),
    ("packaging/arch/PKGBUILD", rf"^pkgver={re.escape(version)}$"),
    ("packaging/arch/.SRCINFO", rf"pkgver = {re.escape(version)}$"),
    ("packaging/windows/winget/Erinsahootie.Tok.yaml",
     rf"^PackageVersion: {re.escape(version)}\b"),
    ("packaging/macos/tok.rb", rf'^\s+version "{re.escape(version)}"'),
    ("packaging/debian/changelog", rf"^tok \({re.escape(version)}-1\)"),
    ("CHANGELOG.md", rf"^## {re.escape(version)} —"),
]
for rel, pat in literals:
    text = (ROOT / rel).read_text()
    check(f"{rel} literal version",
          bool(re.search(pat, text, re.M)), pat)

# packaging that can read VERSION must, not hardcode
build = (ROOT / "packaging/build-packages.sh").read_text()
check("build-packages.sh reads VERSION",
      "< VERSION" in build and version not in build)
nfpm = (ROOT / "packaging/nfpm.yaml").read_text()
check("nfpm.yaml version substituted",
      'version: "@VERSION@"' in nfpm and version not in nfpm)
wf = (ROOT / ".github/workflows/release.yml").read_text()
check("release workflow reads VERSION",
      "< VERSION" in wf and f'default: "{version}"' not in wf)

# no stale hardcoded release version outside changelog history
stale = re.compile(r"\b0\.1\.0\b")
allowed = {"CHANGELOG.md", "packaging/debian/changelog",
           "packaging/rpm/tok.spec", "packaging/changelog.yml"}
hits = []
for base in (ROOT, WS / "tok-tools", WS / "tok-native-ide",
             WS / "tok-web-ide"):
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if (not p.is_file() or "dist" in p.parts or "build" in p.parts
                or "__pycache__" in p.parts
                or p.suffix in (".png", ".deb", ".rpm", ".zst", ".gz",
                                ".elf", ".o", ".s")):
            continue
        rel = str(p.relative_to(base))
        if (rel in allowed or rel == "tests/run_version.py"
                or p.name == "CHANGELOG.md"
                or rel.endswith("packaging/debian/changelog")
                or rel.endswith("packaging/rpm/tok.spec")
                or rel.endswith("packaging/changelog.yml")):
            continue
        try:
            text = p.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        if stale.search(text):
            hits.append(f"{base.name}/{rel}")
check("no stale 0.1.0 outside changelog history", not hits,
      ", ".join(hits))

print(f"\nversion {version}: "
      + ("all passed" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)

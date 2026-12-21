# tok.spec - one spec for Fedora/RHEL and openSUSE/SUSE.
# Build from the family source tarball:
#   rpmbuild -ta tok-<version>.tar.gz  (version from VERSION)
# (spec lives at packaging/rpm/tok.spec inside the tarball; or copy
# it to ~/rpmbuild/SPECS and the tarball to ~/rpmbuild/SOURCES,
# then rpmbuild -ba ~/rpmbuild/SPECS/tok.spec)
# Distro notes:
# - Fedora/RHEL: python3, curl, clang, lld names as below; weak
#   deps (Recommends) honoured by dnf. Build needs
#   libX11-devel + clang.
# - openSUSE/SUSE: python3/curl/clang/lld are package names there
#   too (clang/lld are dummy metas over the versioned ones) and
#   the build package is libX11-devel, BUT the X11 runtime
#   package is libX11-6, not libX11, and nothing provides the
#   bare name `libX11`. So the runtime X11 dep below is the
#   soname capability libX11.so.6()(64bit), which Fedora's
#   libX11 and openSUSE's libX11-6 both Provide - one rpm
#   installs on both. (rpmbuild's auto-deps would add the same
#   soname from tok-ide's DT_NEEDED anyway.) zypper honours
#   Recommends unless --no-recommends. %license supported by
#   both (rpm>=4.11).
Name:           tok
# Keep in sync with VERSION (tests/run_version.py checks).
Version:        0.3.0
Release:        1%{?dist}
Summary:        Tok - compiler, AI tools, MCP server and IDEs
License:        MIT
URL:            https://github.com/Erinsahootie/tok-lang
Source0:        https://github.com/Erinsahootie/tok-lang/releases/download/v%{version}/tok-%{version}.tar.gz
BuildRequires:  python3
BuildRequires:  clang
BuildRequires:  libX11-devel
Requires:       python3
Requires:       libX11.so.6()(64bit)
Requires:       curl
Recommends:     clang
Recommends:     lld

%description
Tok is a small programming language designed for an AI to write:
fewest tokens, one way to do each thing, no undefined behaviour,
effects in the signature, and assembly you can predict and verify.
This package installs the whole Tok family: the tokc compiler
(RISC-V and x86-64 assembly), tokpack/tokindex/tokdigest/
tokpatch/tokproof/tokbrief/tokdiag/tokjanitor/tokloop/tokweb (AI tools in Tok), the
tok-mcp MCP server (10 tools), the native Tok IDE (X11) and
the web IDE as static files, plus
examples, the language spec and both books (for humans and AI).

%prep
%autosetup -n tok-%{version}

%build
python3 tokc.py tok-tools/pack.tok --target x86_64 --elf -o tokpack
python3 tokc.py tok-tools/index.tok --target x86_64 --elf -o tokindex
python3 tokc.py tok-tools/digest.tok --target x86_64 --elf -o tokdigest
python3 tokc.py tok-tools/patch.tok --target x86_64 --elf -o tokpatch
python3 tokc.py tok-tools/proof.tok --target x86_64 --elf -o tokproof
python3 tokc.py tok-tools/brief.tok --target x86_64 --elf -o tokbrief
python3 tokc.py tok-tools/diag.tok --target x86_64 --elf -o tokdiag
python3 tokc.py tok-tools/janitor.tok --target x86_64 --elf -o tokjanitor
python3 tokc.py tok-tools/loop.tok --target x86_64 --elf -o tokloop
python3 tokc.py tok-tools/web.tok --target x86_64 --elf -o tokweb
python3 tokc.py tok-native-ide/ide.tok --target x86_64 --elf \
    --link X11 -o tok-ide

%install
install -D -m 0755 tokc.py %{buildroot}%{_bindir}/tokc
install -D -m 0755 tokpack.elf %{buildroot}%{_bindir}/tokpack
install -D -m 0755 tokindex.elf %{buildroot}%{_bindir}/tokindex
install -D -m 0755 tokdigest.elf %{buildroot}%{_bindir}/tokdigest
install -D -m 0755 tokpatch.elf %{buildroot}%{_bindir}/tokpatch
install -D -m 0755 tokproof.elf %{buildroot}%{_bindir}/tokproof
install -D -m 0755 tokbrief.elf %{buildroot}%{_bindir}/tokbrief
install -D -m 0755 tokdiag.elf %{buildroot}%{_bindir}/tokdiag
install -D -m 0755 tokjanitor.elf %{buildroot}%{_bindir}/tokjanitor
%{_bindir}/tokloop
%{_bindir}/tokweb
install -D -m 0755 tokloop.elf %{buildroot}%{_bindir}/tokloop
%{_bindir}/tokweb
install -D -m 0755 tokweb.elf %{buildroot}%{_bindir}/tokweb
install -D -m 0755 tok-ide.elf %{buildroot}%{_bindir}/tok-ide
install -D -m 0755 packaging/tok-mcp.sh %{buildroot}%{_bindir}/tok-mcp
install -D -m 0644 VERSION %{buildroot}%{_datadir}/tok/VERSION
install -D -m 0644 tokc.py %{buildroot}%{_datadir}/tok/tokc.py
install -D -m 0644 tokc.tok %{buildroot}%{_datadir}/tok/tokc.tok
install -D -m 0644 book/Tok-for-AI.md \
    %{buildroot}%{_datadir}/tok/book/Tok-for-AI.md
install -D -m 0644 tok-tools/mcp/tok_mcp_server.py \
    %{buildroot}%{_datadir}/tok/mcp/tok_mcp_server.py
install -D -m 0644 tok-web-ide/index.html \
    %{buildroot}%{_datadir}/tok/web-ide/index.html
mkdir -p %{buildroot}%{_mandir}/man1
sed "s/@VERSION@/%{version}/g" packaging/tokc.1 > %{buildroot}%{_mandir}/man1/tokc.1
mkdir -p %{buildroot}%{_docdir}/tok/examples \
         %{buildroot}%{_docdir}/tok/book \
         %{buildroot}%{_datadir}/tok/tools
cp examples/*.tok %{buildroot}%{_docdir}/tok/examples/
cp book/*.md %{buildroot}%{_docdir}/tok/book/
cp tok-tools/pack.tok tok-tools/index.tok tok-tools/digest.tok \
    tok-tools/patch.tok tok-tools/proof.tok tok-tools/brief.tok \
    tok-tools/diag.tok tok-tools/janitor.tok tok-tools/loop.tok tok-tools/web.tok \
    %{buildroot}%{_datadir}/tok/tools/
cp tok-native-ide/ide.tok %{buildroot}%{_datadir}/tok/
cp README.md SPEC.md CHANGELOG.md tok-tools/tokpack.md \
    tok-tools/tokindex.md tok-tools/tokdigest.md \
    tok-tools/tokpatch.md tok-tools/tokproof.md \
    tok-tools/tokbrief.md tok-tools/tokdiag.md \
    tok-tools/tokjanitor.md tok-tools/tokloop.md tok-tools/tokweb.md tok-tools/tokweb.md tok-tools/FOR-AI.md \
    %{buildroot}%{_docdir}/tok/

%check
./tokpack.elf --selftest
./tokindex.elf --selftest
./tokdigest.elf --selftest
./tokpatch.elf --selftest
./tokproof.elf --selftest
./tokbrief.elf --selftest
./tokdiag.elf --selftest
./tokjanitor.elf --selftest
./tokloop.elf --selftest
./tokweb.elf --selftest
./tok-ide.elf --selftest

%files
%license LICENSE
%doc %{_docdir}/tok
%{_bindir}/tokc
%{_bindir}/tokpack
%{_bindir}/tokindex
%{_bindir}/tokdigest
%{_bindir}/tokpatch
%{_bindir}/tokproof
%{_bindir}/tokbrief
%{_bindir}/tokdiag
%{_bindir}/tokjanitor
%{_bindir}/tokloop
%{_bindir}/tokweb
%{_bindir}/tok-ide
%{_bindir}/tok-mcp
%{_datadir}/tok
%{_mandir}/man1/tokc.1*

%changelog
* Mon Dec 21 2026 Erin (Erinsahootie) <Erinsahootie@users.noreply.github.com> - 0.3.0-1
- Family minor bump: riscv64-linux + wasm targets, math
  builtins, compiler fixes from AI-written corpora.
* Tue Dec 15 2026 Erin (Erinsahootie) <Erinsahootie@users.noreply.github.com> - 0.2.0-1
- Feature stage: Windows/macOS cross-build targets (not yet run
  on real hardware), modules, error values, f64 floats,
  self-hosted optimiser parity, tokdiag (seven tools, MCP
  10 tools), native IDE stage, family versioning from VERSION.
* Mon Dec 15 2026 Erin (Erinsahootie) <Erinsahootie@users.noreply.github.com> - 0.1.0-1
- First packaged release: whole Tok family (compiler, tools,
  MCP server, native + web IDEs, examples, spec, books, man page).

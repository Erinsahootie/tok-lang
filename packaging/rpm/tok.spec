# tok.spec - one spec for Fedora/RHEL and openSUSE/SUSE.
# Build from the family source tarball:
#   rpmbuild -ta tok-0.1.0.tar.gz
# (spec lives at packaging/rpm/tok.spec inside the tarball; or copy
# it to ~/rpmbuild/SPECS and the tarball to ~/rpmbuild/SOURCES,
# then rpmbuild -ba ~/rpmbuild/SPECS/tok.spec)
# Distro notes:
# - Fedora/RHEL: python3, libX11, curl, clang, lld names as below;
#   weak deps (Recommends) honoured by dnf. Build needs
#   libX11-devel + clang.
# - openSUSE/SUSE: same runtime names in Leap/Tumbleweed; build
#   package is libX11-devel there too. zypper honours Recommends
#   unless --no-recommends. %license supported by both (rpm>=4.11).
Name:           tok
Version:        0.1.0
Release:        1%{?dist}
Summary:        Tok - compiler, AI tools, MCP server and IDEs
License:        MIT
URL:            https://github.com/Erinsahootie/tok-lang
Source0:        https://github.com/Erinsahootie/tok-lang/releases/download/v%{version}/tok-%{version}.tar.gz
BuildRequires:  python3
BuildRequires:  clang
BuildRequires:  libX11-devel
Requires:       python3
Requires:       libX11
Requires:       curl
Recommends:     clang
Recommends:     lld

%description
Tok is a small programming language designed for an AI to write:
fewest tokens, one way to do each thing, no undefined behaviour,
effects in the signature, and assembly you can predict and verify.
This package installs the whole Tok family: the tokc compiler
(RISC-V and x86-64 assembly), tokpack/tokindex/tokdigest/
tokpatch/tokproof/tokbrief (AI tools written in Tok), the
tok-mcp MCP server (9 tools), the native Tok IDE (X11) and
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
install -D -m 0755 tok-ide.elf %{buildroot}%{_bindir}/tok-ide
install -D -m 0755 packaging/tok-mcp.sh %{buildroot}%{_bindir}/tok-mcp
install -D -m 0644 tokc.py %{buildroot}%{_datadir}/tok/tokc.py
install -D -m 0644 tokc.tok %{buildroot}%{_datadir}/tok/tokc.tok
install -D -m 0644 book/Tok-for-AI.md \
    %{buildroot}%{_datadir}/tok/book/Tok-for-AI.md
install -D -m 0644 tok-tools/mcp/tok_mcp_server.py \
    %{buildroot}%{_datadir}/tok/mcp/tok_mcp_server.py
install -D -m 0644 tok-web-ide/index.html \
    %{buildroot}%{_datadir}/tok/web-ide/index.html
install -D -m 0644 packaging/tokc.1 %{buildroot}%{_mandir}/man1/tokc.1
mkdir -p %{buildroot}%{_docdir}/tok/examples \
         %{buildroot}%{_docdir}/tok/book \
         %{buildroot}%{_datadir}/tok/tools
cp examples/*.tok %{buildroot}%{_docdir}/tok/examples/
cp book/*.md %{buildroot}%{_docdir}/tok/book/
cp tok-tools/pack.tok tok-tools/index.tok tok-tools/digest.tok \
    tok-tools/patch.tok tok-tools/proof.tok tok-tools/brief.tok \
    %{buildroot}%{_datadir}/tok/tools/
cp tok-native-ide/ide.tok %{buildroot}%{_datadir}/tok/
cp README.md SPEC.md CHANGELOG.md tok-tools/tokpack.md \
    tok-tools/tokindex.md tok-tools/tokdigest.md \
    tok-tools/tokpatch.md tok-tools/tokproof.md \
    tok-tools/tokbrief.md %{buildroot}%{_docdir}/tok/

%check
./tokpack.elf --selftest
./tokindex.elf --selftest
./tokdigest.elf --selftest
./tokpatch.elf --selftest
./tokproof.elf --selftest
./tokbrief.elf --selftest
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
%{_bindir}/tok-ide
%{_bindir}/tok-mcp
%{_datadir}/tok
%{_mandir}/man1/tokc.1*

%changelog
* Mon Dec 15 2026 Erin (Erinsahootie) <Erinsahootie@users.noreply.github.com> - 0.1.0-1
- First packaged release: whole Tok family (compiler, tools,
  MCP server, native + web IDEs, examples, spec, books, man page).

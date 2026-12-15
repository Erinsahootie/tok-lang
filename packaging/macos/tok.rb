# DRAFT Homebrew formula for Tok — NOT published yet.
# url/sha256 are the real v0.2.0 release tarballs (verified
# against the release SHA256SUMS, 2026-12-15). Intel tarball was
# smoke-run on GitHub's Intel macOS runner; arm64 was cross-built
# on Intel and verified (arch, ad-hoc signature, version) but NOT
# executed on Apple Silicon yet — arm64-macos codegen is
# tokc.py-only (tokc.tok emits no arm64). Binaries are ad-hoc
# signed, not notarised. Before publishing (own tap first):
# `brew audit --strict tok`, install + `brew test tok` on real
# Intel and Apple Silicon Macs.
class Tok < Formula
  desc "Small programming language designed for an AI to write"
  homepage "https://github.com/Erinsahootie/tok-lang"
  version "0.2.0" # keep in sync with ../../VERSION
  license "MIT"

  on_arm do
    url "https://github.com/Erinsahootie/tok-lang/releases/download/v0.2.0/tok-0.2.0-macos-arm64.tar.gz"
    sha256 "4e04d52f7e17e9f9c0c81a97fb306dd65a7ad9b1a423730871b3214e1a322b88"
  end
  on_intel do
    url "https://github.com/Erinsahootie/tok-lang/releases/download/v0.2.0/tok-0.2.0-macos-x86_64.tar.gz"
    sha256 "74f74bc9b3a89d11c307191ae2269035c96820f57daffe31e3fcb7ac66e3b724"
  end

  depends_on "python@3.12"

  def install
    # Real tarball layout (packaging/build-macos.sh): bin/tokc +
    # all ten tools, tokc.py + docs/examples/book/wiki at the root.
    bin.install Dir["bin/*"]
    libexec.install "tokc.py"
    (bin/"tokc.py").write <<~EOS
      #!/bin/sh
      exec "#{Formula["python@3.12"].opt_bin}/python3" "#{libexec}/tokc.py" "$@"
    EOS
    doc.install "README.md", "SPEC.md", "CHANGELOG.md",
                "README-MACOS.txt", "examples", "book", "wiki"
    pkgshare.install "web-ide"
  end

  def caveats
    <<~EOS
      tokc needs clang (Xcode command-line tools) to assemble/link
      --exe output; assembly-only mode needs neither.
      Binaries are ad-hoc signed, not notarised. On Apple Silicon
      the arm64 tarball is cross-built and not yet proven on real
      hardware, and --target arm64-macos needs tokc.py (the native
      tokc does not emit arm64 yet).
    EOS
  end

  test do
    # TODO verify on a real Mac before publishing.
    assert_match "tokc 0.2.0", shell_output("#{bin}/tokc --version")
    (testpath/"hello.tok").write <<~EOS
      fn main() !io {
        print("hello from tok\\n")
      }
    EOS
    # x86_64 target: the native tokc emits it on both arches.
    system bin/"tokc", testpath/"hello.tok", "--target", "x86_64-macos",
           "-o", testpath/"hello"
    assert_predicate testpath/"hello.s", :exist?
  end
end

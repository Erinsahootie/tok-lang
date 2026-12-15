# DRAFT Homebrew formula for Tok — NOT published, NOT installable yet.
# Placeholder URL and placeholder sha256 (TODO). The dist/ 0.1.0
# packages predate Windows/macOS support and were not rebuilt; no
# macOS tarball exists yet, and neither macOS target has run on a
# real Mac (arm64-macos is tokc.py-only; tokc.tok emits no arm64).
# Before publishing (own tap first): publish real tarballs, fill in
# real url/sha256 per architecture, then `brew audit --strict tok`,
# install + `brew test tok` on real Intel and Apple Silicon Macs.
class Tok < Formula
  desc "Small programming language designed for an AI to write"
  homepage "https://github.com/Erinsahootie/tok-lang"
  version "0.1.0" # TODO placeholder — set to the real release version
  license "MIT"

  # TODO placeholder URLs + sha256 — replace with the real release
  # assets. All-zeroes sha256 on purpose so this draft can never
  # install by accident.
  on_arm do
    url "https://github.com/Erinsahootie/tok-lang/releases/download/v0.1.0/tok-0.1.0-macos-arm64.tar.gz"
    sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  end
  on_intel do
    url "https://github.com/Erinsahootie/tok-lang/releases/download/v0.1.0/tok-0.1.0-macos-x86_64.tar.gz"
    sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  end

  depends_on "python@3.12"

  def install
    # Proposed tarball layout (see README.md in this directory):
    #   lib/tok/tokc.py, share/doc/tok/{examples,book,...}
    libexec.install "lib/tok/tokc.py"
    (bin/"tokc").write <<~EOS
      #!/bin/sh
      exec "#{Formula["python@3.12"].opt_bin}/python3" "#{libexec}/tokc.py" "$@"
    EOS
    doc.install Dir["share/doc/tok/*"]
  end

  def caveats
    <<~EOS
      tokc needs clang (Xcode command-line tools) to assemble/link
      --exe output; assembly-only mode needs only Python 3.
      macOS targets are cross-built so far and not yet proven on
      real hardware; arm64-macos codegen is tokc.py-only.
    EOS
  end

  test do
    # TODO verify on a real Mac before publishing. Assembly-only
    # compile: no clang needed, checks the compiler runs at all.
    (testpath/"hello.tok").write <<~EOS
      fn main() !io {
        print("hello from tok\\n")
      }
    EOS
    system bin/"tokc", testpath/"hello.tok", "--target", "arm64-macos",
           "-o", testpath/"hello"
    assert_predicate testpath/"hello.s", :exist?
  end
end

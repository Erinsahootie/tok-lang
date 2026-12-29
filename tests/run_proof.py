#!/usr/bin/env python3
# GPL-3.0-or-later. Phase-0 promise checker tests (docs/PROOF.md).
import subprocess, sys, tempfile, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "proof"))
import tokprove

def check(src):
    return [tokprove.prove_fn(f) for f in tokprove.parse_program(src)]

cases = []
def case(name, cond):
    cases.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)

# ledger example all proved
src = open(os.path.join(os.path.dirname(__file__), "..",
                        "proof/examples/ledger.tok")).read()
case("ledger supply/balance/clamp proved",
     all(ok for ok, _ in check(src)))

# false promise caught with counterexample (minting from nowhere)
ok, cex = check("""
fn mint(bal:i64, amt:i64) -> i64
  promise amt >= 0 && bal >= 0 && bal <= 1000 && amt <= 1000
  ensures ret == bal
{ ret bal + amt }
""")[0]
case("false promise not proved", not ok)
case("counterexample found", cex and cex["amt"] > 0)

# missing promise bound: negative balance possible
ok, cex = check("""
fn spend(bal:i64, amt:i64) -> i64
  promise amt >= 0 && bal <= 1000 && amt <= 1000
  ensures ret >= 0
{ ret bal - amt }
""")[0]
case("unbounded spend not proved + cex", not ok and cex)

# overflow: mathematically true, i64 wraps -> must refuse
ok, _ = check("""
fn inc(x:i64) -> i64
  ensures ret == x + 1
{ ret x + 1 }
""")[0]
case("overflow-unbounded refused", not ok)
ok, _ = check("""
fn inc(x:i64) -> i64
  promise x < 9223372036854775807
  ensures ret == x + 1 && ret > x
{ ret x + 1 }
""")[0]
case("overflow-bounded proved", ok)

# branches + disjunction ensures
ok, _ = check("""
fn absish(x:i64) -> i64
  promise x >= -1000000 && x <= 1000000
  ensures ret >= 0 && (ret == x || ret == 0 - x)
{
  if x < 0 { ret 0 - x } else { ret x }
}
""")[0]
case("branch/disjunction proved", ok)

# nonlinear rejected honestly, not approximated
try:
    check("fn sq(x:i64) -> i64\n ensures ret >= 0\n{ ret x * x }\n")
    case("nonlinear rejected", False)
except SyntaxError:
    case("nonlinear rejected", True)

# strip -> plain Tok compiles with today's tokc and runs
plain = tokprove.strip(src) + """
fn main() !io {
  print(transfer_from(100, 30))
  print("\\n")
  print(supply_after(100, 50, 30))
  print("\\n")
}
"""
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "ledger.tok"); open(f, "w").write(plain)
    r = subprocess.run([sys.executable,
                        os.path.join(os.path.dirname(__file__), "..", "tokc.py"),
                        f, "--target", "x86_64", "--exe", "-o",
                        os.path.join(d, "ledger")],
                       capture_output=True, text=True)
    case("stripped compiles tokc x86_64", r.returncode == 0)
    if r.returncode == 0:
        out = subprocess.run([os.path.join(d, "ledger.elf")],
                             capture_output=True, text=True)
        case("stripped runs 70/150", out.stdout == "70\n150\n")

bad = [n for n, ok in cases if not ok]
print(f"{len(cases)-len(bad)}/{len(cases)} proof tests pass")
print("COMPLETED SUCCESS!!!" if not bad else "COMPLETELY FAILED!!!")
sys.exit(1 if bad else 0)

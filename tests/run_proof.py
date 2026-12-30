#!/usr/bin/env python3
# GPL-3.0-or-later. Promise tests: phase-0 standalone checker
# plus phase-1/2/3/4 tokc.py --prove (docs/PROOF.md). Both-compilers
# parity lives in tests/run_selfhost.py (prove/* cases).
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

# nonlinear: bounded square proved (phase 4); unbounded
# square refused (overflow obligation); truly unbounded
# x*y rejected honestly, not approximated
ok, _ = check("fn sq(x:i64) -> i64\n promise x >= -100 && x <= 100\n"
              " ensures ret >= 0 && ret <= 10000\n{ ret x * x }\n")[0]
case("phase4 tokprove bounded square proved", ok)
ok, _ = check("fn sq(x:i64) -> i64\n ensures ret >= 0\n"
              "{ ret x * x }\n")[0]
case("phase4 tokprove unbounded square refused (overflow)", not ok)
try:
    check("fn f(x:i64, y:i64) -> i64\n ensures ret >= 0\n"
          "{ ret x * y }\n")
    case("phase4 tokprove unbounded x*y rejected", False)
except SyntaxError as ex:
    case("phase4 tokprove unbounded x*y rejected",
         "nonlinear term rejected" in str(ex))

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


# ---- phase 1: tokc.py --prove (both compilers in run_selfhost)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tokc
LEDGER_MAIN = src + 'fn main() !io { print(supply_after(100, 50, 30)) }\n'
try:
    asm = tokc.compile_source(LEDGER_MAIN, "x86_64", prove=True)
    case("tokc.py --prove ledger proved", True)
except Exception as ex:
    case("tokc.py --prove ledger proved", False); print(ex)
try:
    tokc.compile_source(
        "fn mint(bal:i64, amt:i64) -> i64\n"
        "  promise amt >= 0 && bal >= 0 && bal <= 1000 && amt <= 1000\n"
        "  ensures ret == bal\n{ ret bal + amt }\n"
        "fn main() !io { print(mint(1, 2)) }\n",
        "x86_64", prove=True)
    case("tokc.py --prove mint rejected + cex", False)
except tokc.Err as ex:
    case("tokc.py --prove mint rejected + cex",
         "counterexample bal=0, amt=1, ret=1" in str(ex))
# shape validation runs even without --prove
try:
    tokc.compile_source(
        "fn f(x:i64) -> i64\n  promise x > 0\n{ ret x }\n"
        "fn main() !io { print(f(1)) }\n", "x86_64")
    case("clause shape validated without --prove", False)
except tokc.Err as ex:
    case("clause shape validated without --prove",
         "promise without ensures" in str(ex))
# zero runtime cost: proved asm == clauses-removed asm (modulo
# source-comment lines)
import re as _re
plain = "\n".join(l for l in LEDGER_MAIN.splitlines()
                  if not _re.match(r"\s*(promise|ensures)\b", l))
strip_c = lambda a: [l for l in a.splitlines()
                     if not l.strip().startswith("#")]
case("zero runtime cost (asm identical)",
     strip_c(tokc.compile_source(LEDGER_MAIN, "x86_64", prove=True)) ==
     strip_c(tokc.compile_source(plain, "x86_64")))

# ---- phase 2: struct invariants, sum/each, loop invariants
def proves(src):
    try:
        tokc.compile_source(src, "x86_64", prove=True)
        return True, ""
    except tokc.Err as ex:
        return False, str(ex)

LEDGER2 = """
struct Ledger { supply:i64, a:i64, b:i64,
  invariant supply == a + b && a >= 0 && b >= 0 }
fn transfer(p:Ledger, amt:i64) -> Ledger
  promise amt >= 0 && amt <= p.a
  ensures ret.supply == p.supply && ret.a == p.a - amt &&
          ret.b == p.b + amt
{
  q := p
  q.a -= amt
  q.b += amt
  ret q
}
fn main() !io {
  p := Ledger{supply:100, a:70, b:30}
  q := transfer(p, 20)
  print(q.a)
}
"""
ok, err = proves(LEDGER2)
case("phase2 struct invariant transfer proved", ok)
ok, err = proves(LEDGER2.replace("q.b += amt", "q.b += amt + 1"))
case("phase2 minting struct fn rejected",
     not ok and "promise not proved for fn transfer" in err)
ok, err = proves("""
struct Ledger { supply:i64, a:i64, b:i64,
  invariant supply == a + b }
fn skim(p:Ledger) -> Ledger { q := p; q.a += 1; ret q }
fn main() !io { print(1) }
""")
case("phase2 invariant-return proved without clauses (mint caught)",
     not ok and "promise not proved for fn skim" in err)
TOTAL = """
fn total(xs:[]i64) -> i64
  promise each(xs) >= 0 && sum(xs) <= 1000000
  ensures ret == sum(xs) && ret >= 0
{
  acc := 0
  for x in xs invariant acc == seen && acc >= 0 { acc += x }
  ret acc
}
fn main() !io { print(total([1, 2, 3])) }
"""
ok, err = proves(TOTAL)
case("phase2 sum total via for-slice seen/each proved", ok)
ok, err = proves(TOTAL.replace("each(xs) >= 0 && ", ""))
case("phase2 unbounded each rejected (preservation)",
     not ok and "loop invariant preservation not proved" in err)
COUNT = """
fn count(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret == n
{
  acc := 0
  for i in 0..n invariant acc == i { acc += 1 }
  ret acc
}
fn main() !io { print(count(5)) }
"""
ok, err = proves(COUNT)
case("phase2 for-range acc invariant proved", ok)
ok, err = proves(COUNT.replace("acc == i", "acc == i + 1"))
case("phase2 false loop invariant rejected (initiation)",
     not ok and "loop invariant initiation not proved" in err)
ok, err = proves(COUNT.replace(" invariant acc == i", ""))
case("phase2 loop without invariant rejected",
     not ok and "loop without invariant in proved fn" in err)
ok, err = proves("""
fn count(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret == n
{
  acc := 0
  for acc < n invariant acc <= n { acc += 1 }
  ret acc
}
fn main() !io { print(count(5)) }
""")
case("phase2 for-cond invariant proved (partial correctness)", ok)
try:
    tokc.compile_source(
        "fn f(xs:[]i64) -> i64 { ret sum(xs) }\n"
        "fn main() !io { print(f([1])) }\n", "x86_64")
    case("phase2 sum in ordinary code rejected", False)
except tokc.Err as ex:
    case("phase2 sum in ordinary code rejected",
         "sum is promise-only" in str(ex))
# user fn named sum still shadows in ordinary code (compat)
try:
    tokc.compile_source(
        "fn sum(xs:[]i64) -> i64 { ret len(xs) }\n"
        "fn main() !io { print(sum([1, 2])) }\n", "x86_64")
    case("phase2 user fn sum shadows promise builtin", True)
except tokc.Err:
    case("phase2 user fn sum shadows promise builtin", False)
# invariant syntax in ordinary code compiles unchanged
try:
    tokc.compile_source(
        "fn main() !io { acc := 0\n"
        "  for i in 0..5 invariant acc == i { acc += 1 }\n"
        "  print(acc) }\n", "x86_64")
    case("phase2 ordinary invariant compiles without --prove", True)
except tokc.Err:
    case("phase2 ordinary invariant compiles without --prove", False)
# zero runtime cost with struct + loop invariants
proved2 = """
struct Ledger { supply:i64, a:i64, b:i64,
  invariant supply == a + b && a >= 0 && b >= 0
}
fn transfer(p:Ledger, amt:i64) -> Ledger
  promise amt >= 0 && amt <= p.a
  ensures ret.supply == p.supply
{
  q := p
  q.a -= amt
  q.b += amt
  ret q
}
fn count(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret == n
{
  acc := 0
  for i in 0..n invariant acc == i { acc += 1 }
  ret acc
}
fn main() !io { print(count(5)) }
"""
plain2 = """
struct Ledger { supply:i64, a:i64, b:i64 }
fn transfer(p:Ledger, amt:i64) -> Ledger
{
  q := p
  q.a -= amt
  q.b += amt
  ret q
}
fn count(n:i64) -> i64
{
  acc := 0
  for i in 0..n { acc += 1 }
  ret acc
}
fn main() !io { print(count(5)) }
"""
case("phase2 zero runtime cost (asm identical)",
     strip_c(tokc.compile_source(proved2, "x86_64", prove=True)) ==
     strip_c(tokc.compile_source(plain2, "x86_64")))
# standalone tokprove strip() removes invariant clauses too
stripped = tokprove.strip(LEDGER2 + TOTAL)
case("phase2 tokprove strip removes invariants",
     "invariant" not in stripped and "promise" not in stripped
     and "ensures" not in stripped)


# ---- phase 3: proved-fn calls, element mutation, division, !T
P3 = """
fn inc(x:i64) -> i64
  promise x >= 0 && x < 1000
  ensures ret == x + 1
{ ret x + 1 }
fn inc2(x:i64) -> i64
  promise x >= 0 && x < 998
  ensures ret == x + 2
{
  y := inc(x)
  ret inc(y)
}
fn half(a:i64) -> i64
  promise a >= 0 && a <= 1000
  ensures ret >= 0 && ret * 2 <= a && a - ret * 2 <= 1
{ ret a / 2 }
fn bump(xs:[]i64, i:i64) -> i64
  promise i >= 0 && i < len(xs) && each(xs) >= 0 &&
          each(xs) <= 1000 && sum(xs) <= 1000
  ensures ret >= 1 && sum(xs) <= 1000
{
  xs[i] += 1
  ret xs[i]
}
fn sdiv(a:i64, b:i64) -> !i64
  promise b >= 0 && a >= 0 && a <= 1000
  ensures (ok(ret) && ret >= 0) || (!ok(ret) && err(ret) == 1)
{
  if b == 0 { ret err(1) }
  ret ok(a / b)
}
fn use_div(a:i64, b:i64) -> !i64
  promise b >= 0 && a >= 0 && a <= 1000
  ensures (ok(ret) && ret >= 0) || (!ok(ret) && err(ret) == 1)
{
  x := sdiv(a, b)?
  ret ok(x)
}
fn use_match(a:i64, b:i64) -> i64
  promise b >= 0 && a >= 0 && a <= 1000
  ensures ret >= 0
{
  x := match sdiv(a, b) { Ok(v) => v, Err(e) => e }
  ret x
}
fn down(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0
{
  if n == 0 { ret 0 }
  m := down(n - 1)
  ret m
}
fn main() !io { print(inc2(1)) }
"""
ok, err = proves(P3)
case("phase3 calls/div/mutation/!T/match/recursion proved", ok)
ok, err = proves(P3.replace("x < 998", "x < 1000"))
case("phase3 call promise not proved at call site",
     not ok and "promise of inc not proved at call site" in err)
ok, err = proves("""
fn f(xs:[]i64, i:i64) -> i64
  promise i >= 0
  ensures ret >= 0
{ ret xs[i] }
fn main() !io { print(1) }
""")
case("phase3 index bounds not proved",
     not ok and "index bounds not proved" in err)
ok, err = proves("""
fn f(a:i64, b:i64) -> i64
  promise a >= 0 && a <= 1000
  ensures ret >= 0
{ ret a / b }
fn main() !io { print(1) }
""")
case("phase3 division by zero not proved impossible",
     not ok and "division by zero not proved impossible" in err)
ok, err = proves("""
fn g(x:i64) -> i64 { ret x + 1 }
fn f(x:i64) -> i64
  promise x >= 0 && x < 1000
  ensures ret == x + 1
{
  y := g(x)
  ret y
}
fn main() !io { print(1) }
""")
case("phase3 call to unproved fn rejected",
     not ok and "call to unproved fn g" in err)
SUMAFTER = """
fn total(xs:[]i64) -> i64
  promise each(xs) >= 0 && each(xs) <= 1000 &&
          sum(xs) <= 1000000
  ensures ret == sum(xs)
{
  acc := 0
  for x in xs invariant acc == seen { acc += x }
  ret acc
}
fn bump_total(xs:[]i64, i:i64) -> i64
  promise i >= 0 && i < len(xs) && each(xs) >= 0 &&
          each(xs) <= 999 && sum(xs) <= 999999
  ensures ret == sum(xs) + 1
{
  xs[i] += 1
  y := total(xs)
  ret y
}
fn main() !io { print(1) }
"""
ok, err = proves(SUMAFTER)
case("phase3 mutation sum update + weakened each bound", ok)
ok, err = proves("""
fn m(a:i64) -> i64
  promise a <= 0 && a >= -1000
  ensures ret <= 0 && ret >= -2
{ ret a % 3 }
fn main() !io { print(1) }
""")
case("phase3 modulo sign proved", ok)
# zero runtime cost with calls/div/mutation/!T clauses
plain3 = "\n".join(l for l in P3.splitlines()
                   if not _re.match(r"\s*(promise|ensures)\b", l)
                   and "promise" not in l and "ensures" not in l)
# multi-line clauses above leave continuation lines; use a
# single-line-clause program for the asm comparison instead
P3Z = """
fn inc(x:i64) -> i64
  promise x >= 0 && x < 1000
  ensures ret == x + 1
{ ret x + 1 }
fn f(x:i64) -> i64
  promise x >= 0 && x < 998
  ensures ret == x + 2
{
  y := inc(x)
  ret inc(y)
}
fn main() !io { print(f(1)) }
"""
plain3 = "\n".join(l for l in P3Z.splitlines()
                   if not _re.match(r"\s*(promise|ensures)\b", l))
case("phase3 zero runtime cost (asm identical)",
     strip_c(tokc.compile_source(P3Z, "x86_64", prove=True)) ==
     strip_c(tokc.compile_source(plain3, "x86_64")))


# ---- phase 4: termination, jumps in loops, nested calls,
# nonlinear, clause division/index, stronger div facts,
# counterexamples for division/mutation
DEC = """
fn down(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0
  decreases n
{
  if n == 0 { ret 0 }
  ret down(n - 1)
}
fn main() !io { print(down(3)) }
"""
ok, err = proves(DEC)
case("phase4 decreases recursion proved (total)", ok)
ok, err = proves(DEC.replace("down(n - 1)", "down(n)"))
case("phase4 non-decreasing recursion rejected",
     not ok and "decreases measure not proved to decrease "
     "at recursive call to down" in err)
ok, err = proves(DEC.replace("n >= 0", "n >= -5"))
case("phase4 negative measure rejected",
     not ok and "decreases measure not proved nonnegative" in err)
ok, err = proves("""
fn g(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0
  decreases n
{ ret f(n - 1) }
fn f(n:i64) -> i64
  promise n >= -1 && n <= 1000
  ensures ret >= 0
{
  if n <= 0 { ret 0 }
  ret g(n)
}
fn main() !io { print(g(3)) }
""")
case("phase4 mutual recursion missing decreases rejected",
     not ok and "termination not proved: recursive call to f "
     "has no decreases clause" in err)
ok, err = proves("""
fn count(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret == 0
{
  x := n
  for x > 0 invariant x >= 0 decreases x { x -= 1 }
  ret x
}
fn main() !io { print(count(3)) }
""")
case("phase4 for-cond decreases proved (total)", ok)
ok, err = proves("""
fn count(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0
{
  x := n
  for x > 0 invariant x >= 0 decreases x { x += 1 }
  ret x
}
fn main() !io { print(count(3)) }
""")
case("phase4 for-cond bad measure rejected",
     not ok and "decreases measure not proved to decrease" in err)
ok, err = proves("""
fn f(n:i64) -> i64
  promise n >= 0 && n <= 100
  ensures ret >= 0 && ret <= n
{
  acc := 0
  for i in 0..n invariant acc >= 0 && acc <= i {
    if i == 3 { continue }
    if i == 50 { break }
    acc += 1
  }
  ret acc
}
fn main() !io { print(f(3)) }
""")
case("phase4 break/continue in proved loop proved", ok)
ok, err = proves("""
fn f(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0 && ret <= n
{
  x := 0
  for x < n invariant x >= 0 && x <= n {
    if x == 2 { ret x }
    x += 1
  }
  ret x
}
fn main() !io { print(f(3)) }
""")
case("phase4 ret inside proved loop proved", ok)
ok, err = proves("""
fn inc(x:i64) -> i64
  promise x >= 0 && x < 1000
  ensures ret == x + 1
{ ret x + 1 }
fn f(x:i64) -> i64
  promise x >= 0 && x < 100
  ensures ret == 2 * x + 3
{ ret inc(x) + inc(x + 1) }
fn main() !io { print(f(3)) }
""")
case("phase4 nested proved-fn calls in expression proved", ok)
ok, err = proves("""
fn sq(x:i64) -> i64
  promise x >= -100 && x <= 100
  ensures ret >= 0 && ret <= 10000
{ ret x * x }
fn main() !io { print(sq(3)) }
""")
case("phase4 nonlinear bounded square proved", ok)
ok, err = proves("""
fn f(x:i64, y:i64) -> i64
  ensures ret >= 0
{ ret x * y }
fn main() !io { print(f(3, 4)) }
""")
case("phase4 unbounded nonlinear rejected honestly",
     not ok and "nonlinear term rejected: sign/bounds of both "
     "factors not provable" in err)
ok, err = proves("""
fn f(a:i64, b:i64) -> i64
  promise b != 0 && b >= -10 && b <= 10 && a >= -100 &&
          a <= 100 && a / b >= 0
  ensures ret >= 0
{ ret a / b }
fn main() !io { print(f(3, 2)) }
""")
case("phase4 division inside clause proved (guard first)", ok)
ok, err = proves("""
fn f(xs:[]i64) -> i64
  promise len(xs) >= 1 && xs[0] >= 0 && xs[0] <= 100
  ensures ret >= 0 && ret <= 100
{ ret xs[0] }
fn main() !io { print(f([1])) }
""")
case("phase4 element read inside clause proved", ok)
# regression: phase-3 variable-divisor fact for a<=0, b<0 was
# unsound (ret > 0 for -7 % -2 was proved); fixed in phase 4
ok, err = proves("""
fn f(a:i64, b:i64) -> i64
  promise a == -7 && b == -2
  ensures ret <= 0 && ret >= -1
{ ret a % b }
fn main() !io { print(f(3, 2)) }
""")
case("phase4 div facts a<0 b<0 sound (regression)", ok)
ok, err = proves("""
fn f(a:i64, b:i64) -> i64
  promise a == -7 && b == -2
  ensures ret > 0
{ ret a % b }
fn main() !io { print(f(3, 2)) }
""")
case("phase4 div facts a<0 b<0 false claim rejected + cex",
     not ok and "counterexample a=-7, b=-2, ret=-1" in err)
ok, err = proves("""
fn f(a:i64) -> i64
  promise a >= 0 && a <= 100
  ensures ret > 0
{ ret a / 2 }
fn main() !io { print(f(3)) }
""")
case("phase4 counterexample for division fn",
     not ok and "counterexample a=0, ret=0" in err)
ok, err = proves("""
fn f(a:i64) -> i64
  promise a >= 0 && a <= 100
  ensures ret == 2
{
  xs := [1, 2]
  xs[0] = a
  ret xs[0] + 1
}
fn main() !io { print(f(3)) }
""")
case("phase4 counterexample for mutation fn",
     not ok and "counterexample a=0, ret=1" in err)
# zero runtime cost with decreases + invariant decreases
P4Z = """
fn down(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0
  decreases n
{
  if n == 0 { ret 0 }
  ret down(n - 1)
}
fn count(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret == 0
{
  x := n
  for x > 0 invariant x >= 0 decreases x { x -= 1 }
  ret x
}
fn main() !io { print(down(3)) }
"""
plain4 = "\n".join(l for l in P4Z.splitlines()
                   if not _re.match(
                       r"\s*(promise|ensures|decreases)\b", l)
                   and "invariant" not in l)
plain4 = plain4.replace("for x > 0  {", "for x > 0 {")
case("phase4 zero runtime cost (asm identical)",
     strip_c(tokc.compile_source(P4Z, "x86_64", prove=True)) ==
     strip_c(tokc.compile_source(plain4, "x86_64")))
# standalone tokprove subset: decreases + clause division
ok, _ = check("""
fn f(n:i64) -> i64
  promise n >= 0 && n <= 100
  ensures ret == n
  decreases n
{ ret n }
""")[0]
case("phase4 tokprove decreases nonnegative proved", ok)
ok, cex = check("""
fn f(a:i64, b:i64) -> i64
  promise b > 0 && b <= 10 && a >= 0 && a <= 100 && a / b >= 0
  ensures ret >= 0
{ ret a / b }
""")[0]
case("phase4 tokprove clause division proved", ok)
stripped = tokprove.strip(DEC)
case("phase4 tokprove strip removes decreases",
     "decreases" not in stripped and "promise" not in stripped)


bad = [n for n, ok in cases if not ok]
print(f"{len(cases)-len(bad)}/{len(cases)} proof tests pass")
print("COMPLETED SUCCESS!!!" if not bad else "COMPLETELY FAILED!!!")
sys.exit(1 if bad else 0)

## Part II: Foundations — values, control flow, slices, and strings

Part I introduced Tok and why it looks the way it does. This part
slows down and works through the foundations one idea at a time:
twenty short units, each built around a complete program you can
compile and run, followed by a line-by-line reading, the pitfalls
that actually bite people, and an exercise with a worked solution.
Nothing here needs files, command-line arguments, or the clock —
every program is deterministic, so the output printed under it is
the output you will get, byte for byte.

To run any program in this part, save it as (say) `prog.tok` and
compile it for x86-64 Linux:

```
python3 tokc.py prog.tok --target x86_64 --exe -o prog
./prog.elf
```

The same source also compiles for Tok's other targets; this part
sticks to one target so the commands stay short. A few conventions
hold throughout. Every complete program is in a `tok` fence and has
a `fn main() !io` — the `!io` because `main` prints. The exact
output follows in a `text` fence. Short fragments that are *not*
complete programs (usually a deliberate mistake) are in plain
fences or inline code, never in a `tok` fence, so anything you copy
out of a `tok` fence compiles as-is. There are no format strings in
Tok, so printing is always a sequence of `print` calls: `print(x)`
writes a value with no newline, and `print("\n")` ends the line.
That looks verbose at first. By Unit 20 you will be writing your
own formatting helpers and will see exactly what a format string
was doing for you — and what it was hiding.

One more piece of advice before we start: type the programs in and
change them. Change a constant, predict the new output *before*
you run it, then check. The exercises are written for that loop.
Tok is small enough that most surprises are real information about
the language, not trivia — when the output disagrees with your
prediction, one of the pitfalls in that unit probably explains
why.

### Unit 2.1 — Values and arithmetic

Almost everything in Tok is a value: a number, a `bool`, a slice.
The workhorse number type is `i64`, a signed 64-bit integer with
the range -9223372036854775808 to 9223372036854775807. A plain
integer literal such as `42` is untyped until context gives it a
type; in a declaration like `x := 42` it defaults to `i64`. You can
write large literals readably with underscores (`1_000_000`) and
bit patterns in hex (`0xff` is 255). There are no binary literals —
hex is the one bit-pattern spelling — and no implicit conversions
ever: if a value is a `u8` and you need an `i64`, you write
`i64(x)` and the conversion is visible in the source. That rule
sounds strict, but it means a reader never has to guess which
conversions the compiler inserted.

Arithmetic uses the familiar operators `+`, `-`, `*`, `/`, `%`
with familiar precedence: `*`, `/`, `%` bind tighter than `+` and
`-`, operators of equal precedence associate to the left, and
parentheses override everything. When in doubt, parenthesise —
parentheses cost a couple of tokens and buy certainty. The one
behaviour that surprises people from other languages is overflow:
in Tok it is *defined*. `i64` arithmetic wraps modulo 2^64, so
adding 1 to the largest `i64` gives the smallest `i64`, every
time, on every target, optimised or not. There is no undefined
behaviour for the optimiser to exploit, which is why the wrap in
the program below is a guarantee, not an accident of one build.

Money is the classic reason to prefer integers: prices in cents
are exact, and the only rounding is the rounding you write
yourself. The program below prices an order in cents, applies an
8 percent tax with an explicit integer division (which truncates —
Unit 2.2 is devoted to exactly what that means), and then shows
precedence, literal spellings, wrapping, and a narrow `u8` value
wrapping in its own smaller world.

```tok
fn main() !io {
  price := 1299
  qty := 3
  subtotal := price * qty
  tax := subtotal * 8 / 100
  total := subtotal + tax
  print("subtotal=")
  print(subtotal)
  print("\n")
  print("tax=")
  print(tax)
  print("\n")
  print("total=")
  print(total)
  print("\n")
  print(2 + 3 * 4)
  print("\n")
  print((2 + 3) * 4)
  print("\n")
  print(10 - 4 - 3)
  print("\n")
  print(1_000_000 + 0xff)
  print("\n")
  big := 9223372036854775807
  print(big + 1)
  print("\n")
  print(big + 2)
  print("\n")
  small := u8(200)
  small += 100
  print(small)
  print("\n")
}
```

```text
subtotal=3897
tax=311
total=4208
14
20
3
1000255
-9223372036854775808
-9223372036854775807
44
```

**Reading it line by line.**

- `price := 1299` declares a variable. `:=` means "declare and
  initialise"; the type is inferred from the value, here `i64`.
  Every variable in Tok is mutable — there is no separate
  immutable declaration — so the interesting question is never
  "may I assign to this?" but "what does it hold now?"
- `subtotal := price * qty` is 1299 * 3 = 3897 cents. Each
  intermediate result gets its own name. That is deliberate style:
  a named intermediate can be printed while debugging, and the
  name documents the unit (cents, not dollars).
- `tax := subtotal * 8 / 100` evaluates left to right at equal
  precedence: (3897 * 8) / 100 = 31176 / 100 = 311. The exact tax
  is 311.76 cents; integer division discards the fraction. Note
  the order matters: `subtotal / 100 * 8` would give 38 * 8 = 304,
  losing precision before multiplying. Multiply first, divide
  last is the standard integer-arithmetic habit.
- `print("subtotal=")` then `print(subtotal)` then
  `print("\n")`: three calls make one line. `print` knows the
  type of its argument — a string slice prints as text, an `i64`
  as decimal — so no format string is needed to tell it.
- `2 + 3 * 4` is 14 because `*` binds tighter than `+`;
  `(2 + 3) * 4` is 20 because parentheses go first.
  `10 - 4 - 3` is 3, not 9, because `-` associates to the left:
  it is `(10 - 4) - 3`.
- `1_000_000 + 0xff` is 1000255. Underscores in literals are
  ignored by the compiler and exist purely for the reader; hex
  `0xff` is 255.
- `big + 1` wraps to -9223372036854775808, the smallest `i64`,
  and `big + 2` wraps to one more than that. Think of `i64` as a
  circle of 2^64 values rather than a line: stepping past the end
  arrives at the beginning. This is the same arithmetic the
  hardware does, which is why it is fast and predictable.
- `small := u8(200)` makes a byte. `small += 100` computes
  300 modulo 256 = 44. Narrow types wrap in their own width, in
  declarations, compound assignments, arguments, and returns
  alike. The literal `100` adapts to `u8` because it fits; a
  literal that does not fit, such as `small += 300`, is a compile
  error rather than a silent wrap — write `u8(300)` if the wrap
  is what you mean.

**Invariant to remember.** Every `i64` operation gives the exact
mathematical result reduced modulo 2^64 into the signed range.
If your values stay far from the edges — prices, counts, lengths
— wrapping never happens and arithmetic is ordinary school
arithmetic. The moment a value *can* approach 9.22e18, wrapping
becomes part of the design and must be reasoned about, as it is
in hashing and checksum code.

**Pitfalls.**

- Writing `9223372036854775808` bare. That magnitude fits no
  integer type and is a compile error; only the negated form
  `-9223372036854775808` (the smallest `i64`) is accepted.
- Expecting `price * qty / 100` and `price / 100 * qty` to agree.
  Integer division truncates at each step, so order changes the
  answer. Multiply first, divide last.
- Assuming overflow traps or is undefined. It wraps, definedly.
  If you need a check, write the check.
- Mixing types: `small + price` where `small` is `u8` and
  `price` is `i64` does not compile. Convert explicitly:
  `i64(small) + price`.
- Reaching for `++`. There is none; write `x += 1`, which says
  exactly when the increment happens.
- Forgetting that `print` adds no newline and no spaces. If two
  numbers run together in the output, a `print(" ")` or
  `print("\n")` is missing.

**Exercise.** A rectangle is 17 by 9. Print its area and its
perimeter, each on its own line. Then convert 754 minutes into
whole hours and leftover minutes and print those on two lines.
Use only integer arithmetic.

**Solution.**

```tok
fn main() !io {
  width := 17
  height := 9
  print(width * height)
  print("\n")
  print(2 * (width + height))
  print("\n")
  minutes := 754
  print(minutes / 60)
  print("\n")
  print(minutes % 60)
  print("\n")
}
```

```text
153
52
12
34
```

The perimeter needs the parentheses: `2 * width + height` would
be 43, not 52. The minutes conversion previews the next unit:
`754 / 60` is 12 and `754 % 60` is 34, and indeed
12 * 60 + 34 = 754. That identity — quotient times divisor plus
remainder equals the original — always holds in Tok, even with
negative numbers, as we are about to see.

### Unit 2.2 — Division and modulo, including signs

Division is where integer arithmetic stops matching school
arithmetic, so Tok pins it down completely. `/` truncates toward
zero: `7 / 2` is 3 and `-7 / 2` is -3, not -4. `%` is defined by
the identity `a == (a / b) * b + a % b`, which forces the
remainder to take the sign of the dividend (the left operand):
`-7 % 2` is -1, and `7 % -2` is 1. This is the same convention as
C, Rust, and the x86-64 `idiv` instruction, so the compiled code
is a single hardware division with no fix-up. Python programmers
should note the difference: Python floors, Tok truncates, and
`-7 // 2` in Python is -4 where Tok's `-7 / 2` is -3.

Two cases trap instead of producing a value. Dividing or taking
a remainder by zero stops the program with
`trap: division by zero` and exit code 1 — a defined stop with a
message, never a crash into garbage. The other hardware trap,
the smallest `i64` divided by -1 (whose true quotient,
9223372036854775808, does not fit), is special-cased by the
compiler: it wraps to the smallest `i64`, and the corresponding
remainder is 0, consistent with the identity and with the
wrapping rule from Unit 2.1.

Truncation is the right default for splitting magnitudes, but
some problems — calendar arithmetic, wrapping an index into a
ring, bucketing by time — want *floor* division, where the
remainder always has the divisor's sign and `-7` divided by `2`
gives quotient -4 and remainder 1. The exercise builds that from
the truncating primitives with a small correction. First, the
program below prints the full sign table and checks the identity
on every row, so you can see the convention rather than trust it.

```tok
fn show(a:i64, b:i64) !io {
  print(a)
  print(" / ")
  print(b)
  print(" = ")
  print(a / b)
  print("  rem ")
  print(a % b)
  print("  check ")
  print((a / b) * b + a % b)
  print("\n")
}
fn main() !io {
  show(7, 2)
  show(-7, 2)
  show(7, -2)
  show(-7, -2)
  show(6, 3)
  show(-6, 3)
  show(1, 5)
  show(-1, 5)
  lo := -9223372036854775808
  print(lo / -1)
  print("\n")
  print(lo % -1)
  print("\n")
}
```

```text
7 / 2 = 3  rem 1  check 7
-7 / 2 = -3  rem -1  check -7
7 / -2 = -3  rem 1  check 7
-7 / -2 = 3  rem -1  check -7
6 / 3 = 2  rem 0  check 6
-6 / 3 = -2  rem 0  check -6
1 / 5 = 0  rem 1  check 1
-1 / 5 = 0  rem -1  check -1
-9223372036854775808
0
```

**Reading it line by line.**

- `fn show(a:i64, b:i64) !io` declares a helper that prints, so
  it carries `!io`; `main` calls it, so `main` carries `!io` too.
  Functions get a full unit later (2.11); here `show` exists so
  the sign table is one call per row instead of nine prints per
  row.
- Inside `show`, `a / b` and `a % b` are computed three times
  between them. That is fine for a demonstration; in real code
  you would bind `q := a / b` and `r := a % b` once, both for
  speed and so the identity check reads as `q * b + r`.
- The `check` column prints `(a / b) * b + a % b` and it equals
  `a` on every row, including the negative ones. That identity
  is the definition of `%` in Tok: whatever `/` truncates away,
  `%` hands back, with the dividend's sign.
- Rows `1 / 5 = 0 rem 1` and `-1 / 5 = 0 rem -1` show truncation
  toward zero in its purest form: a quotient whose magnitude is
  below 1 becomes 0, and the whole dividend lands in the
  remainder.
- `lo / -1` prints the smallest `i64` again — the wrap — and
  `lo % -1` prints 0. On x86-64 the raw `idiv` instruction would
  raise a fault here; the compiler emits a check so the defined
  result happens instead. You will almost never write this case
  on purpose, but a fuzzer or an adversary might, and the
  language has an answer ready.

**Invariant to remember.** For any `a` and any nonzero `b`:
`a == (a / b) * b + a % b`, `a / b` is the true quotient with its
fraction discarded toward zero, and `a % b` is either 0 or has
the sign of `a`, with magnitude below `|b|`. If a proof or a
comment in your code needs one of those facts, cite this unit.

**Pitfalls.**

- Assuming `%` is always nonnegative. In Tok `-7 % 2` is -1. If
  you use a remainder as an index or a bucket number and the
  dividend can be negative, you need the floor correction from
  the exercise, or an explicit `if r < 0 { r += b }`.
- Dividing by a variable that can be zero. It traps — cleanly,
  with a message, but the program stops. Guard first:
  `if b != 0 { ... }`.
- Writing `a / b * b` expecting `a`. Truncation already happened;
  `7 / 2 * 2` is 6.
- Confusing `%` with a percentage. It is remainder, always.
- Expecting `-1 / 5` to be -1 (floor). It is 0 (truncation).

**Exercise.** Write `floor_div(a, b)` and `floor_mod(a, b)`
functions (assume `b` is nonzero) that round the quotient toward
negative infinity, so the remainder has the divisor's sign.
Print both for (-7, 2), (7, -2), and (6, 3). Hint: start from the
truncating `q` and `r`; correct only when `r` is nonzero and its
sign disagrees with `b`'s.

**Solution.**

```tok
fn floor_div(a:i64, b:i64) -> i64 {
  q := a / b
  r := a % b
  if r != 0 && ((r < 0 && b > 0) || (r > 0 && b < 0)) {
    q -= 1
  }
  ret q
}
fn floor_mod(a:i64, b:i64) -> i64 {
  r := a % b
  if r != 0 && ((r < 0 && b > 0) || (r > 0 && b < 0)) {
    r += b
  }
  ret r
}
fn show(a:i64, b:i64) !io {
  print(a)
  print(" floor-div ")
  print(b)
  print(" = ")
  print(floor_div(a, b))
  print("  floor-mod ")
  print(floor_mod(a, b))
  print("\n")
}
fn main() !io {
  show(-7, 2)
  show(7, -2)
  show(6, 3)
}
```

```text
-7 floor-div 2 = -4  floor-mod 1
7 floor-div -2 = -4  floor-mod -1
6 floor-div 3 = 2  floor-mod 0
```

The correction condition is the heart of it. When the truncating
remainder is nonzero and points the opposite way from the
divisor, the true floor quotient is one less and the floor
remainder is `r + b`, which flips it to the divisor's sign while
keeping `a == q * b + r`. When the division is exact, or the
signs already agree, truncating and flooring coincide and no
correction happens. Note that `floor_div` and `floor_mod` each
recompute the correction independently; a production version
would compute the pair once, but Tok functions return one value,
so the pair version waits for structs in a later part.

### Unit 2.3 — Bitwise operations and shifts

Sometimes a value is not a quantity but a set of flags, a packed
record, or a pattern of bits to be masked, shifted, and tested.
Tok's bitwise operators work on `i64` only — both operands must
be `i64` (untyped literals adapt), so a `u8` byte must be widened
with `i64(c)` before masking. The operators are `&` (and), `|`
(or), `^` (exclusive or), `~` (bitwise not, unary), `<<` (shift
left), and `>>` (shift right), with compound assignment forms
`&=`, `|=`, `^=`, `<<=`, `>>=`. Precedence is Rust-like, not
C-like: shifts sit below `+` and `-` (so `1 << 2 + 1` is
`1 << 3` = 8), then `&`, then `^`, then `|`, and all of them bind
tighter than comparisons, so `x & 0xff == 0` means
`(x & 0xff) == 0` with no parentheses needed. C programmers, who
have been bitten by the opposite rule for decades, should savour
that sentence.

Shifts have two defined behaviours worth memorising. First, `>>`
is arithmetic: it sign-extends, so `-16 >> 2` is -4, and shifting
a negative number right never makes it positive. (There is no
separate logical shift; to treat a value as unsigned bits, mask
after shifting.) Second, the shift count is masked to 6 bits —
`count & 63` — exactly as the hardware does. `1 << 64` is
`1 << 0` = 1, and `8 >> -1` is `8 >> 63`. No trap, no undefined
behaviour, but also no warning: if your count can reach 64, the
masking is part of your program's meaning whether you intended
it or not, so guard or clamp counts that come from data.

The classic use is permission-style flags: one bit per fact, set
with `|`, cleared with `& ~`, toggled with `^`, tested with `&`.
The second classic use is packing several small fields into one
word and extracting them with shift-and-mask, which the exercise
does with a colour. The program below does flags, field
extraction from a hex constant, and the shift rules, including a
hand-rolled population count that tests eight bits one at a time
(loops arrive in Unit 2.7 and make this shorter).

```tok
fn main() !io {
  read := 1
  write := 2
  exec := 4
  perms := read | write
  print(perms)
  print("\n")
  print(perms & exec)
  print("\n")
  perms |= exec
  print(perms)
  print("\n")
  perms &= ~write
  print(perms)
  print("\n")
  perms ^= read
  print(perms)
  print("\n")
  word := 0x1234
  print(word & 0xff)
  print("\n")
  print((word >> 8) & 0xff)
  print("\n")
  print(1 << 10)
  print("\n")
  print(1 << 2 + 1)
  print("\n")
  print(-16 >> 2)
  print("\n")
  print(1 << 64)
  print("\n")
  print(~0)
  print("\n")
  bits := 0
  v := 0xb5
  if v & 1 != 0 { bits += 1 }
  if v & 2 != 0 { bits += 1 }
  if v & 4 != 0 { bits += 1 }
  if v & 8 != 0 { bits += 1 }
  if v & 16 != 0 { bits += 1 }
  if v & 32 != 0 { bits += 1 }
  if v & 64 != 0 { bits += 1 }
  if v & 128 != 0 { bits += 1 }
  print(bits)
  print("\n")
}
```

```text
3
0
7
5
4
52
18
1024
8
-4
1
-1
5
```

**Reading it line by line.**

- `read`, `write`, `exec` are ordinary `i64` variables holding
  1, 2, 4 — one bit each. Tok has no `const` keyword in the
  subset; a variable that is never assigned after declaration is
  a constant by discipline, and the name carries the meaning.
- `perms := read | write` is binary 011 = 3. `perms & exec` is
  0, meaning "the exec bit is not set" — testing a flag is an
  `&` against its bit, and the result is the bit value or 0, not
  a `bool`. Compare against 0 (or against the flag) to get a
  `bool`: `perms & exec != 0`.
- `perms |= exec` sets the bit: 3 | 4 = 7. Setting an already-set
  bit is harmless, which is why `|=` is the safe way to grant a
  permission.
- `perms &= ~write` clears the write bit: `~write` is every bit
  except bit 1, and ANDing keeps everything else. 7 becomes 5
  (101: read and exec). Clearing an already-clear bit is also
  harmless.
- `perms ^= read` toggles: 5 ^ 1 = 4. Toggling twice restores
  the original, which makes `^` the right tool for "flip this
  setting" and for checksums.
- `word & 0xff` extracts the low byte of 0x1234: 0x34 = 52.
  `(word >> 8) & 0xff` shifts the high byte down and masks:
  0x12 = 18. The parentheses around the shift are not strictly
  needed (`>>` binds tighter than `&`) but they show the intent:
  shift first, then mask.
- `1 << 2 + 1` prints 8, proving shift binds looser than `+`:
  it is `1 << (2 + 1)`. If you meant `(1 << 2) + 1` = 5, you
  must write the parentheses.
- `-16 >> 2` is -4: arithmetic shift, sign preserved, equivalent
  to dividing by 4 with rounding toward negative infinity for
  this exact case. `1 << 64` is 1: the count 64 masks to 0.
- `~0` is -1, every bit set. In two's complement, `~x` is always
  `-x - 1`, a fact that occasionally simplifies flag arithmetic.
- The population count tests each bit of 0xb5 (10110101) and
  finds five set bits. The condition `v & 1 != 0` parses as
  `(v & 1) != 0` thanks to the precedence rule above.

**Invariant to remember.** Bitwise operators act on all 64 bits
independently and never trap; shifts move bits and fill with
zeros on the left shift and with copies of the sign bit on the
right shift, with the count taken modulo 64. If you can draw the
64 boxes, you can predict the result — there is no other hidden
state.

**Pitfalls.**

- Using `&` where you mean `&&` (or the reverse). `&` is bitwise
  on `i64`; `&&` is logical on `bool` and short-circuits. Tok's
  type checking catches most swaps, because the operand types
  differ.
- Forgetting the count mask: a loop that shifts by a growing
  count will wrap around at 64 instead of producing 0.
- Shifting a `u8` or `i32` directly. Bitwise is `i64`-only;
  widen with `i64(x)` first, narrow back with `u8(...)` if the
  result must be a byte.
- Writing `1 << n` for large `n` expecting a big power of two:
  `1 << 63` is the smallest `i64` (the sign bit), and
  `1 << 64` is 1.
- Testing a flag with `if perms & exec` — the condition must be
  a `bool`, so write `if perms & exec != 0`. Tok never treats a
  nonzero integer as true.

**Exercise.** Pack a colour with red 18, green 52, blue 86 into
one `i64` as `(r << 16) | (g << 8) | b`, print the packed value,
then unpack and print the three components on separate lines.
Also write an `is_pow2(n)` function returning a `bool` and print
its result for 64 and for 48. Hint: a positive power of two has
exactly one bit set, so `n & (n - 1)` clears it to 0.

**Solution.**

```tok
fn is_pow2(n:i64) -> bool {
  ret n > 0 && n & (n - 1) == 0
}
fn main() !io {
  r := 18
  g := 52
  b := 86
  packed := (r << 16) | (g << 8) | b
  print(packed)
  print("\n")
  print((packed >> 16) & 0xff)
  print("\n")
  print((packed >> 8) & 0xff)
  print("\n")
  print(packed & 0xff)
  print("\n")
  print(is_pow2(64))
  print("\n")
  print(is_pow2(48))
  print("\n")
}
```

```text
1193046
18
52
86
true
false
```

The packed value is 0x123456 = 1193046 — the components were
chosen so the hex spells itself out, a trick worth stealing when
you test packing code. Unpacking is shift-then-mask for each
field; the mask matters for the top field too, because without
it any higher bits that later get packed above red would leak
into the extracted value. In `is_pow2`, the `n > 0` guard is
load-bearing: `0 & -1` is 0, so without it zero would claim to
be a power of two, and negative values have many bits set in two's
complement and would fail the second test anyway — but the guard
states the domain honestly.

### Unit 2.4 — Comparisons and boolean logic

The `bool` type has exactly two values, `true` and `false`, and
`print` writes them as those words. Comparisons produce `bool`s:
`==`, `!=`, `<`, `<=`, `>`, `>=` on numbers, and `==` / `!=` on
`bool`s and on slices (two slices are equal when their lengths
match and every pair of elements matches, so strings compare
directly with `==`). There is no truthiness: an `if` condition
must be a `bool`, and `if 1` is a compile error. That one rule
removes a whole family of C bugs where an assignment or a stray
integer silently becomes a condition.

Boolean operators are `&&` (and), `||` (or), and unary `!`
(not), in that precedence order below comparisons: `a < b &&
c < d` needs no parentheses. Both `&&` and `||` short-circuit:
the right operand is evaluated only when the left one has not
already decided the result. Short-circuiting is not just an
optimisation — it is the standard guard idiom. `b != 0 && a / b
> 2` never divides by zero, and `i < len(xs) && xs[i] == target`
never indexes out of bounds, because when the guard is false the
dangerous half is never evaluated. Order your conditions so the
cheap, protective test comes first.

Comparisons do not chain. `1 < x < 10` would compare a `bool`
with 10 and does not compile; write `1 < x && x < 10`. Likewise
`a == b == c` is not "all equal" — write `a == b && b == c`.
The program below exercises comparisons, guards, De Morgan's law
(`!(a && b)` equals `!a || !b`), and the precedence of bitwise
over comparison from the previous unit, all as printed `bool`s so
you can check each claim.

```tok
fn in_range(x:i64, lo:i64, hi:i64) -> bool {
  ret lo <= x && x < hi
}
fn main() !io {
  x := 7
  print(x > 0 && x < 10)
  print("\n")
  print(in_range(x, 0, 10))
  print("\n")
  print(in_range(10, 0, 10))
  print("\n")
  print(x == 7 || x == 8)
  print("\n")
  print(!(x == 7))
  print("\n")
  a := true
  b := false
  print(!(a && b) == (!a || !b))
  print("\n")
  print(!(a || b) == (!a && !b))
  print("\n")
  denom := 0
  print(denom != 0 && 100 / denom > 2)
  print("\n")
  print(denom == 0 || 100 / denom > 2)
  print("\n")
  print(6 & 3 == 2)
  print("\n")
  print(1 + 2 < 4)
  print("\n")
  print("tok" == "tok")
  print("\n")
  print("tok" == "rok")
  print("\n")
  print(3 <= 3 && 3 >= 3 && 3 != 4)
  print("\n")
}
```

```text
true
true
false
true
false
true
true
false
true
true
true
true
false
true
```

**Reading it line by line.**

- `in_range` uses the half-open convention `lo <= x && x < hi`:
  the low end is included, the high end is not. Half-open ranges
  are Tok's house style — `for i in 0..n` and `sub(xs, lo, hi)`
  both work this way — because adjacent ranges then tile without
  overlap or gaps, and the count of values is `hi - lo`.
- `in_range(10, 0, 10)` is `false`, the boundary case that
  half-open ranges make easy to reason about: 10 is the start of
  the *next* range, not the end of this one.
- `!(x == 7)` is `false`. The parentheses are required in spirit:
  `!` binds tighter than `==`, so `!x == 7` would try to negate
  the integer `x` and fail to compile. Negating a comparison is
  usually clearer rewritten — `x != 7` — but the parenthesised
  form is there when the condition is compound.
- The two De Morgan lines print `true` because the identities
  hold for all inputs, not just `a = true, b = false`. They are
  the tool for pushing a `!` inward when a negated compound
  condition is hard to read: `!(done || failed)` becomes
  `!done && !failed`, which often matches how you would say it.
- `denom != 0 && 100 / denom > 2` prints `false` and, crucially,
  does not trap: the left side is false, so the division is
  never evaluated. Swap the operands and the same expression
  traps. Guard order is semantics, not style.
- `denom == 0 || 100 / denom > 2` prints `true` by the dual
  rule: a true left side decides `||` immediately.
- `6 & 3 == 2` is `true` because `&` binds tighter than `==`:
  `(6 & 3) == 2`. In C this expression means `6 & (3 == 2)` and
  is a classic bug; Tok chose the Rust-like precedence so the
  natural reading is the correct one.
- `"tok" == "tok"` compares slice contents, length first, then
  byte by byte. It is a loop under the hood and costs like one —
  comparing long strings in a hot path is real work, a point
  Unit 2.16 returns to.

**Invariant to remember.** A condition is a `bool`, produced by a
comparison or combined from `bool`s with `&&`, `||`, `!`.
Evaluation of `&&` and `||` is left to right and stops as soon
as the answer is known. Every guard idiom in this book —
bounds checks, zero checks, empty checks — is that sentence
applied.

**Pitfalls.**

- Chaining comparisons: `0 <= x < 10` does not compile. Write
  both halves joined by `&&`.
- Using `=` where `==` belongs. Assignment is a statement, not an
  expression, so `if x = 7` is a compile error rather than a
  silent assignment — one more C bug designed out.
- Putting the dangerous test first in a guard. `xs[i] == t &&
  i < len(xs)` traps when `i` is out of range; the bounds check
  must come first.
- Negating without parentheses: `!a == b` negates `a`, not the
  comparison.
- Comparing slices with `<`. Ordering on slices is a compile
  error; only `==` and `!=` exist. Lexicographic order, if you
  need it, is a loop you write (Unit 2.16 has the pieces).

**Exercise.** Write `is_leap(year)` returning a `bool` — a year
is a leap year when it is divisible by 4, except century years,
which must be divisible by 400 — and `valid_triangle(a, b, c)`,
true when each side is positive and shorter than the sum of the
other two. Print `is_leap` for 2024, 1900, 2000, 2023 and
`valid_triangle` for (3, 4, 5) and (1, 2, 10).

**Solution.**

```tok
fn is_leap(year:i64) -> bool {
  ret year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
}
fn valid_triangle(a:i64, b:i64, c:i64) -> bool {
  ret a > 0 && b > 0 && c > 0 &&
      a < b + c && b < a + c && c < a + b
}
fn main() !io {
  print(is_leap(2024))
  print("\n")
  print(is_leap(1900))
  print("\n")
  print(is_leap(2000))
  print("\n")
  print(is_leap(2023))
  print("\n")
  print(valid_triangle(3, 4, 5))
  print("\n")
  print(valid_triangle(1, 2, 10))
  print("\n")
}
```

```text
true
false
true
false
true
false
```

In `is_leap`, the parentheses around the `||` are doing real work:
`&&` binds tighter than `||`, so without them the expression
would group as `(year % 4 == 0 && year % 100 != 0) ||
year % 400 == 0` — which happens to give the same answers for
these inputs but for the wrong reason, and would call a year
divisible by 400 but not by 4 a leap year if such a year existed.
(The arithmetic saves you here; do not rely on arithmetic saving
you.) `valid_triangle` shows a long `&&` chain split across
lines: statements need no terminator in Tok, so a line break
inside an expression is just whitespace, and aligning the
continuation under the first condition keeps the six checks
scannable. Short-circuiting means a nonpositive side rejects the
triangle before any sums are computed.

### Unit 2.5 — Variables, assignment, and shadowing

A variable is declared with `:=`, assigned with `=`, and updated
in place with the compound forms `+=`, `-=`, `*=`, `/=`, `%=`
(and the bitwise compounds from Unit 2.3). The distinction
between `:=` and `=` is the whole declaration discipline:
`:=` introduces a new name in the current block, `=` writes to a
name that must already exist, and assigning to an undeclared name
is a compile error. Types are inferred at declaration and fixed
thereafter — a variable declared from an `i64` literal holds
`i64` forever, and assigning a `bool` or a slice to it does not
compile. There is no `let`, no `mut`, no `var`: one declaration
form, always mutable, type from the initialiser.

Blocks introduce scopes. A `{ ... }` block may redeclare a name
that exists outside it; the inner declaration *shadows* the outer
one until the block ends, and assignments to the inner name do
not touch the outer variable. The same scope may not declare a
name twice — that is a compile error, which catches the common
accident of redeclaring when you meant to assign. Shadowing is
most useful for narrowing: compute a raw value, then shadow it
with a cleaned-up version of the same name in an inner block, so
later code cannot accidentally use the raw one. It is also the
mechanism by which a local variable or parameter hides a global
of the same name (Unit 2.19).

The program below separates the three things that look alike:
declaring, assigning, and shadowing. Watch the value of `x`
inside and outside the block, the way `y` (declared outside,
assigned inside) keeps its new value, and the swap idiom with an
explicit temporary — Tok has no tuple swap, because it has no
tuples in the subset, and the three-line version says exactly
what moves where.

```tok
fn main() !io {
  x := 5
  y := 1
  print(x)
  print("\n")
  if true {
    x := 9
    y = 2
    print(x)
    print("\n")
    print(y)
    print("\n")
  }
  print(x)
  print("\n")
  print(y)
  print("\n")
  a := 10
  b := 20
  tmp := a
  a = b
  b = tmp
  print(a)
  print(" ")
  print(b)
  print("\n")
  total := 100
  total += 23
  total -= 3
  total *= 2
  total /= 8
  total %= 7
  print(total)
  print("\n")
  name := "tok"
  name = "tok!"
  print(name)
  print("\n")
}
```

```text
5
9
2
5
2
20 10
2
tok!
```

**Reading it line by line.**

- Inside the `if true` block, `x := 9` declares a *new* `x` that
  shadows the outer one. The print inside shows 9; the print
  after the block shows 5 again. The outer `x` was never
  written — it was merely hidden for the block's duration.
- `y = 2` inside the same block is assignment, not declaration,
  so it writes the one and only `y`, and the value 2 survives
  the block. The difference between `:=` and `=` is exactly the
  difference between "new variable that happens to share a name"
  and "the same variable".
- The swap `tmp := a; a = b; b = tmp` prints `20 10`. Without
  the temporary, `a = b` destroys the old `a` before `b` can
  receive it. (The arithmetic swap `a += b; b = a - b; a -= b`
  works in wrapping arithmetic but is a party trick; the
  temporary is clearer and the compiler keeps it in a register.)
- The compound chain walks `total` through five updates:
  100 + 23 = 123, - 3 = 120, * 2 = 240, / 8 = 30, and finally
  30 % 7 = 2, which is what prints. Each compound assignment is
  exactly `total = total <op> rhs` with `total` evaluated once —
  the same meaning with less repetition and no chance to typo
  the variable name on one side. Trace chains like this by hand
  once, in order, writing each intermediate value; compound
  assignments are where "I know what this holds" goes to die
  when the chain gets long, which is an argument for keeping
  chains short and printing intermediates while debugging.
- `name := "tok"` declares a `[]u8` variable; `name = "tok!"`
  reassigns it to a different slice. The variable holds a
  (pointer, length) pair, and assignment replaces both halves.
  The old bytes are not modified — string literals live in
  read-only data — the name simply points elsewhere now.

**Invariant to remember.** A name refers to the innermost
declaration visible at that point in the source. `:=` creates a
declaration in the current block; `=` writes through to the
visible declaration; leaving a block destroys its declarations
and un-hides whatever they shadowed. If you can point at the
declaration a use refers to, you understand the program's
variable structure.

**Pitfalls.**

- Writing `x := 9` when you meant `x = 9` inside a block. The
  outer variable keeps its old value and the update evaporates
  at the closing brace. This is the single most common shadowing
  bug; when an update "doesn't stick", look for a stray colon.
- Declaring the same name twice in one scope. It is a compile
  error; if you wanted a fresh variable, the old one must be in
  an outer block, or pick a new name.
- Assigning a value of a different type. The type was fixed at
  declaration; convert explicitly or declare a new variable
  (shadowing in an inner block is the tidy way).
- Using a variable before its declaration in the same block.
  Declarations take effect in source order; there is no hoisting
  for locals. (Functions and globals are visible throughout the
  file — Units 2.11 and 2.19.)
- Shadowing so aggressively that readers lose track. Shadowing a
  loop variable or a parameter with an unrelated meaning is
  legal and unkind. Shadow to narrow or clean a value, not to
  recycle a name.

**Exercise.** Rotate three values: start with `a = 1`, `b = 2`,
`c = 3`, and end with `a = 2`, `b = 3`, `c = 1`, printing all
three. Then, in an inner block, shadow `a` with `a := a * 100`,
print it inside the block, and print `a` again after the block
to show the outer value survived.

**Solution.**

```tok
fn main() !io {
  a := 1
  b := 2
  c := 3
  tmp := a
  a = b
  b = c
  c = tmp
  print(a)
  print(" ")
  print(b)
  print(" ")
  print(c)
  print("\n")
  if true {
    a := a * 100
    print(a)
    print("\n")
  }
  print(a)
  print("\n")
}
```

```text
2 3 1
200
2
```

The rotation needs only one temporary because each assignment
frees the next slot: save `a`, overwrite `a` from `b`, overwrite
`b` from `c`, then put the saved value in `c`. The shadowing line
`a := a * 100` reads the *outer* `a` on the right-hand side — the
new declaration takes effect after its initialiser is evaluated —
and declares an inner `a` worth 200. After the block, the outer
`a` is still 2. That right-hand-side rule is what makes the
"clean up a value under the same name" idiom work:
`x := clamp(x)` in an inner block means the clamped value from
then on, with the raw value unreachable.

### Unit 2.6 — Conditionals with `if`

Tok has one conditional statement: `if cond { ... }`, with
optional `else if cond { ... }` links and a final optional
`else { ... }`. There is no ternary operator; when you need a
value chosen by a condition, you declare the variable, assign in
each branch, or — better — put the choice in a small function
that returns early from each branch. The condition must be a
`bool`. Braces are always required, even for a one-statement
branch, which removes the dangling-else ambiguity by
construction: an `else` belongs to the `if` whose block just
closed, and the layout you see is the structure you get.

Chains of `else if` are evaluated top to bottom and the first
true condition wins; later conditions are not evaluated at all.
That makes order part of the meaning. A grade chain that tests
`score >= 90` before `score >= 80` works; reversed, every A
becomes a B because 95 satisfies `>= 80` first. When you write a
chain, ask of each link: "what do I know is false by the time we
get here?" In a well-ordered chain the answer accumulates —
reaching the third link of the grade chain means the score is
below 90 and below 80, so the link only needs to test its own
threshold.

Nested `if`s answer a different shape of question: not "which of
these bands?" but "given this, then what about that?" The program
below does both — a grade chain, then a discount decision nested
inside a membership test — and finishes with the
declare-then-assign pattern for choosing a value, including the
default-first variant that avoids an `else` entirely.

```tok
fn grade(score:i64) -> []u8 {
  if score >= 90 { ret "A" }
  if score >= 80 { ret "B" }
  if score >= 70 { ret "C" }
  if score >= 60 { ret "D" }
  ret "F"
}
fn main() !io {
  print(grade(95))
  print("\n")
  print(grade(83))
  print("\n")
  print(grade(71))
  print("\n")
  print(grade(60))
  print("\n")
  print(grade(12))
  print("\n")
  member := true
  basket := 7500
  discount := 0
  if member {
    if basket >= 5000 {
      discount = 10
    } else {
      discount = 5
    }
  } else {
    if basket >= 10000 {
      discount = 5
    }
  }
  print(discount)
  print("\n")
  temp := 31
  label := "mild"
  if temp >= 30 {
    label = "hot"
  } else if temp < 10 {
    label = "cold"
  }
  print(label)
  print("\n")
}
```

```text
A
B
C
D
F
10
hot
```

**Reading it line by line.**

- `grade` uses early returns instead of an `else if` chain. The
  two forms are equivalent here, and the early-return form has a
  readability edge: each line is a complete rule, and reaching a
  line proves every rule above it failed. The final `ret "F"` is
  the fall-through — no condition needed, because everything
  else has been excluded. A non-void function that can reach its
  end without returning is a compile error, so that last `ret`
  is also what makes the function well-formed.
- The boundary scores are the interesting tests: 60 is a D (the
  test is `>=`), and 12 falls through to F. When you test a
  chain, test the boundaries, not the middles — middles almost
  never break.
- The discount logic nests: membership first, basket size
  second. A member with a 7500-cent basket gets 10. Note the
  asymmetry the nesting expresses: non-members get nothing below
  10000, and that branch needs no `else` because `discount`
  started at 0. Default-first plus conditional overwrite is
  often cleaner than assigning in every branch.
- `label` shows the same pattern for a chosen value: start with
  `"mild"`, overwrite when a condition holds. The `else if`
  matters: a temperature cannot be both hot and cold, and the
  chain says so structurally. Two separate `if`s would also work
  here but would claim the cases are independent when they are
  not.

**Invariant to remember.** In an `if` / `else if` / `else`
chain, exactly one branch runs (or zero, if there is no `else`
and every condition is false), conditions are tested in order,
and reaching a link means every earlier condition was false.
That accumulated knowledge is free information — use it to keep
each condition minimal.

**Pitfalls.**

- Ordering a threshold chain from smallest to largest, so a
  broad early condition swallows the specific later ones.
- Writing `if x == 1 || 2` hoping for "x is 1 or 2". The right
  side of `||` must be a `bool`; write `x == 1 || x == 2`.
- Forgetting braces on a branch and expecting the next statement
  to be included. Braces are mandatory, so this is a compile
  error, not a silent bug — the good kind of failure.
- Assigning in branches but forgetting one path, leaving a stale
  default. Sometimes that is the intent (discount above);
  sometimes it is the bug. The default-first pattern makes the
  choice visible at the declaration.
- Deep nesting where a chain or early returns would flatten it.
  If you are four `if`s deep, look for a guard clause: handle
  the exceptional case and `ret` or `continue` (Unit 2.10), then
  write the main path unindented.

**Exercise.** Ticket pricing: children under 12 pay 500, seniors
65 and over pay 700, everyone else pays 1000; on a weekend, add
200 to any ticket. Write a `ticket(age, weekend)` function
returning the price and print it for (8, false), (30, true),
(70, false), and (70, true).

**Solution.**

```tok
fn ticket(age:i64, weekend:bool) -> i64 {
  price := 1000
  if age < 12 {
    price = 500
  } else if age >= 65 {
    price = 700
  }
  if weekend {
    price += 200
  }
  ret price
}
fn main() !io {
  print(ticket(8, false))
  print("\n")
  print(ticket(30, true))
  print("\n")
  print(ticket(70, false))
  print("\n")
  print(ticket(70, true))
  print("\n")
}
```

```text
500
1200
700
900
```

The structure mirrors the rules: one chain picks the base price
from mutually exclusive age bands, then an independent `if` adds
the weekend surcharge, because the surcharge combines with every
band. Separating "which band" from "what adjustments" keeps each
decision in one place; nesting the weekend test inside every age
branch would triple the places a price change has to be made.
Note the parameter type `weekend:bool` — passing `1` or `0` at a
call site would not compile, because there are no implicit
conversions and an integer is not a `bool`.

### Unit 2.7 — Range loops

Tok has one loop keyword, `for`, and the header says which kind
of loop it is. The first kind is the range loop:
`for i in lo..hi { ... }` runs the body with `i` taking the
values `lo`, `lo + 1`, ..., `hi - 1`. The upper bound is
exclusive — half-open again, like `in_range` in Unit 2.4 — so
`for i in 0..n` runs exactly `n` times with `i` from 0 to
`n - 1`, which is precisely the set of valid indices into a
slice of length `n`. If `lo >= hi` the body runs zero times;
there is no error and no wraparound, which makes empty ranges
safe to produce from data. The loop variable is an `i64`
declared by the loop, scoped to the body, and fresh in the sense
that matters: it shadows any outer variable of the same name.

Two evaluation rules pin down the semantics. The bounds are
evaluated once, before the first iteration: changing a variable
that appeared in the bound expression inside the body does not
change how many iterations run. And the loop variable is a real
variable — assigning to it inside the body affects the
iteration, because the loop's next step adds 1 to whatever value
it currently holds. That second rule is occasionally handy and
usually a bug; the program below demonstrates it once so you
recognise it, and the pitfalls advise against relying on it.

There is no step syntax. To count by threes, loop over a plain
range and multiply: `for k in 0..10 { i := k * 3 ... }`. To count
down, loop up and subtract: `for k in 0..10 { i := 9 - k ... }`.
To visit indices of a slice, `for i in 0..len(xs)`. These three
idioms cover what other languages spell with step clauses and
reversed ranges, and each makes the actual sequence of values
visible in the body where it is used.

```tok
fn main() !io {
  sum := 0
  for i in 1..101 {
    sum += i
  }
  print(sum)
  print("\n")
  for i in 0..6 {
    print(i)
    print(" squared is ")
    print(i * i)
    print("\n")
  }
  for k in 0..5 {
    print(4 - k)
    print(" ")
  }
  print("\n")
  for k in 0..4 {
    print(k * 3)
    print(" ")
  }
  print("\n")
  n := 3
  for i in 0..n {
    n = 100
    print(i)
    print(" ")
  }
  print("\n")
  for i in 5..5 {
    print(i)
  }
  print("empty range ran zero times\n")
  for i in 5..2 {
    print(i)
  }
  print("backwards range ran zero times\n")
  total := 0
  for i in 0..10 {
    for j in 0..10 {
      total += 1
    }
  }
  print(total)
  print("\n")
}
```

```text
5050
0 squared is 0
1 squared is 1
2 squared is 4
3 squared is 9
4 squared is 16
5 squared is 25
4 3 2 1 0 
0 3 6 9 
0 1 2 
empty range ran zero times
backwards range ran zero times
100
```

**Reading it line by line.**

- `for i in 1..101` sums 1 through 100: the exclusive bound is
  why the literal is 101, not 100. The answer 5050 is Gauss's
  schoolroom result, 100 * 101 / 2. Off-by-one errors live
  exactly here, at the bound; say "1 up to but not including
  101" out loud when you write a range.
- The squares loop prints a small table. Note the trailing space
  in `" squared is "` and the absence of a space before the
  newline: with hand-built printing, spacing is entirely your
  responsibility, character by character.
- Countdown and step-by-three are the subtract and multiply
  idioms. Both loop over a plain `0..k` range, so the iteration
  count is obvious, and the derived value gets computed where it
  is printed. In real code, bind it to a name —
  `i := 4 - k` — so the body reads in terms of `i`.
- The `n` loop prints `0 1 2` even though the body sets
  `n = 100` on the first iteration: the bound was evaluated once
  at loop entry. This is a guarantee you can lean on when the
  bound is a function call or a length that the body mutates.
- Both degenerate ranges run zero times and fall through to the
  message after them. No trap, no infinite loop.
- The nested loops count 10 * 10 = 100 iterations. The inner
  loop runs to completion for each outer iteration; `j` is
  redeclared fresh each time the inner loop starts.

**Invariant to remember.** At the top of iteration `k` of
`for i in lo..hi` (counting from 0), `i == lo + k`, provided the
body does not assign to `i`. The body runs `max(0, hi - lo)`
times. Most loop proofs and most loop bugs are statements about
that invariant: what is true of the accumulator after `k`
iterations, and does the bound make the final iteration land
where you think?

**Pitfalls.**

- Writing `0..n - 1` when you mean all `n` indices. The bound is
  already exclusive; `0..n` is the full range. The `- 1` version
  silently drops the last element.
- Assigning to the loop variable. It works — the loop adds 1 to
  the new value and compares against the bound — but readers
  (and future you) will assume the plain sequence. Use a
  separate variable, or a condition loop (Unit 2.9) when the
  step is irregular.
- Expecting the bound to be re-evaluated. It is not; if the
  iteration count must react to changes, that is a condition
  loop's job.
- Shadowing confusion: an outer `i` is hidden inside the loop
  and unchanged after it. If you need the final value outside,
  copy it to an outer variable inside the body.
- Huge ranges with wrapping bounds: `for i in 0..big` where
  `big` is near the `i64` maximum will run essentially forever,
  and `i` wrapping is not a rescue. Bounds from data deserve a
  sanity check.

**Exercise.** Sum the integers below 50 that are divisible by 3
or by 5 (counting multiples of 15 once), and also count how many
there are. Print the sum and the count on separate lines.

**Solution.**

```tok
fn main() !io {
  sum := 0
  count := 0
  for i in 1..50 {
    if i % 3 == 0 || i % 5 == 0 {
      sum += i
      count += 1
    }
  }
  print(sum)
  print("\n")
  print(count)
  print("\n")
}
```

```text
543
22
```

The range `1..50` is "below 50" spelled the half-open way. The
`||` condition counts multiples of 15 once automatically,
because the body runs once per `i` no matter how many halves of
the condition are true — inclusion-exclusion is handled by the
structure, not by arithmetic. Checking by hand: multiples of 3
below 50 sum to 408, multiples of 5 to 225, multiples of 15 to
90, and 408 + 225 - 90 = 543. When a loop's answer can be
cross-checked by a closed form, do it once; agreement between
two unlike methods is strong evidence both are right.

### Unit 2.8 — Slice loops

A slice is a pointer and a length travelling together: `[]i64`
is a slice of `i64`, `[]u8` is a slice of bytes (and therefore
Tok's string type), and a literal like `[10, 20, 12]` allocates
the elements in the arena and hands you the slice. `len(xs)`
returns the length as an `i64`, and `xs[i]` indexes with a
bounds check — an out-of-range index, including a negative one,
traps with `trap: index out of bounds` instead of reading
whatever memory happens to be there. The second loop form,
`for x in xs { ... }`, walks the elements directly: `x` is a
*copy* of each element in turn, so the body can read it freely
and assigning to `x` does not write back into the slice.

Choose between the two loop forms by what the body needs. If it
needs only the values — sum, maximum, count, search — `for x in
xs` is shorter and cannot index out of bounds. If it needs the
position — printing indices, comparing neighbours, writing
elements — use `for i in 0..len(xs)` and index explicitly. The
optimiser recognises the index form and removes the bounds
checks it can prove unnecessary, so the choice is about clarity,
not speed. Slices get two full units of their own later (2.14
mutation, 2.15 views); this unit is about reading them well.

The program below computes a sum, a maximum, and a count of even
elements with value loops, prints positions with an index loop,
and demonstrates the copy semantics: doubling `x` inside a value
loop leaves the slice untouched, which the final print proves.
It also shows the empty slice: `alloc(i64, 0)` has length 0, its
loop runs zero times, and asking for its maximum would be a
question with no answer — the guard pattern for that is in the
pitfalls.

```tok
fn main() !io {
  xs := [10, 20, 12, 7, 30]
  print(len(xs))
  print("\n")
  sum := 0
  for x in xs {
    sum += x
  }
  print(sum)
  print("\n")
  best := xs[0]
  for x in xs {
    if x > best {
      best = x
    }
  }
  print(best)
  print("\n")
  evens := 0
  for x in xs {
    if x % 2 == 0 {
      evens += 1
    }
  }
  print(evens)
  print("\n")
  for i in 0..len(xs) {
    print(i)
    print(":")
    print(xs[i])
    print(" ")
  }
  print("\n")
  for x in xs {
    x = x * 2
  }
  print(xs[0])
  print("\n")
  empty := alloc(i64, 0)
  print(len(empty))
  print("\n")
  n := 0
  for x in empty {
    n += 1
  }
  print(n)
  print("\n")
}
```

```text
5
79
30
4
0:10 1:20 2:12 3:7 4:30 
10
0
0
```

**Reading it line by line.**

- `xs := [10, 20, 12, 7, 30]` infers `[]i64` from the elements.
  The literal allocates in the arena (Unit 2.17), so the slice
  is mutable storage, unlike a string literal's read-only bytes.
- The sum loop is the canonical accumulator pattern: initialise
  before the loop, update per element, use after. The invariant
  is "after `k` iterations, `sum` is the total of the first `k`
  elements" — true at `k = 0` because the empty sum is 0, kept
  true by `sum += x`, and at the end it says `sum` is the total
  of all elements.
- The maximum loop seeds `best` with `xs[0]`, not with 0. Seeding
  with 0 fails when every element is negative; seeding with the
  first element is always a real candidate. The cost is assuming
  the slice is nonempty — see the pitfalls for the guard.
  Starting the loop from the first element again is harmless:
  `xs[0] > best` is false when they are equal.
- The even count uses `x % 2 == 0`. For negative elements this
  still works: `-4 % 2` is 0 and `-3 % 2` is -1, so the test
  separates even from odd correctly despite the sign rule from
  Unit 2.2.
- The index loop prints `0:10 1:20 ...` with a trailing space.
  Inside it, `xs[i]` is provably in bounds because `i` ranges
  over `0..len(xs)`; the optimiser removes those checks.
- `x = x * 2` inside a value loop modifies only the copy. The
  slice still starts with 10. To double the elements in place
  you need the index form and `xs[i] = xs[i] * 2` — Unit 2.14.
- The empty slice loop runs zero times and `n` stays 0. Loops
  over possibly-empty slices are safe by construction; it is
  indexing `xs[0]` that needs the length check.

**Invariant to remember.** For an accumulator loop over a slice,
state what the accumulator means for the prefix processed so
far. Sum: total of the prefix. Maximum: largest of the prefix
(once the prefix is nonempty). Count: how many of the prefix
satisfied the test. If the invariant is true before the loop
and each iteration preserves it, it is true after the loop for
the whole slice — that is the entire proof technique for this
unit, and it scales to most loops in this book.

**Pitfalls.**

- Seeding a maximum with 0 or a minimum with a huge constant
  instead of the first element, then failing on all-negative or
  all-large data.
- Indexing `xs[0]` without knowing the slice is nonempty. Guard:
  `if len(xs) > 0 { ... }`, or design the function to take the
  empty case seriously and return a documented default.
- Expecting `for x in xs` to write back. It copies. Mutations
  need indices (Unit 2.14).
- Using an index loop when a value loop says it better, then
  fumbling the bound. If the index itself is never used, that is
  the signal to switch forms.
- Forgetting that slice equality is elementwise and costs a
  loop. `xs == ys` in a hot path over long slices is real work,
  not a pointer comparison.

**Exercise.** Given `[4, 8, 15, 16, 23, 42]`, print the minimum,
the integer average (sum divided by length), and how many
elements are strictly above the average. You will need two
passes: one to compute the average, one to count against it.

**Solution.**

```tok
fn main() !io {
  xs := [4, 8, 15, 16, 23, 42]
  smallest := xs[0]
  sum := 0
  for x in xs {
    if x < smallest {
      smallest = x
    }
    sum += x
  }
  avg := sum / len(xs)
  above := 0
  for x in xs {
    if x > avg {
      above += 1
    }
  }
  print(smallest)
  print("\n")
  print(avg)
  print("\n")
  print(above)
  print("\n")
}
```

```text
4
18
2
```

The sum is 108 and 108 / 6 = 18 exactly, so truncation does not
bite here; with a sum of 107 the average would print 17 and the
count would be computed against 17, which is a defensible
definition as long as it is the documented one. Combining the
minimum and sum into one pass is safe because the two
accumulators are independent — neither reads the other. The
second pass cannot be merged into the first, because "above
average" is meaningless until the average exists. Recognising
which passes can fuse and which cannot is most of loop design.

### Unit 2.9 — Condition loops

The third loop form is `for cond { ... }`: test the condition,
run the body if it is true, repeat. This is what other languages
call `while`, and Tok spells it with the same `for` keyword
because the header already tells you which kind of loop it is —
a range, a slice, or a condition. Reach for a condition loop
when the number of iterations is not known in advance: reading
until a sentinel, halving until small enough, Euclid's algorithm
until the remainder is zero, the Collatz sequence until it
reaches 1. If you *can* state the iteration count as a range,
prefer the range loop; its termination is visible in the header.

Termination is now your responsibility. A range loop ends
because the counter marches to the bound; a condition loop ends
only if the body makes progress toward falsifying the condition.
The discipline is to name a *variant*: a quantity that strictly
decreases (or increases toward a bound) every iteration and
cannot decrease forever. In Euclid's algorithm the variant is
`b`, the smaller number, replaced each step by a remainder
smaller than itself. In a digit-stripping loop it is the number
itself, divided by 10 each time. If you cannot name the variant,
you do not yet know the loop terminates — and neither does
anyone reading it.

The condition is tested before the first iteration, so a
condition loop may run zero times, exactly like the other forms.
There is no do-while; when the body must run at least once, the
idiom is `for true { ... if done { break } }` with the exit test
inside (Unit 2.10), or restructuring so the first step happens
before the loop. The program below runs Euclid's algorithm and
the Collatz sequence for 27 — famous for taking 111 steps and
peaking at 9232 before settling to 1 — and a halving loop that
counts how many times a value can be halved before dropping
below 1.

```tok
fn gcd(a:i64, b:i64) -> i64 {
  x := a
  y := b
  for y != 0 {
    r := x % y
    x = y
    y = r
  }
  ret x
}
fn main() !io {
  print(gcd(1071, 462))
  print("\n")
  print(gcd(48, 36))
  print("\n")
  n := 27
  steps := 0
  peak := n
  for n != 1 {
    if n % 2 == 0 {
      n /= 2
    } else {
      n = 3 * n + 1
    }
    steps += 1
    if n > peak {
      peak = n
    }
  }
  print(steps)
  print("\n")
  print(peak)
  print("\n")
  v := 1000
  halvings := 0
  for v >= 1 {
    v /= 2
    halvings += 1
  }
  print(halvings)
  print("\n")
  m := 0
  for m > 0 {
    m -= 1
  }
  print(m)
  print("\n")
}
```

```text
21
12
111
9232
10
0
```

**Reading it line by line.**

- In `gcd`, the parameters are copied into `x` and `y` because
  parameters, like locals, can be assigned — actually Tok lets
  you assign to parameters directly, so the copies are for
  readability: `a` and `b` keep meaning "the original inputs"
  while `x` and `y` churn. The loop invariant is
  `gcd(x, y) == gcd(a, b)`: replacing `(x, y)` with
  `(y, x % y)` preserves the greatest common divisor, a fact
  known since Euclid. When `y` reaches 0, `gcd(x, 0)` is `x`.
- The variant is `y`: the new `y` is `x % y`, whose magnitude is
  below the old `y` (Unit 2.2), so `y` strictly decreases while
  staying nonnegative and must reach 0. Invariant plus variant
  is a complete correctness argument for the loop — what it
  preserves, and why it ends.
- The Collatz loop has no known variant in general — whether
  every starting value reaches 1 is an open problem — but for
  the specific start 27 it terminates in 111 steps, and the
  program prints the count and the peak as evidence. This is the
  honest shape of condition-loop reasoning: sometimes you prove
  termination, sometimes you bound the iterations defensively
  (a step cap that breaks out), and sometimes, as here, the
  input is fixed and the run itself is the proof.
- `steps` and `peak` are updated after `n` changes, so they
  describe the sequence including the final 1. Moving the peak
  test before the update would miss the last value; order inside
  the body is part of the invariant.
- The halving loop runs 10 times: 1000, 500, 250, 125, 62, 31,
  15, 7, 3, 1, 0 — the body executes for each value down to 1,
  and the iteration that produces 0 is counted before the
  condition fails. Count the values in the trace against the
  printed 10 to convince yourself; boundary traces like this are
  where off-by-one errors confess.
- The final loop never runs: `m` starts at 0, `m > 0` is false
  immediately, and `m` prints as 0. Zero iterations is a normal
  outcome, not an error.

**Invariant to remember.** Every condition loop deserves two
sentences: the invariant (what stays true across iterations, so
the result is right when the condition fails) and the variant
(what strictly progresses, so the condition eventually fails).
Range and slice loops give you both for free; condition loops
make you earn them. Writing those two sentences as a comment
above a nontrivial condition loop is the cheapest correctness
tool in this book.

**Pitfalls.**

- Forgetting to update the condition's variables, producing an
  infinite loop. If the body never writes anything the condition
  reads, it cannot terminate (unless it breaks or returns).
- Updating in the wrong order, so the variant does not actually
  progress: `x = y; y = x % y` in Euclid's algorithm computes
  `y % y` = 0 and ends with the wrong answer. The temporary `r`
  exists precisely to read both old values before writing either.
- Testing with `!=` when the value can step over the target:
  `for n != 1` with a body that subtracts 2 from an even `n`
  never lands on 1. Prefer an inequality (`n > 1`) when
  overshoot is possible.
- Assuming the body runs at least once. It may run zero times;
  variables the body was supposed to initialise must have sane
  values before the loop.
- Negative inputs to Euclid-style loops: `%` takes the
  dividend's sign, so `y` can go negative and the variant
  argument needs magnitudes. Take absolute values first if
  inputs can be negative.

**Exercise.** Reverse the decimal digits of 12345 (giving 54321)
and print the result; also print the sum of its digits. Use a
condition loop that strips one digit per iteration with `% 10`
and `/ 10`.

**Solution.**

```tok
fn main() !io {
  n := 12345
  reversed := 0
  digit_sum := 0
  for n > 0 {
    d := n % 10
    digit_sum += d
    reversed = reversed * 10 + d
    n /= 10
  }
  print(reversed)
  print("\n")
  print(digit_sum)
  print("\n")
}
```

```text
54321
15
```

The invariant: after `k` iterations, `reversed` holds the last
`k` digits of the original number in reverse order, and `n`
holds what remains. The variant is `n`, divided by 10 each
iteration, strictly decreasing while positive. Note the edge
case the loop does not handle: if the input were 0, the body
would run zero times and the reversal would print 0, which is
arguably correct, while a digit *count* built the same way would
print 0 for a one-digit number — the classic reason digit loops
get a special case or a do-while shape. Trailing zeros in the
input become leading zeros in the reversal and vanish
numerically: reversing 1200 gives 21. That is inherent to
representing the reversal as a number; preserving the zeros
requires building a string, which is Unit 2.17's territory.

### Unit 2.10 — `break` and `continue`

Two statements adjust a loop from inside. `break` leaves the
innermost enclosing loop immediately. `continue` abandons the
rest of the current iteration and moves to the next one — in a
range loop the counter still advances, in a slice loop the next
element is fetched, in a condition loop the condition is
retested. Both apply to the innermost loop only; Tok has no
labelled break, so leaving nested loops at once is done with a
flag variable, an early `ret` from the enclosing function, or
restructuring the search into its own function that returns the
moment it finds what it wants. That last option is usually the
cleanest, and the exercise uses it.

`break` is what makes search loops honest: scan until found,
stop the moment you find it, and let a variable record whether
the search succeeded. `continue` is the guard-clause tool inside
loops: skip the elements that do not interest you at the top,
then write the real work unindented below. Both are preferable
to contorting the loop condition with extra flags, because the
exit or skip sits next to the test that causes it, where a
reader looks for it.

The program below sums numbers while skipping multiples of 3
with `continue`, searches for the first square exceeding 500
with `break`, and shows that `break` in a nested loop leaves
only the inner loop — the pair counter keeps counting outer
iterations, and the printed total is the evidence. It finishes
with the `for true` idiom: an unbounded loop whose only exit is
a `break`, the shape you use when the exit test belongs in the
middle of the body.

```tok
fn main() !io {
  sum := 0
  for i in 1..21 {
    if i % 3 == 0 {
      continue
    }
    sum += i
  }
  print(sum)
  print("\n")
  found := 0
  for n in 1..100 {
    if n * n > 500 {
      found = n
      break
    }
  }
  print(found)
  print(" squared is ")
  print(found * found)
  print("\n")
  pairs := 0
  for i in 0..5 {
    for j in 0..5 {
      if j > i {
        break
      }
      pairs += 1
    }
  }
  print(pairs)
  print("\n")
  n := 1
  for true {
    n *= 2
    if n > 1000 {
      break
    }
  }
  print(n)
  print("\n")
  target := 30
  hit := false
  for x in [10, 20, 30, 40] {
    if x == target {
      hit = true
      break
    }
  }
  print(hit)
  print("\n")
}
```

```text
147
23 squared is 529
15
1024
true
```

**Reading it line by line.**

- The skip-sum adds 1..20 except 3, 6, 9, 12, 15, 18. The total
  1..20 is 210; the skipped multiples sum to 63; 210 - 63 = 147.
  The `continue` guard sits at the top so the accumulation below
  it is the unindented main path. The alternative —
  `if i % 3 != 0 { sum += i }` — is equivalent here; `continue`
  earns its keep when the body below is long or there are
  several guards.
- The search breaks at `n = 23`, the first value whose square
  (529) exceeds 500; 22 squared is 484. Without the `break`, the
  loop would keep overwriting `found` and end with 99. The
  initial `found := 0` doubles as a "not found" sentinel, safe
  here because the search starts at 1 — choose sentinels outside
  the possible answer set, or carry a separate `bool` as the
  last example does.
- The nested loop counts pairs `(i, j)` with `j <= i` for
  `i, j` in 0..5: row lengths 1, 2, 3, 4, 5, total 15. The
  `break` exits the inner loop when `j` passes `i`; the outer
  loop continues with the next `i`. If `break` left both loops,
  the total would be 1. Fifteen is the proof it does not.
- `for true` with a mid-body `break` doubles `n` until it first
  exceeds 1000: 1024. The body always runs at least once, which
  is exactly the do-while shape, spelled with the tools Tok
  gives you. The variant argument still applies: `n` doubles
  toward the exit test, so the loop ends.
- The slice search sets `hit` and breaks on finding 30; the
  element 40 is never examined. Early exit is both a clarity and
  a performance property: a search that keeps scanning after
  success is doing work nobody asked for.

**Invariant to remember.** `break` and `continue` transfer
control to exactly one place — just after the innermost loop, or
to its next iteration — and any invariant you stated for the
loop must still make sense at those transfer points. For a
search loop, the useful invariant is "the target is not among
the elements examined so far", which is what licenses concluding
"not found" when the loop finishes without breaking.

**Pitfalls.**

- Expecting `break` to leave nested loops. It leaves one. Use a
  flag, or extract the search into a function and `ret`.
- Using `continue` in a condition loop where the skipped code
  contained the update that makes progress: the condition is
  retested with unchanged variables and the loop spins forever.
  In condition loops, update before any `continue`, or structure
  the guard as an `if` around the work instead.
- Forgetting the not-found case: after a search loop, `found`
  may still hold its sentinel. Check it before using it as an
  index or a divisor.
- `break` inside an `if` inside a loop breaks the loop, not the
  `if` — there is no break for `if`, and none is needed.
- Replacing every loop condition with `for true` plus breaks.
  When the exit test is naturally at the top, a condition loop
  states it in the header where readers look first.

**Exercise.** Print every prime between 90 and 110 inclusive,
each on its own line. Write an `is_prime(n)` helper that trial-
divides and returns `false` at the first divisor found, then
loop over the range and print the values that pass.

**Solution.**

```tok
fn is_prime(n:i64) -> bool {
  if n < 2 {
    ret false
  }
  d := 2
  for d * d <= n {
    if n % d == 0 {
      ret false
    }
    d += 1
  }
  ret true
}
fn main() !io {
  for n in 90..111 {
    if is_prime(n) {
      print(n)
      print("\n")
    }
  }
}
```

```text
97
101
103
107
109
```

The early `ret false` inside `is_prime` is the nested-exit
problem solved by extraction: the helper returns the moment a
divisor appears, with no flag and no labelled break. The loop
condition `d * d <= n` stops trial division at the square root,
because a factor larger than the square root would pair with
one smaller that was already tested — the invariant is "no
divisor of `n` exists in 2..d", and when `d * d > n` that
invariant covers every possible factor. The range `90..111`
spells "90 to 110 inclusive" in half-open form. The variant is
`d` increasing toward the bound; the condition loop is the right
form because the bound involves `d` itself.

### Unit 2.11 — Functions

A function declaration is `fn name(params) -> type { body }`,
with the return type omitted for a function that returns nothing
and `!io` added when the function does input or output. Parameters
are `name:type` pairs; arguments are passed by value, meaning the
callee gets its own copy of each `i64` or `bool`, and its own
copy of a slice's (pointer, length) pair — the elements behind
the pointer are shared, which Unit 2.14 exploits. `ret expr`
returns a value and leaves the function immediately; a bare
`ret` leaves a void function early. A non-void function that can
reach its closing brace without returning is a compile error, so
the compiler checks that every path produces a value.

The `!io` effect is the signature feature to internalise. A
function that prints, touches files, reads arguments, or calls a
function that does any of those must declare `!io`, and the
requirement propagates visibly up the call chain to `main`. The
payoff is that a signature is a contract: `fn clamp(...) -> i64`
with no `!io` is pure computation — it may allocate from the
arena, but it cannot print, cannot read a file, and cannot
surprise you — while `fn greet(...) !io` announces that it meets
the outside world. When reading unfamiliar code, scan the
signatures first; the `!io` markers map exactly where effects
live.

Functions may be called before they are defined in the file, and
may call themselves (Unit 2.12) and each other (Unit 2.13);
declaration order is for the reader, not the compiler. One
honest limit: arguments travel in registers — six on x86-64, a
slice taking two — and a function needing more is rejected at
compile time rather than spilling silently. In practice that
means at most six `i64` parameters, or three slices; beyond
that, group related values into a struct (a later part) or
rethink the decomposition. A function wanting nine parameters
usually wants to be two functions.

```tok
fn abs(n:i64) -> i64 {
  if n < 0 {
    ret -n
  }
  ret n
}
fn clamp(x:i64, lo:i64, hi:i64) -> i64 {
  if x < lo {
    ret lo
  }
  if x > hi {
    ret hi
  }
  ret x
}
fn max2(a:i64, b:i64) -> i64 {
  if a > b {
    ret a
  }
  ret b
}
fn sum(xs:[]i64) -> i64 {
  s := 0
  for x in xs {
    s += x
  }
  ret s
}
fn greet(name:[]u8, times:i64) !io {
  for i in 0..times {
    print("hello, ")
    print(name)
    print("\n")
  }
}
fn main() !io {
  print(abs(-7))
  print("\n")
  print(abs(7))
  print("\n")
  print(clamp(150, 0, 100))
  print("\n")
  print(clamp(-5, 0, 100))
  print("\n")
  print(clamp(42, 0, 100))
  print("\n")
  print(max2(abs(-3), clamp(10, 0, 4)))
  print("\n")
  print(sum([10, 20, 12]))
  print("\n")
  print(sum(alloc(i64, 0)))
  print("\n")
  greet("tok", 2)
}
```

```text
7
7
100
0
42
4
42
0
hello, tok
hello, tok
```

**Reading it line by line.**

- `abs` shows the guard-clause shape: handle the special case
  with an early `ret`, then the main path unindented. Note the
  edge it does not handle: `abs` of the smallest `i64` wraps
  back to itself, because negating it overflows (Unit 2.1).
  Every `abs` in two's complement has this wart; a serious
  version documents it or checks for it.
- `clamp` assumes `lo <= hi`. If a caller passes `lo > hi`, the
  first guard wins and the result is `lo` for small `x` — defined
  behaviour, but probably not what the caller meant. Preconditions
  like this belong in a comment on the function; later parts of
  this book cover stating them as machine-checked promises.
- `max2(abs(-3), clamp(10, 0, 4))` composes calls: arguments are
  evaluated, then the outer call runs. `abs(-3)` is 3,
  `clamp(10, 0, 4)` is 4, and the maximum is 4. Nested calls read
  inside-out; when nesting gets deep, bind intermediates to
  names so each step can be printed while debugging.
- `sum` takes a slice parameter. The caller passes a literal
  `[10, 20, 12]` directly — the literal allocates in the arena
  and the slice travels into the call. `sum(alloc(i64, 0))`
  passes an empty slice and returns 0, the accumulator's initial
  value: the empty case needs no special handling because the
  loop invariant covers it.
- `greet` is void and `!io`. It returns by falling off the end,
  which is allowed for void functions. `main` calls it, so
  `main` needs `!io` — it already has it for its own printing,
  but the rule would force it regardless.
- No function here is defined before use in any meaningful
  sense: `main` is last by convention, and the helpers could be
  in any order. Put `main` where readers expect it — many Tok
  programs put it last, as a summary of the helpers above it.

**Invariant to remember.** A function signature tells you the
whole contract the compiler enforces: argument types, return
type, and whether effects happen. Everything else — preconditions
like `lo <= hi`, the `abs` edge case, whether a slice argument
gets mutated — is documentation you owe the reader. Write the
comment when the contract has fine print.

**Pitfalls.**

- Forgetting `!io` on a printing function, or on its callers.
  The compile error names the fix; add `!io` up the chain.
- Expecting argument mutation to propagate: assigning to a
  parameter changes the callee's copy only. Mutating a slice's
  *elements* does propagate, because the storage is shared
  (Unit 2.14) — know which of the two you are doing.
- Returning a value from some paths and falling off the end on
  others. The compiler rejects it; add the missing `ret`,
  usually the fall-through default.
- Too many parameters. Six register slots on x86-64, slices
  counting double. The error is honest and immediate; group or
  split.
- Naming a function the same as a builtin you still need.
  Builtins like `len` can be shadowed by a user function, after
  which the builtin is unreachable in that file. Occasionally
  useful, usually an accident.

**Exercise.** Write `is_multiple(a, b)` returning whether `a` is
a multiple of `b` (assume `b` is nonzero), `min3(a, b, c)`
returning the smallest of three values using a `min2` helper,
and print `is_multiple(84, 7)`, `is_multiple(84, 5)`, and
`min3(9, 3, 7)`.

**Solution.**

```tok
fn is_multiple(a:i64, b:i64) -> bool {
  ret a % b == 0
}
fn min2(a:i64, b:i64) -> i64 {
  if a < b {
    ret a
  }
  ret b
}
fn min3(a:i64, b:i64, c:i64) -> i64 {
  ret min2(min2(a, b), c)
}
fn main() !io {
  print(is_multiple(84, 7))
  print("\n")
  print(is_multiple(84, 5))
  print("\n")
  print(min3(9, 3, 7))
  print("\n")
}
```

```text
true
false
3
```

`min3` is one line because `min2` does the work and composition
does the rest: the smaller of `a` and `b`, then the smaller of
that and `c`. This is the standard way to grow a function family
— one binary operation, folded. The same shape gives `max3`,
`clamp` variants, and, with a loop, the minimum of a whole slice.
Note that `is_multiple` with a negative `b` still works, because
`a % b == 0` only asks whether the remainder is zero, and zero
has no sign. The precondition worth documenting is `b != 0`,
since `a % 0` traps.

### Unit 2.12 — Recursion

A function may call itself. Recursion is the right tool when a
problem contains a smaller copy of itself: the factorial of `n`
is `n` times the factorial of `n - 1`; the sum 1..n is `n` plus
the sum 1..n-1; a power is a base times a smaller power. Every
recursive function needs the same two ingredients as a condition
loop, wearing different clothes: a base case that answers
directly without recursing, and a recursive case that moves
toward the base case — the variant argument again, with the
argument shrinking each call. Miss the base case, or shrink
toward the wrong target, and the calls nest until the stack
(16 MiB in Tok) runs out and the program traps.

Each call gets its own copy of the parameters and locals, stacked
in frames: `fact(4)` waits while `fact(3)` runs, which waits for
`fact(2)`, and the multiplications happen on the way back up.
That waiting is the cost model to keep in mind. Naive Fibonacci
is the cautionary tale: `fib(n)` calls `fib(n - 1)` and
`fib(n - 2)`, each of which calls two more, and the call count
grows exponentially — `fib(30)` makes over two million calls to
compute a number a ten-line loop finds instantly. Recursion
shines when the problem branches into genuinely separate
subproblems or mirrors a recursive data shape; for a single
chain of shrinking inputs, a loop or a tail-recursive
accumulator (Unit 2.13) is usually better.

The program below computes a factorial, a triangular sum, a
power, and the first eleven Fibonacci numbers — small enough
that the exponential cost is invisible, large enough to see the
sequence. It also prints `fact(20)`, near the edge of what fits:
21! overflows `i64` and would wrap to a negative number, a
reminder that recursion does not suspend the arithmetic rules.

```tok
fn fact(n:i64) -> i64 {
  if n <= 1 {
    ret 1
  }
  ret n * fact(n - 1)
}
fn sum_to(n:i64) -> i64 {
  if n <= 0 {
    ret 0
  }
  ret n + sum_to(n - 1)
}
fn power(base:i64, exp:i64) -> i64 {
  if exp == 0 {
    ret 1
  }
  ret base * power(base, exp - 1)
}
fn fib(n:i64) -> i64 {
  if n < 2 {
    ret n
  }
  ret fib(n - 1) + fib(n - 2)
}
fn main() !io {
  print(fact(5))
  print("\n")
  print(fact(0))
  print("\n")
  print(fact(20))
  print("\n")
  print(sum_to(100))
  print("\n")
  print(power(2, 10))
  print("\n")
  print(power(3, 0))
  print("\n")
  for i in 0..11 {
    print(fib(i))
    print(" ")
  }
  print("\n")
}
```

```text
120
1
2432902008176640000
5050
1024
1
0 1 1 2 3 5 8 13 21 34 55 
```

**Reading it line by line.**

- `fact` bases at `n <= 1`, covering both `fact(1)` and the
  conventional `fact(0) = 1` in one test. Using `<=` rather than
  `==` also makes negative inputs return 1 instead of recursing
  away from the base case forever — defensive, and worth
  deciding consciously rather than by accident.
- `sum_to(100)` is 5050, the same answer the range loop gave in
  Unit 2.7. Two methods, one answer: cross-checks like this are
  how you convince yourself both are right.
- `power(3, 0)` is 1 by the base case, matching the mathematical
  convention that anything to the zeroth power is 1 — including,
  by this definition, `power(0, 0)`. Conventions at edges are
  choices; the base case is where the choice lives.
- `power` recurses `exp` times, so `power(2, 1000000)` would
  overflow the value long before the stack, wrapping silently.
  The repeated-squaring version needs only log2(exp) calls and
  is a good exercise after this unit; the linear version here is
  the clear one, and clarity wins until profiling says otherwise.
- The Fibonacci loop prints a trailing space after 55. With
  hand-built printing that is normal; Unit 2.20 shows the
  separator-before-except-first pattern that avoids it.
- Call tree for `fib(5)`: it calls `fib(4)` and `fib(3)`;
  `fib(4)` calls `fib(3)` and `fib(2)` — note `fib(3)` computed
  twice already. The redundancy is the exponential blowup in
  miniature, visible at n = 5 if you draw the tree.

**Invariant to remember.** A recursive function is correct when
the base case is right and the recursive case, *assuming* the
smaller calls are right, combines them correctly — induction,
applied to code. Termination needs the argument to move toward
the base case every call. State both, even if only in your head:
"assuming `fact(n - 1)` is (n-1)!, then `n * fact(n - 1)` is
n!, and `n` decreases to the base."

**Pitfalls.**

- No base case, or a base case the recursion steps over:
  `fact` testing `n == 1` and called with 0 recurses through
  negative numbers forever. Test with an inequality that catches
  overshoot.
- Recursing on the same argument, or a larger one. The variant
  must shrink; `f(n)` calling `f(n)` is an infinite loop with
  stack growth.
- Exponential blowup from overlapping subproblems, as in naive
  `fib`. If the same smaller call appears twice in the tree,
  memoise it, loop instead, or restructure.
- Deep recursion on a long chain: `sum_to(1000000)` nests a
  million frames and overflows the stack. The accumulator form
  in the next unit turns the chain into a tail call with
  constant stack.
- Forgetting that locals are per-call. A variable set before the
  recursive call still holds its value after the call returns —
  that is the mechanism, and also a source of confusion when you
  expected shared state. Shared state is what globals are for
  (Unit 2.19), used sparingly.

**Exercise.** Write recursive `gcd(a, b)` using the rule
`gcd(a, 0) = a` and `gcd(a, b) = gcd(b, a % b)`, and recursive
`count_digits(n)` returning how many decimal digits a
nonnegative `n` has, with `count_digits(0)` equal to 1. Print
`gcd(1071, 462)`, `count_digits(987654)`, and `count_digits(0)`.

**Solution.**

```tok
fn gcd(a:i64, b:i64) -> i64 {
  if b == 0 {
    ret a
  }
  ret gcd(b, a % b)
}
fn count_digits(n:i64) -> i64 {
  if n < 10 {
    ret 1
  }
  ret 1 + count_digits(n / 10)
}
fn main() !io {
  print(gcd(1071, 462))
  print("\n")
  print(count_digits(987654))
  print("\n")
  print(count_digits(0))
  print("\n")
}
```

```text
21
6
1
```

The recursive `gcd` is Euclid's algorithm with the loop's
invariant turned into the call structure: each call's arguments
are the next iteration's `x` and `y`, and the base case is the
loop's exit condition. It agrees with the loop version's 21, as
it must. `count_digits` bases at `n < 10`, which handles 0 and
all single digits uniformly — the special case that the digit
loop in Unit 2.9 had to think about is absorbed into the base
case here. Note `ret gcd(b, a % b)` is a call in return position,
a tail call; `count_digits` adds 1 after its call, so it is not.
That distinction is the whole subject of the next unit.

### Unit 2.13 — Mutual recursion and tail calls

Two functions can call each other: `is_even` asks `is_odd` about
`n - 1`, and `is_odd` asks `is_even`. This is mutual recursion,
and it models state machines naturally — each function is a
state, each call a transition. A parser alternating between
"expecting an operand" and "expecting an operator", a game
alternating turns, a protocol alternating send and receive: all
have this shape. The correctness argument is the same induction
as before, now over the pair: assume both functions are right
for smaller inputs, check each one's step, and confirm the
argument shrinks toward a base case that one of them owns.

A call in return position — `ret f(...)`, where the call's
result is returned directly with no further work — is a *tail
call*. In optimised builds Tok reuses the current stack frame
for a tail call instead of pushing a new one, so tail recursion
runs in constant stack however deep it goes. The trick to make a
recursion tail-shaped is an accumulator parameter that carries
the partial answer down, so nothing remains to do on the way
back up. `sum_to` from Unit 2.12 waited to add after each call;
the accumulator version adds before the call and returns the
accumulator at the base case. With `--no-opt` the same program
uses a frame per call — the result is identical, only the stack
usage differs, which is the optimiser's standing promise.

The program below runs mutual `is_even`/`is_odd` at a depth of
100000 — every call in tail position, so constant stack — then
an accumulator sum to 100000, a tail factorial, and a
three-state mutual cycle that classifies numbers modulo 3 by
passing the state between three functions. A hundred thousand
nested ordinary calls would need a hundred thousand frames; the
tail versions need one.

```tok
fn is_even(n:i64) -> bool {
  if n == 0 {
    ret true
  }
  ret is_odd(n - 1)
}
fn is_odd(n:i64) -> bool {
  if n == 0 {
    ret false
  }
  ret is_even(n - 1)
}
fn sum_acc(n:i64, acc:i64) -> i64 {
  if n == 0 {
    ret acc
  }
  ret sum_acc(n - 1, acc + n)
}
fn fact_acc(n:i64, acc:i64) -> i64 {
  if n <= 1 {
    ret acc
  }
  ret fact_acc(n - 1, acc * n)
}
fn mod3_0(n:i64) -> i64 {
  if n == 0 {
    ret 0
  }
  ret mod3_1(n - 1)
}
fn mod3_1(n:i64) -> i64 {
  if n == 0 {
    ret 1
  }
  ret mod3_2(n - 1)
}
fn mod3_2(n:i64) -> i64 {
  if n == 0 {
    ret 2
  }
  ret mod3_0(n - 1)
}
fn main() !io {
  print(is_even(100000))
  print("\n")
  print(is_odd(99999))
  print("\n")
  print(sum_acc(100000, 0))
  print("\n")
  print(fact_acc(10, 1))
  print("\n")
  print(mod3_0(100))
  print("\n")
  print(mod3_0(101))
  print("\n")
}
```

```text
true
true
5000050000
3628800
1
2
```

**Reading it line by line.**

- `is_even` and `is_odd` each own the base case `n == 0` from
  their own state's point of view: zero is even, zero is not
  odd. Every other input delegates to the partner with `n - 1`.
  The variant is `n`, decreasing by 1 per call whichever function
  is running, so the pair terminates.
- Both calls are in tail position, so the 100000-deep mutual
  recursion reuses one frame. Try the same depth with a
  non-tail formulation — say, negating the result on the way
  back — and you are spending real stack per call.
- `sum_acc(100000, 0)` is 5000050000, the triangular number
  100000 * 100001 / 2. The accumulator starts at the identity
  for addition, 0, just as `fact_acc` starts at the identity
  for multiplication, 1. Choosing the identity as the seed is
  what makes the base case return the accumulator unchanged.
- The invariant for `sum_acc` is "acc plus the sum 1..n equals
  the final answer": initially `0 + sum(1..100000)`, preserved
  when `n` moves into `acc`, and at `n == 0` it reads
  "acc equals the answer". Accumulator invariants always have
  this shape — the accumulator plus the remaining work is
  constant.
- The `mod3` trio is a state machine with three states named by
  the remainder accumulated so far: `mod3_1(n)` means "the count
  so far is 1 mod 3 and `n` steps remain". Each step consumes one
  unit and hands over to the next state — 0 to 1, 1 to 2, 2 back
  to 0 — and when no steps remain, the state name is the answer.
  Starting in state 0 with 100 steps ends in state 1, and 101
  steps ends in state 2, matching 100 mod 3 and 101 mod 3.
  Nobody would compute a remainder this way — `%` exists — but
  the shape is exactly how mutually recursive parsers and
  protocol handlers are built, with the state in the function
  name instead of a variable.

**Invariant to remember.** Tail position is a syntactic property:
the call is the whole returned expression, nothing wraps it.
`ret f(x) + 1`, `ret -f(x)`, and binding the result to a variable
first are all non-tail. When depth matters, audit the recursive
calls for tail position the way you audit loops for variants.

**Pitfalls.**

- Assuming any recursion is constant-stack. Only tail calls in
  optimised builds are. Deep non-tail recursion overflows the
  16 MiB stack and traps.
- Accumulator seed mistakes: seeding a product with 0, or a sum
  with 1, gives a confidently wrong answer at every input. Seed
  with the operation's identity.
- Mutual recursion where neither function shrinks the argument
  on some path — two functions bouncing the same `n` between
  them forever. The variant must decrease across the pair, not
  just within each function.
- Negative inputs to `is_even`: `n` decreases away from 0 and
  never reaches the base case. Guard with an absolute value or
  a `n <= 0` base if negatives are possible.
- Hiding state in mutual recursion when a variable would be
  clearer. The state-machine shape earns its keep when states
  have genuinely different logic, not for a counter in a trench
  coat.

**Exercise.** Write a tail-recursive `power_acc(base, exp, acc)`
and print 2 to the 20th power via `power_acc(2, 20, 1)`. Then
write mutually recursive `ping(n)` and `pong(n)` that count down
to 0 — `ping` returns 1 at 0, `pong` returns 2 at 0, each
delegates to the other with `n - 1` — and print `ping(100000)`
and `ping(99999)`.

**Solution.**

```tok
fn power_acc(base:i64, exp:i64, acc:i64) -> i64 {
  if exp == 0 {
    ret acc
  }
  ret power_acc(base, exp - 1, acc * base)
}
fn ping(n:i64) -> i64 {
  if n == 0 {
    ret 1
  }
  ret pong(n - 1)
}
fn pong(n:i64) -> i64 {
  if n == 0 {
    ret 2
  }
  ret ping(n - 1)
}
fn main() !io {
  print(power_acc(2, 20, 1))
  print("\n")
  print(ping(100000))
  print("\n")
  print(ping(99999))
  print("\n")
}
```

```text
1048576
1
2
```

`ping(100000)` lands back on `ping` after an even number of
handoffs and returns 1; one fewer step lands on `pong` and
returns 2. The parity of the depth decides which base case
fires — the essence of mutual recursion in one example. The
accumulator power multiplies before recursing, so at `exp == 0`
the accumulator already holds the full product. Compare with
Unit 2.12's `power`, which multiplies on the way back up: same
answers, different stack behaviour, and the accumulator version
is the one that survives a huge exponent (though the value
wraps long before the stack matters).

### Unit 2.14 — Mutating slices

A slice value is a (pointer, length) pair. Assigning a slice
copies the pair, not the elements, so two variables can name the
same storage: `ys := xs` makes `ys` an alias, and writing
`ys[0] = 99` changes what `xs[0]` reads. Passing a slice to a
function copies the pair into the parameter, with the same
consequence: a function that writes `xs[i]` mutates the caller's
elements, while a function that reassigns its parameter
(`xs = alloc(...)`) changes only its own copy of the pair. This
is the whole sharing model — no references, no borrow checker,
just pairs copied by value and storage shared behind the
pointer. It is simple, and it demands that you know, for each
slice you hold, who else might be looking at the same elements.

Fresh storage comes from `alloc(T, n)`, which carves `n`
zero-filled elements out of the arena and returns the slice.
Array literals allocate in the arena too, so a literal slice is
mutable: `xs := [1, 2, 3]` followed by `xs[0] = 99` is fine. The
one read-only case is string literals, whose bytes live in the
program's read-only data; writing through a string literal is a
bug the language does not check for and the hardware punishes —
Unit 2.16 shows the copy-to-arena idiom instead. Indexing is
bounds-checked on writes exactly as on reads: an out-of-range
store traps rather than corrupting adjacent arena objects.

The program below fills an allocated slice with squares, shows
aliasing, mutates through a function call, and doubles a literal
slice in place with an index loop. A small `print_xs` helper
appears here and recurs for the rest of the part: printing a
slice by hand, elements separated by spaces, is the kind of
helper every Tok program grows.

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn fill_zero(xs:[]i64) {
  for i in 0..len(xs) {
    xs[i] = 0
  }
}
fn scale(xs:[]i64, factor:i64) {
  for i in 0..len(xs) {
    xs[i] *= factor
  }
}
fn main() !io {
  xs := alloc(i64, 5)
  for i in 0..len(xs) {
    xs[i] = i * i
  }
  print_xs(xs)
  ys := xs
  ys[0] = 99
  print_xs(xs)
  print_xs(ys)
  scale(xs, 2)
  print_xs(xs)
  fill_zero(ys)
  print_xs(xs)
  zs := [1, 2, 3]
  zs[1] = 20
  print_xs(zs)
  ws := alloc(i64, 3)
  print_xs(ws)
}
```

```text
0 1 4 9 16
99 1 4 9 16
99 1 4 9 16
198 2 8 18 32
0 0 0 0 0
1 20 3
0 0 0
```

**Reading it line by line.**

- `alloc(i64, 5)` returns five zero-filled elements; the loop
  overwrites each with its square. Zero-filling is guaranteed
  for fresh arena space, so `ws` at the end prints `0 0 0`
  without being touched. (Space recycled by an arena reset is
  not re-zeroed — Unit 2.17.)
- `ys := xs` copies the pair. `ys[0] = 99` writes through the
  shared pointer, and both `print_xs(xs)` and `print_xs(ys)`
  show the 99. There is one array and two names for it.
- `scale(xs, 2)` doubles every element in place, including the
  99, giving 198. The function received a copy of the pair and
  wrote through it; the caller's slice sees every write. This is
  how Tok functions return bulk results: the caller allocates,
  the callee fills.
- `fill_zero(ys)` zeroes the storage, and `xs` prints zeros —
  aliasing again, now through a function call. If that surprises
  you in real code, the alias was created somewhere upstream and
  forgotten; naming helps (`view`, `alias`, `shared` in the
  variable name is cheap insurance).
- `zs[1] = 20` mutates a literal slice legally, because the
  literal allocated arena storage. Contrast string literals,
  which do not.
- `print_xs` uses the separator-before-except-first pattern:
  print a space before every element except index 0. No trailing
  space, no leading space, and the empty slice prints just the
  newline. This pattern recurs in Unit 2.20's table formatting.

**Invariant to remember.** Copying a slice copies the pair;
writing an element writes shared storage; reassigning a slice
variable reseats only that variable. Every aliasing question in
Tok reduces to those three sentences. When a mutation appears
where you did not expect it, find the second name for the same
storage.

**Pitfalls.**

- Expecting `ys := xs` to copy the elements. It copies the pair.
  For an independent copy, allocate and loop (Unit 2.15's
  exercise does exactly this).
- Writing through a string literal. The bytes are read-only;
  copy into `alloc(u8, len(s))` first (Unit 2.16).
- A function reassigning its slice parameter and expecting the
  caller to see the new slice. The caller sees element writes,
  not reseating. Return the new slice instead.
- Indexing with a computed index that can leave the range. The
  trap is clean and immediate, but it still stops the program;
  guard indices derived from data.
- Holding a slice while the arena is reset beneath it (Unit
  2.17). The pair still points at the old address, whose contents
  are now somebody else's allocation.

**Exercise.** Write `reverse(xs)` that reverses a slice in place
by swapping symmetric elements, and `rotate_left(xs)` that moves
the first element to the end, shifting the rest down. Apply both
to `[1, 2, 3, 4, 5]` in sequence, printing after each. Handle the
empty slice without trapping.

**Solution.**

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn reverse(xs:[]i64) {
  n := len(xs)
  for i in 0..n / 2 {
    tmp := xs[i]
    xs[i] = xs[n - 1 - i]
    xs[n - 1 - i] = tmp
  }
}
fn rotate_left(xs:[]i64) {
  if len(xs) == 0 {
    ret
  }
  first := xs[0]
  for i in 0..len(xs) - 1 {
    xs[i] = xs[i + 1]
  }
  xs[len(xs) - 1] = first
}
fn main() !io {
  xs := [1, 2, 3, 4, 5]
  reverse(xs)
  print_xs(xs)
  rotate_left(xs)
  print_xs(xs)
  empty := alloc(i64, 0)
  reverse(empty)
  rotate_left(empty)
  print_xs(empty)
}
```

```text
5 4 3 2 1
4 3 2 1 5

```

The third line of output is empty — `print_xs` on an empty slice
prints just its newline — which is the correct, if quiet,
evidence that both functions handled the empty case.
`reverse` loops to `n / 2`, swapping each element with its
mirror; the middle element of an odd-length slice is its own
mirror and needs no swap. Looping to `n` instead would swap
everything twice and return the original order, a classic
in-place bug. `rotate_left` saves the first element before
shifting, because the first shift overwrites it; the guard
returns early on the empty slice, where `xs[0]` would trap. In
`reverse` the empty case needs no guard: `0 / 2` is 0 and the
range is empty.

### Unit 2.15 — Sub-slice views with `sub`

`sub(xs, lo, hi)` returns a view of `xs` covering indices `lo`
up to but not including `hi` — half-open, as always. The view is
a new (pointer, length) pair pointing into the same storage,
offset by `lo`, with length `hi - lo`. No elements are copied.
That makes `sub` the tool for windows, prefixes, suffixes, and
the divide step of divide-and-conquer algorithms: hand the left
half and the right half to recursive calls as views, and the
storage never moves. The bounds are checked: `lo` and `hi` must
satisfy `0 <= lo <= hi <= len(xs)`, and anything else traps
rather than manufacturing a view into neighbouring memory.

Because a view shares storage, writing through it writes the
original — the aliasing rule from Unit 2.14 with an offset.
`window := sub(xs, 2, 5)` followed by `window[0] = 99` sets
`xs[2]`. Sometimes that is exactly what you want (sort a region
in place, fill a window); sometimes it is a surprise. When you
need independence, copy the view into fresh arena storage with
an explicit loop. The choice between view and copy is a real
design decision in Tok, made visible at the call site: `sub` for
sharing, allocate-and-loop for owning.

Views compose: a sub of a sub is a view into the original with
accumulated offset, and `sub(xs, 0, len(xs))` is a view of the
whole slice, equal in content and sharing storage. Empty views
are legal — `sub(xs, 3, 3)` has length 0 — and are the natural
base case for recursive slicing algorithms. The program below
sums a window, writes through a view, computes sliding-window
sums of width 3, and slices a string, since strings are `[]u8`
and `sub` works on them unchanged.

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn sum(xs:[]i64) -> i64 {
  s := 0
  for x in xs {
    s += x
  }
  ret s
}
fn main() !io {
  xs := [4, 8, 15, 16, 23, 42]
  window := sub(xs, 1, 4)
  print_xs(window)
  print(sum(window))
  print("\n")
  window[0] = 99
  print_xs(xs)
  ys := [4, 8, 15, 16, 23, 42]
  for start in 0..len(ys) - 2 {
    print(sum(sub(ys, start, start + 3)))
    print(" ")
  }
  print("\n")
  word := "foundations"
  print(sub(word, 0, 5))
  print("\n")
  print(sub(word, 5, len(word)))
  print("\n")
  print(len(sub(word, 3, 3)))
  print("\n")
  whole := sub(xs, 0, len(xs))
  print(whole == xs)
  print("\n")
  nested := sub(sub(xs, 1, 5), 1, 3)
  print_xs(nested)
}
```

```text
8 15 16
39
4 99 15 16 23 42
27 39 54 81 
found
ations
0
true
15 16
```

**Reading it line by line.**

- `sub(xs, 1, 4)` is the three elements at indices 1, 2, 3:
  `8 15 16`, summing to 39. The length is `hi - lo` = 3; saying
  "1 up to but not including 4" prevents the perennial
  one-too-many.
- `window[0] = 99` writes `xs[1]`, and the next print of `xs`
  shows the 99 in place. The view and the original are the same
  storage seen from different offsets.
- The sliding window loop runs `start` over `0..len(ys) - 2`,
  which for length 6 is 0, 1, 2, 3 — the four legal starts of a
  width-3 window. Each `sub(ys, start, start + 3)` is summed by
  the ordinary `sum` function, which neither knows nor cares
  that it received a view. That indifference is the point of
  slices: a view is a slice, full stop, and every function
  written for slices works on views.
- The sums 27, 39, 54, 81 are 4+8+15, 8+15+16, 15+16+23,
  16+23+42. A production sliding window would update
  incrementally (subtract the leaving element, add the entering
  one) for O(n) instead of O(n * width); the view version is the
  clear specification against which to test the clever one.
- String slicing is the same operation: `sub(word, 0, 5)` is
  `"found"`, and the suffix view prints `"ations"`. No new
  string is allocated; the view points into the literal's
  read-only bytes, which is safe because printing only reads.
- `sub(word, 3, 3)` is empty and legal. `whole == xs` is true by
  elementwise equality — and would be true even for an
  independent copy with the same elements, because equality
  compares contents, not identity.
- The nested view `sub(sub(xs, 1, 5), 1, 3)`: the inner view is
  indices 1..5 of `xs` (99, 15, 16, 23 after the earlier write),
  and the outer view takes its elements 1..3, giving `15 16`.
  Offsets accumulate; storage is still the original literal's.

**Invariant to remember.** A view `sub(xs, lo, hi)` satisfies:
`len(view) == hi - lo` and `view[i] == xs[lo + i]` for every
valid `i`, including after writes through either name. If a
function receives a slice, it cannot tell whether it is a whole
allocation or a window into a bigger one, and must not care.

**Pitfalls.**

- Treating `hi` as inclusive. `sub(xs, 1, 4)` has three
  elements, not four. Half-open everywhere: ranges, `in_range`,
  `sub`.
- Writing through a view you meant to be a snapshot. If later
  mutation of the original must not affect your data, copy.
- Slicing a string in the middle of a multi-byte UTF-8 character
  (Unit 2.16). `sub` works on bytes and will happily split a
  character; the resulting bytes are not valid text.
- Holding a view while the underlying storage is recycled by an
  arena reset. The view dangles exactly as a whole slice would.
- Bounds from data without checks: `sub(xs, lo, hi)` traps if
  the window leaves the slice. Clamp first when `lo` and `hi`
  come from computation you do not fully control.

**Exercise.** Write a `copy_of(xs)` function that returns an
independent copy of a slice, allocated in the arena. Copy
`[1, 2, 3]`, set the copy's first element to 99, and print both
slices to prove the original is untouched. Then print the middle
element view: `sub` of the original covering just index 1,
summed with the copy's last element.

**Solution.**

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn copy_of(xs:[]i64) -> []i64 {
  out := alloc(i64, len(xs))
  for i in 0..len(xs) {
    out[i] = xs[i]
  }
  ret out
}
fn main() !io {
  xs := [1, 2, 3]
  ys := copy_of(xs)
  ys[0] = 99
  print_xs(xs)
  print_xs(ys)
  mid := sub(xs, 1, 2)
  print(mid[0] + ys[2])
  print("\n")
}
```

```text
1 2 3
99 2 3
5
```

`copy_of` is the allocate-and-loop idiom: fresh storage, element
by element. It costs time and arena space proportional to the
length, which is the honest price of independence — `sub` is
free because it shares. Returning a slice from a function is
ordinary: the pair travels back in two registers, and the
storage lives in the arena, not on the stack, so it outlives the
call. (Returning a view of a *local literal* would also work for
the same reason; the arena is the lifetime.) The final sum,
2 + 3 = 5, mixes a view element with a copy element to underline
that both are just slices once you hold them.

### Unit 2.16 — Strings are byte slices

A Tok string is a `[]u8`: a slice of bytes. A string literal
`"tok"` is a slice over read-only bytes, a character literal
`'a'` is a single `u8` (exactly one byte — a multi-byte character
in single quotes is a compile error), and `len(s)` counts bytes,
not characters. Text is UTF-8 by convention: the source file is
bytes, non-ASCII text in strings is UTF-8 bytes, and `len`
counts those bytes, so `"héllo"` has length 6 because `é` is two
bytes. Tok does not decode UTF-8 for you; if you need code
points, you decode them yourself from the bytes, which is honest
systems programming and, for ASCII-dominated formats like
protocols, logs, and source code, usually unnecessary.

Indexing a string gives a `u8`, and printing a `u8` prints its
number: `print("tok"[0])` prints 116, the byte value of `t`. To
print a single character, print a one-byte view,
`print(sub(s, i, i + 1))`, or build the byte into a buffer
(Unit 2.17). Comparisons between bytes and character literals
are direct — `c == 'a'` — because both are `u8`. Converting a
byte to `i64` for arithmetic is `i64(c)`; converting back is
`u8(n)`, which wraps modulo 256. Case conversion is arithmetic:
lowercase letters are `'a'` to `'z'`, uppercase is 32 less, and
the test `c >= 'a' && c <= 'z'` is a range check on bytes.

String literals must not be written through: their bytes are in
read-only data, and storing into them faults. The idiom for
transforming a string is to allocate a fresh buffer of the same
length and fill it byte by byte, as the uppercase conversion
below does. The original is untouched, the result is mutable
arena storage, and the cost is explicit. The program also counts
vowels, lists the bytes of a UTF-8 string, and compares strings
for equality — elementwise, length first, as Unit 2.4 promised.

```tok
fn count_vowels(s:[]u8) -> i64 {
  n := 0
  for c in s {
    if c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u' {
      n += 1
    }
  }
  ret n
}
fn upper(s:[]u8) -> []u8 {
  out := alloc(u8, len(s))
  for i in 0..len(s) {
    c := s[i]
    if c >= 'a' && c <= 'z' {
      c = u8(i64(c) - 32)
    }
    out[i] = c
  }
  ret out
}
fn comes_first(a:[]u8, b:[]u8) -> bool {
  n := len(a)
  if len(b) < n {
    n = len(b)
  }
  for i in 0..n {
    if a[i] != b[i] {
      ret a[i] < b[i]
    }
  }
  ret len(a) < len(b)
}
fn main() !io {
  word := "assembly"
  print(word)
  print(" len=")
  print(len(word))
  print(" vowels=")
  print(count_vowels(word))
  print("\n")
  print(upper(word))
  print("\n")
  print(word)
  print("\n")
  print(i64(word[0]))
  print("\n")
  print(sub(word, 0, 1))
  print("\n")
  accented := "héllo"
  print(len(accented))
  print("\n")
  for c in accented {
    print(i64(c))
    print(" ")
  }
  print("\n")
  print("tok" == "tok")
  print("\n")
  print(comes_first("rok", "tok"))
  print("\n")
  print(comes_first("tok", "tok"))
  print("\n")
}
```

```text
assembly len=8 vowels=2
ASSEMBLY
assembly
97
a
6
104 195 169 108 108 111 
true
true
false
```

**Reading it line by line.**

- `count_vowels` iterates bytes with `for c in s`; each `c` is a
  `u8` copy. The five-way `||` test is the straightforward
  spelling. (A table lookup — a 256-byte slice marking vowels —
  is the faster shape for hot paths, and a fine exercise.)
- `upper` allocates the output, then per byte: copy, maybe
  subtract 32, store. The conversion dance `u8(i64(c) - 32)` is
  required because arithmetic between a `u8` and an `i64` does
  not happen implicitly; widen, compute, narrow. The literal 32
  could adapt to `u8` in `c - 32` directly, but the explicit
  form shows the types and survives edits where 32 becomes a
  variable.
- Printing `word` after `upper(word)` shows `assembly`
  unchanged: the transformation built new storage rather than
  writing through the literal. That is not politeness, it is
  necessity — the literal's bytes are read-only.
- `i64(word[0])` prints 97, the byte value of `a`. Printing the
  byte itself would print the same number; `print` on a `u8` is
  numeric. `sub(word, 0, 1)` prints the character `a`, because a
  `[]u8` prints as text.
- `"héllo"` has length 6, and its bytes are 104, 195, 169, 108,
  108, 111: `h`, then the two UTF-8 bytes of `é` (195, 169),
  then `llo`. Any code that slices, reverses, or case-converts
  byte by byte must decide what multi-byte sequences mean for
  it. Reversing bytes would corrupt the `é`; the exercise in
  Unit 2.9 reversed digits, where bytes and characters coincide.
- `comes_first` is lexicographic order by hand: compare byte by
  byte over the common prefix, first difference decides; if one
  is a prefix of the other, the shorter comes first. `rok`
  before `tok` is true (`r` < `t`); equal strings are not
  before themselves.

**Invariant to remember.** A string is bytes with a length, and
every operation on it is a slice operation. `len` counts bytes,
indexing yields a byte, equality is bytewise, and text encoding
is a convention your code upholds. For ASCII data, bytes and
characters coincide and everything is simple; the moment
non-ASCII text appears, decide explicitly whether you are
processing bytes or decoding UTF-8.

**Pitfalls.**

- Writing into a string literal. Copy to arena storage first.
- Expecting `print(s[i])` to print a character. It prints the
  byte's number. Print a one-byte `sub` view for the character.
- Assuming `len` counts characters. It counts bytes; `"héllo"`
  is 6.
- Slicing or reversing through a multi-byte character and
  producing invalid UTF-8. Byte operations are byte operations.
- Comparing strings with `<`. Ordering is not defined on slices;
  write the loop, as `comes_first` does.
- Forgetting strings are not NUL-terminated. The length is in
  the slice; a zero byte inside a string is data, and `print`
  writes it like any other byte.

**Exercise.** Count the digits and the spaces in
`"a1 b22 c333"` and print both counts. Then write `lower(s)`
returning a lowercase copy, and print `lower("Tok Rules")`.

**Solution.**

```tok
fn lower(s:[]u8) -> []u8 {
  out := alloc(u8, len(s))
  for i in 0..len(s) {
    c := s[i]
    if c >= 'A' && c <= 'Z' {
      c = u8(i64(c) + 32)
    }
    out[i] = c
  }
  ret out
}
fn main() !io {
  s := "a1 b22 c333"
  digits := 0
  spaces := 0
  for c in s {
    if c >= '0' && c <= '9' {
      digits += 1
    }
    if c == ' ' {
      spaces += 1
    }
  }
  print(digits)
  print("\n")
  print(spaces)
  print("\n")
  print(lower("Tok Rules"))
  print("\n")
}
```

```text
6
2
tok rules
```

Digit testing is the range check `c >= '0' && c <= '9'`, the
same shape as the letter tests — character classes are intervals
in byte space, which is why ASCII was designed with digits and
letters in contiguous blocks. `lower` mirrors `upper` with the
sign flipped and the range moved; the two functions together are
the whole of ASCII case conversion. Note that both allocate a
fresh buffer even when nothing changes: simple, predictable, and
the arena makes it cheap. Optimising the no-change case to
return the input view is possible but then the result's
mutability depends on the input, which is a trap for callers.

### Unit 2.17 — Building strings in the arena

There is no string concatenation operator and no growable string
type in Tok. Building a string means allocating a buffer with
enough capacity, tracking how much of it is filled, appending
bytes and pieces, and finally taking a `sub` view of the filled
prefix as the result. The buffer and the cursor travel together:
`buf` is the capacity, `n` is the length so far, and the
invariant is that `sub(buf, 0, n)` is the string built to date
and `buf[n]` is where the next byte goes. Append functions take
the buffer and cursor and return the new cursor, because the
cursor is a plain `i64` passed by value — the caller must keep
the returned value, exactly as with an accumulator.

Allocation is from the arena: a bump allocator over a 64 MiB
region by default. `alloc` advances a pointer, zero-fills fresh
space, 16-byte aligns, and traps with `trap: arena exhausted`
if the region fills. There is no per-object free and no garbage
collector; the arena's lifetime is the memory's lifetime. For
long-running programs that allocate scratch in a loop,
`arena_mark()` returns the current usage as an `i64` and
`arena_reset(mark)` rewinds the bump pointer so the space is
reused — with the sharp edge that slices allocated after the
mark dangle after the reset, and reused space is not re-zeroed.
The pattern is mark, allocate freely, copy out what you keep,
reset. Allocating in a loop without reset leaks until
exhaustion; that is a real failure mode with a real history in
Tok programs, not a theoretical one.

Capacity is your decision and your responsibility. Size the
buffer for the worst case you can compute, or check before each
append and handle overflow deliberately. The program below
builds `"sum=42!"` from pieces including a number converted to
digits by hand — the seed of Unit 2.20's formatting — and then
demonstrates mark and reset: allocate scratch, observe the arena
grow, reset, observe it return. The growth figure is printed as
a difference so it does not depend on what ran before.

```tok
fn push_byte(buf:[]u8, n:i64, c:u8) -> i64 {
  buf[n] = c
  ret n + 1
}
fn push_str(buf:[]u8, n:i64, s:[]u8) -> i64 {
  for i in 0..len(s) {
    buf[n] = s[i]
    n += 1
  }
  ret n
}
fn push_int(buf:[]u8, n:i64, v:i64) -> i64 {
  if v < 0 {
    n = push_byte(buf, n, '-')
    v = -v
  }
  if v >= 10 {
    n = push_int(buf, n, v / 10)
  }
  ret push_byte(buf, n, u8(48 + v % 10))
}
fn main() !io {
  buf := alloc(u8, 64)
  n := 0
  n = push_str(buf, n, "sum=")
  n = push_int(buf, n, 42)
  n = push_byte(buf, n, '!')
  result := sub(buf, 0, n)
  print(result)
  print("\n")
  print(len(result))
  print("\n")
  print(len(buf))
  print("\n")
  buf2 := alloc(u8, 64)
  m := 0
  m = push_str(buf2, m, "temp=")
  m = push_int(buf2, m, -7)
  print(sub(buf2, 0, m))
  print("\n")
  mark := arena_mark()
  scratch := alloc(i64, 100)
  scratch[0] = 1234
  print(arena_mark() - mark)
  print("\n")
  arena_reset(mark)
  print(arena_mark() - mark)
  print("\n")
  print(result)
  print("\n")
}
```

```text
sum=42!
7
64
temp=-7
800
0
sum=42!
```

**Reading it line by line.**

- `push_byte` writes at the cursor and returns the advanced
  cursor. It does not check capacity: `buf[n]` is bounds-checked
  against the buffer's length, so an overrun traps cleanly
  rather than corrupting memory, but a trap is still a stopped
  program. Production builders check `n < len(buf)` and decide
  what overflow means — truncate, grow into a bigger buffer, or
  report an error.
- `push_str` copies byte by byte. The loop could be a block copy
  in a bigger language; here the explicit loop is the mechanism,
  and the optimiser recognises such copy loops. Note `n` is
  updated locally and returned; the caller's `n` changes only
  through the assignment `n = push_str(...)`. Forgetting that
  assignment is the builder equivalent of the shadowing bug:
  bytes get written and then overwritten by the next append.
- `push_int` is recursive: for `v >= 10` it first appends the
  digits of `v / 10`, then its own last digit `48 + v % 10`,
  where 48 is the byte value of `'0'`. Digits therefore land in
  reading order without a reversal buffer. The sign is handled
  first, by negating — with the usual edge that negating the
  smallest `i64` wraps, so `push_int` of that one value is
  wrong; Unit 2.20 returns to this.
- `result := sub(buf, 0, n)` is the built string: length 7,
  while the buffer's capacity is 64. The view shares the
  buffer's storage, so further appends through `buf` at
  positions below `n` would change `result`'s bytes. If the
  result must be frozen while building continues, copy it
  (Unit 2.15's `copy_of` shape, for bytes).
- The arena demonstration allocates 100 `i64`s after the mark:
  800 bytes of growth, exactly 100 * 8, with no header overhead
  visible. After `arena_reset(mark)` the growth is 0 and the
  space is reusable. `result`, allocated before the mark, is
  unaffected and still prints — marks protect everything older
  than themselves, which is the whole discipline: reset only to
  a mark taken before scratch you no longer need.

**Invariant to remember.** Builder invariant: `0 <= n <=
len(buf)` and `sub(buf, 0, n)` is the string so far. Arena
invariant: everything allocated before a mark survives a reset
to that mark; nothing allocated after it may be used after the
reset. Both invariants are yours to maintain — the language
checks bounds and marks, but it cannot know which slices you
still need.

**Pitfalls.**

- Dropping the returned cursor: `push_str(buf, n, "x")` without
  `n =` writes bytes the next append overwrites.
- Undersizing the buffer. The bounds check turns overflow into
  a trap, not corruption, but the program still stops. Compute
  capacity from the pieces, or check and grow.
- Using a slice after resetting the arena past it. The bytes may
  now belong to a newer allocation; the failure is silent wrong
  data, the worst kind.
- Assuming recycled arena space is zeroed. Fresh pages are zero;
  space reused after a reset holds whatever was there before.
  Initialise what you rely on.
- Allocating in a loop with neither reset nor bound. The arena
  is large (64 MiB default) and finite; exhaustion traps.
  Long-running loops mark and reset, or reuse a fixed buffer.

**Exercise.** Join the words `["tok", "is", "small"]` with
`", "` between them into one buffer and print the result and
its length. The separator goes between words, not after the
last — the same except-first pattern as `print_xs`, applied to
building instead of printing.

**Solution.**

```tok
fn push_str(buf:[]u8, n:i64, s:[]u8) -> i64 {
  for i in 0..len(s) {
    buf[n] = s[i]
    n += 1
  }
  ret n
}
fn main() !io {
  words := ["tok", "is", "small"]
  buf := alloc(u8, 64)
  n := 0
  for i in 0..len(words) {
    if i > 0 {
      n = push_str(buf, n, ", ")
    }
    n = push_str(buf, n, words[i])
  }
  result := sub(buf, 0, n)
  print(result)
  print("\n")
  print(len(result))
  print("\n")
}
```

```text
tok, is, small
14
```

`words` is a slice of slices — a string table — which is the
next unit's subject; here it is just a convenient list to join.
The separator-before-except-first pattern appears again: before
every word after index 0, append `", "`. The result length 14
is 3 + 2 + 2 + 2 + 5, words and separators accounted. A
capacity-conscious version would compute the exact size first —
sum of word lengths plus separators — and allocate precisely;
the fixed 64 here is a bet that the input is small, and bets
like that should be labelled as such in real code, ideally with
the check that turns a lost bet into a handled case instead of
a trap.

### Unit 2.18 — Nested slices: tables and ragged matrices

Slice element types can themselves be slices. `[][]u8` is a
slice of strings — a string table. `[][]i64` is a matrix whose
rows may have different lengths, because each row is an
independent slice with its own length: ragged, not rectangular,
unless you build it rectangular. Nesting goes to any depth. An
inner slice is a 16-byte (pointer, length) element, copied by
value when indexed, iterated, or assigned, while the storage
behind it is shared — so `row := m[0]` copies the pair and
`row[0] = 99` writes into the matrix, while `m[0] = other_row`
reseats the row for everyone holding the outer slice. Both
levels of aliasing from Units 2.14 and 2.15 apply, one per
level of nesting.

Literals nest naturally: `[["ada", "grace"], ["edsger"]]` or
`[[1, 2], [3, 4, 5]]`, with the element type inferred from the
first element and empty rows taking their type from siblings.
Runtime construction uses `alloc([]u8, n)` for a table of `n`
rows, each initially an empty slice, then assigns rows one by
one. Everything a slice can do, a nested slice can: parameters,
returns, globals, `len`, `sub`, bounds-checked indexing at
every level. The one restriction is equality: outer slices of
slices cannot be compared with `==`, because elements are pairs,
not scalars — compare inner slices in a loop instead.

The program below totals a ragged matrix, finds the longest
string in a table, builds a table at runtime with `alloc`,
reseats a row, and writes through a row alias. Watch which
prints change after each mutation; that is the aliasing model
made visible at two levels.

```tok
fn longest(xs:[][]u8) -> []u8 {
  best := xs[0]
  for s in xs {
    if len(s) > len(best) {
      best = s
    }
  }
  ret best
}
fn main() !io {
  m := [[1, 2], [3, 4, 5], [6]]
  total := 0
  for row in m {
    for v in row {
      total += v
    }
  }
  print(total)
  print("\n")
  print(len(m))
  print("\n")
  for i in 0..len(m) {
    print(len(m[i]))
    print(" ")
  }
  print("\n")
  names := ["ada", "grace", "edsger"]
  print(longest(names))
  print("\n")
  table := alloc([]u8, 3)
  print(len(table[0]))
  print("\n")
  table[0] = "hi"
  table[1] = sub("hello", 1, 4)
  table[2] = "tok"
  for s in table {
    print(s)
    print(" ")
  }
  print("\n")
  grid := [[1, 2], [3, 4]]
  row := grid[0]
  row[0] = 99
  print(grid[0][0])
  print("\n")
  grid[1] = [7, 8, 9]
  print(len(grid[1]))
  print("\n")
  print(grid[1][2])
  print("\n")
}
```

```text
21
3
2 3 1 
edsger
0
hi ell tok 
99
3
9
```

**Reading it line by line.**

- The ragged matrix `[[1, 2], [3, 4, 5], [6]]` totals 21. The
  nested loop — outer over rows, inner over elements — needs no
  special casing for unequal row lengths; each inner loop runs
  to its own row's length. Row lengths print as `2 3 1`.
- `longest` seeds `best` with `xs[0]` and replaces it whenever a
  strictly longer string appears. The lengths are 3, 5, 6, so
  `edsger` wins. The strictness of `>` decides ties: with `>`
  the earliest longest string is kept, with `>=` the latest
  would replace it. Tie-breaking is a specification choice;
  make it deliberately and, if it matters, test it with equal
  lengths.
- `alloc([]u8, 3)` creates three empty rows; `len(table[0])`
  prints 0 before assignment. Fresh inner slices are empty, not
  garbage — the zero-filled arena gives null pointer and zero
  length pairs.
- Rows are then assigned a literal, a `sub` view, and a literal.
  The table prints `hi ell tok`. A row can be any `[]u8` value:
  literal, view, built buffer. The table owns the pairs; the
  bytes live wherever each row points.
- `row := grid[0]` copies the inner pair; `row[0] = 99` writes
  shared storage, so `grid[0][0]` prints 99. Two levels, same
  rule as Unit 2.14.
- `grid[1] = [7, 8, 9]` reseats the second row to a new literal
  of different length. Anyone holding the old row pair still
  sees the old row; the grid now points elsewhere. Lengths are
  per-row facts, changed by reseating, never by writing
  elements.

**Invariant to remember.** A nested slice is a slice whose
elements are pairs. Indexing once gives a pair (copied);
indexing twice reaches an element in shared storage. Reseating
`m[i]` changes the outer slice's element; writing `m[i][j]`
changes storage every alias of that row can see. Keep the two
operations distinct in your head and nested structures hold no
surprises.

**Pitfalls.**

- Assuming rectangularity: `m[i][j]` traps when row `i` is
  shorter than `j + 1`, even if other rows are long. Check
  `j < len(m[i])` for ragged data.
- Comparing tables with `==`. Outer equality is rejected at
  compile time; loop and compare rows.
- Writing through a row that is a string literal:
  `names[0][0] = 'A'` stores into read-only bytes. Build mutable
  rows in the arena when bytes must change.
- Forgetting fresh `alloc` rows are empty: indexing
  `table[0][0]` before assigning the row traps on the empty
  inner slice.
- Deep-copy expectations again: copying the outer slice shares
  every row. A true deep copy allocates the table and copies
  each row's elements.

**Exercise.** Given the ragged matrix `[[1, 2, 3], [4], [5, 6]]`,
print the sum of each row on its own line, then the sum of
column 0 (the first element of each row), guarding against rows
that might be empty even though these are not.

**Solution.**

```tok
fn main() !io {
  m := [[1, 2, 3], [4], [5, 6]]
  for row in m {
    s := 0
    for v in row {
      s += v
    }
    print(s)
    print("\n")
  }
  col := 0
  for row in m {
    if len(row) > 0 {
      col += row[0]
    }
  }
  print(col)
  print("\n")
}
```

```text
6
4
11
10
```

Row sums are 6, 4, 11 and column 0 is 1 + 4 + 5 = 10. The guard
`len(row) > 0` is the ragged-data habit: column access is where
unequal rows bite, because a column index valid for one row may
not exist in another. Writing the guard even when the current
data does not need it is what makes the code survive the next
dataset. The same shape — outer loop, inner accumulator — is
the nested-slice workhorse; transpose, column sums, and
per-row maxima are all variations on it.

### Unit 2.19 — Globals

A global is declared at top level with the same `:=` as a local:
`count := 0` outside any function. Globals are initialised in
source order before `main` runs, in an `!io` context, and an
initialiser may use earlier globals and call any function. Every
function can read and write every global; a local variable or
parameter of the same name shadows the global within its scope,
exactly as inner blocks shadow outer ones. Names beginning with
`__` are reserved for the runtime. There is no `const` and no
privacy: globals are the one deliberate piece of shared mutable
state in Tok, they are all visible at the top of the file, and
the discipline is to keep them few, named clearly, and mutated
through a small number of functions.

Why have them at all? Because real programs — a compiler above
all, which is Tok's home territory — need shared tables: a
symbol table, an arena cursor, a cache, a configuration that
every pass reads. Threading such state through every call as
extra parameters costs registers Tok does not have to spare
(Unit 2.11's six-slot limit) and clutters every signature. A
global is the honest alternative: shared state, declared in one
place, with the sharing visible to anyone who reads the top of
the file. The cost is the usual one: any function might have
changed it, so reasoning about a global's value requires knowing
who writes it. Keep the writers few and the invariant written
down.

The program below shows a call counter, a global table allocated
at startup and filled by an initialiser function, initialisation
order with a derived global, and shadowing: a function with a
parameter named like the global writes only its parameter, while
its sibling without the parameter writes the global. The
contrast in the output is the whole lesson.

```tok
calls := 0
base := 40
derived := base + 2
table := alloc(i64, 4)
fn fill_table() -> i64 {
  for i in 0..len(table) {
    table[i] = (i + 1) * (i + 1)
  }
  ret len(table)
}
filled := fill_table()
fn bump() -> i64 {
  calls += 1
  ret calls
}
fn shadowed(calls:i64) -> i64 {
  calls += 100
  ret calls
}
fn main() !io {
  print(base)
  print("\n")
  print(derived)
  print("\n")
  print(filled)
  print("\n")
  for i in 0..len(table) {
    if i > 0 {
      print(" ")
    }
    print(table[i])
  }
  print("\n")
  print(bump())
  print("\n")
  print(bump())
  print("\n")
  print(shadowed(1))
  print("\n")
  print(calls)
  print("\n")
  calls = 0
  print(bump())
  print("\n")
}
```

```text
40
42
4
1 4 9 16
1
2
101
2
1
```

**Reading it line by line.**

- `derived := base + 2` reads the earlier global `base` during
  initialisation. Order is source order, guaranteed: a global
  initialiser sees every global above it fully initialised.
  Referring to a global declared *below* in an initialiser is
  asking for a value that does not exist yet — do not build on
  it; reorder the declarations so dependencies point upward.
- `table := alloc(i64, 4)` allocates at startup, before `main`.
  The arena exists from program start, so globals can hold
  slices, tables, and buffers. `filled := fill_table()` then
  calls a function during initialisation; the function writes
  the global table's elements and returns its length. By the
  time `main` runs, the table holds 1 4 9 16.
- `bump` writes the global `calls` and returns the new value:
  1, then 2. State persists between calls because the global
  outlives every call — that persistence is the point, and also
  the hazard: `bump` is not a pure function of its arguments
  (it has none), and calling it twice gives different answers.
  Note it has no `!io`: mutating a global is not an effect Tok
  tracks. The signature contract from Unit 2.11 covers I/O, not
  shared state; globals are visible in the source instead.
- `shadowed(1)` returns 101 and leaves the global at 2: the
  parameter `calls` shadows the global throughout the function,
  so `calls += 100` writes the parameter copy. Same name, same
  syntax, different variable — resolved by the innermost
  declaration rule from Unit 2.5. This is legal and occasionally
  intended; as an accident it is miserable to debug, because the
  code reads as if it updates the counter. Name parameters
  distinctly from globals you also use.
- `calls = 0` in `main` resets the counter, and the next `bump`
  returns 1 again. Reset functions or explicit resets matter for
  testability: a program whose globals can be returned to a
  known state can be run twice in one process and reasoned about
  in pieces.

**Invariant to remember.** Globals initialise in source order
before `main`; every function sees them unless shadowed; their
values persist for the program's lifetime. For each global,
know its invariant (what values it can hold, when it changes)
and its writers (which functions mutate it). If either answer
is "anywhere, anything", the global is a bug farm — narrow it.

**Pitfalls.**

- Shadowing a global with a parameter or local by accident, then
  wondering why the global never changes. Distinct names for
  parameters that coexist with globals.
- Initialiser order dependence left implicit: a global derived
  from another must come after it. Reordering declarations for
  tidiness can break initialisation; group globals by dependency.
- Using a global where a parameter would do. If only one
  function needs the value, it is a local. Globals are for state
  genuinely shared across the program.
- No reset path: counters and caches that only grow make
  behaviour depend on history in ways tests cannot reproduce.
  Provide the reset, even if production never calls it.
- Assuming `!io` tracks global mutation. It does not. A pure-
  looking signature can still read and write globals; check the
  body when it matters.

**Exercise.** Build a global "best score" tracker: globals
`best` (starting at 0) and `attempts` (starting at 0), a
`record(score)` function that increments `attempts`, updates
`best` if beaten, and returns `best`. Record 50, 30, 80, 80,
printing the return value each time, then print `attempts`.

**Solution.**

```tok
best := 0
attempts := 0
fn record(score:i64) -> i64 {
  attempts += 1
  if score > best {
    best = score
  }
  ret best
}
fn main() !io {
  print(record(50))
  print("\n")
  print(record(30))
  print("\n")
  print(record(80))
  print("\n")
  print(record(80))
  print("\n")
  print(attempts)
  print("\n")
}
```

```text
50
50
80
80
4
```

`record` is the single writer of both globals, which is the
discipline this unit recommends: one function owns the state,
everyone else calls it. The tie at 80 does not update `best`
(strict `>`), though with equal values the distinction is
invisible here; if `record` also tracked *who* achieved the
best, the tie rule would matter and would belong in a comment.
The invariant is "best is the maximum score recorded so far, or
0 if none" — note the ambiguity that a recorded 0 and no
recordings look the same, the sentinel problem from Unit 2.10
in global form. A separate `bool` or a starting value of -1
would disambiguate, if scores are known nonnegative.

### Unit 2.20 — Printing and formatting by hand

Tok's `print` writes one value — an `i64`, `i32`, `u8`, `bool`,
or `[]u8` — with no newline, no padding, and no format string.
Everything a format string would do (field widths, alignment,
hex, signs, separators) is code you write once as helpers and
reuse. This unit builds the standard kit: right-aligned numbers
in a field width, a hex printer, a yes/no printer, and an
aligned table. The pieces are all earlier units composed:
digit counting by repeated division, digit extraction with
`% 10`, recursion to print most-significant first, the builder
pattern when the formatted text must be a value rather than
output, and the separator pattern for rows.

Two design choices recur. First, print directly or build a
string? Printing directly is simpler when the destination is
the terminal; building into a buffer (Unit 2.17) is right when
the text will be stored, compared, or written to a file.
Second, who owns the newline? Helpers that print a field should
not print the newline; the caller composing the line owns it.
That convention — field helpers never terminate lines — is what
lets the same helper serve in tables, logs, and prompts.

The program below prints a small aligned table of names and
scores with a header, then hex values, then a padded negative
number and a yes/no. Column widths are chosen from the data:
names padded to 8, scores right-aligned in width 4. When you
write such a table, decide the widths from the widest expected
entry and let longer values overflow the field gracefully —
printing wider than the width, never truncating silently,
because a truncated number is a wrong number.

```tok
fn digits(n:i64) -> i64 {
  if n == 0 {
    ret 1
  }
  count := 0
  for n != 0 {
    count += 1
    n /= 10
  }
  ret count
}
fn print_padded(n:i64, width:i64) !io {
  w := digits(n)
  if n < 0 {
    w += 1
  }
  for i in w..width {
    print(" ")
  }
  print(n)
}
fn print_name_padded(s:[]u8, width:i64) !io {
  print(s)
  for i in len(s)..width {
    print(" ")
  }
}
fn print_hex(n:i64) !io {
  if n >= 16 {
    print_hex(n / 16)
  }
  d := n % 16
  if d < 10 {
    print(d)
  } else {
    print(sub("abcdef", d - 10, d - 9))
  }
}
fn print_yes_no(b:bool) !io {
  if b {
    print("yes")
  } else {
    print("no")
  }
}
fn row(name:[]u8, score:i64) !io {
  print_name_padded(name, 8)
  print_padded(score, 4)
  print("\n")
}
fn main() !io {
  row("name", 0)
  row("ada", 95)
  row("grace", 100)
  row("edsger", 7)
  print("0x")
  print_hex(255)
  print("\n")
  print("0x")
  print_hex(0)
  print("\n")
  print("0x")
  print_hex(1193046)
  print("\n")
  print_padded(-42, 6)
  print("\n")
  print_yes_no(3 > 2)
  print(" ")
  print_yes_no(2 > 3)
  print("\n")
}
```

```text
name       0
ada       95
grace    100
edsger     7
0xff
0x0
0x123456
   -42
yes no
```

**Reading it line by line.**

- `digits` counts decimal digits by dividing by 10 until nothing
  remains, with 0 special-cased to one digit. It works for
  negatives too: `-42 / 10` is -4, `-4 / 10` is 0, so the count
  is 2 and the sign is accounted separately by the caller. The
  loop condition `n != 0` is safe here because division by 10
  strictly shrinks the magnitude toward 0 from either side.
- `print_padded` computes the printed width — digits plus a
  sign if negative — then prints spaces for the shortfall with
  `for i in w..width`, which runs zero times when the value is
  already at least `width` wide. Overflow prints in full: a
  score of 10000 in width 4 prints five characters and shifts
  the row, rather than truncating to a lie.
- `print_name_padded` is the mirror image: value first, then
  padding to width. Left-aligned text, right-aligned numbers is
  the table convention because it lines up both the starts of
  names and the units digits of numbers, which is what eyes
  compare.
- The header row reuses `row` with a score of 0, printing
  `name       0`. That is a small cheat for a demonstration; a
  real table would print a text header for the score column too,
  with its own padding call. Reusing the row function guarantees
  the header aligns with the data, which is the part that
  matters.
- `print_hex` recurses on `n / 16` before printing its own
  digit, so digits emerge most-significant first — the same
  trick as `push_int` in Unit 2.17, printing instead of
  appending. Digits above 9 index into `"abcdef"` with a
  one-byte `sub` view. It assumes `n >= 0`; a negative input
  would produce garbage digits from negative remainders, so the
  precondition belongs in a comment or a guard. 1193046 prints
  as `123456`, the packed colour from Unit 2.3 coming home.
- `print_yes_no` shows the smallest formatting helper: a `bool`
  rendered in words. Every program that prints booleans for
  humans grows one of these, or an on/off, true/false variant.
- None of the field helpers prints a newline. `row` and `main`
  own line termination, so helpers compose into any line shape.

**Invariant to remember.** Formatting is a function from values
to bytes with a contract: field width is a minimum, never a
maximum; helpers do not terminate lines; preconditions (hex of
nonnegative, width of at least the sign) are stated. When output
must be a value instead of a side effect, the same logic writes
into a builder buffer — the digit and padding arithmetic does
not change, only the sink does.

**Pitfalls.**

- Truncating numbers to fit a field. Overflow the width instead;
  a shifted column is visible, a wrong digit is not.
- Forgetting the sign in width calculations, so negative numbers
  misalign by one. Count it explicitly, as `print_padded` does.
- The smallest `i64` again: negating it wraps, so hand-rolled
  digit extraction that negates first breaks on exactly one
  input. Extract digits from the negative value directly
  (remainders are negative; take magnitudes per digit) or
  special-case it. `print` itself handles it; your helpers must
  too if they accept arbitrary `i64`.
- Padding with the wrong unit: `len(s)` counts bytes, so a name
  with multi-byte characters pads by bytes, not display width.
  For ASCII tables this is exact; for general text it is an
  approximation to state, not discover.
- Newlines inside helpers, which then cannot compose. Fields
  print fields; callers print newlines.

**Exercise.** Write `print_binary(n)` for nonnegative `n`,
printing without leading zeros (and `0` for zero), and
`print_signed(n)` that always shows a sign: `+42`, `-42`, `+0`.
Print binary for 5, 255, and 0, then signed for 42, -42, and 0,
each on its own line.

**Solution.**

```tok
fn print_binary(n:i64) !io {
  if n >= 2 {
    print_binary(n / 2)
  }
  print(n % 2)
}
fn print_signed(n:i64) !io {
  if n >= 0 {
    print("+")
  }
  print(n)
}
fn main() !io {
  print_binary(5)
  print("\n")
  print_binary(255)
  print("\n")
  print_binary(0)
  print("\n")
  print_signed(42)
  print("\n")
  print_signed(-42)
  print("\n")
  print_signed(0)
  print("\n")
}
```

```text
101
11111111
0
+42
-42
+0
```

`print_binary` is `print_hex` with base 2: recurse on the
quotient, print the remainder digit. The base case is folded
into the condition — when `n < 2` there is no recursion and the
single digit prints, which handles 0 correctly with no special
case. `print_signed` leans on `print` for the minus sign and
adds the plus itself; zero is treated as nonnegative and gets
`+0`, a convention choice stated by the `>=` test. These two
helpers plus the unit's kit — padding, hex, yes/no — cover most
of what format strings do in practice, in about sixty lines you
own, can read, and can adapt. That is the Tok bargain in
miniature: no hidden machinery, and the machinery you need is
small enough to write.

That completes the foundations: values and their arithmetic,
control flow in its three loop shapes, functions and recursion,
slices and strings as the two data structures everything else
builds on, shared state through globals, and output built by
hand. The next part takes up the structures that organise
larger programs — structs, enums, and pattern matching — with
these twenty units as the vocabulary they are expressed in.

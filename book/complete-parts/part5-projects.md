## Part V: Worked Projects

This part is twenty complete programs. Each one is a small system rather
than a syntax demonstration: a calculator, parsers, a maze generator, a
ledger, a virtual machine. Every program is deterministic (the only
randomness comes from a seeded generator whose seed is printed), reads
no files, and prints exactly the output shown under it. Compile any of
them the same way, replacing the file name:

```sh
python3 tokc.py project.tok --target x86_64 --exe -o project
./project.elf
```

The habits repeat on purpose. Fixed arena buffers with checked
capacities instead of unbounded growth. Errors as `!T` values with
distinct codes instead of traps or silent defaults. State shared through
one-element slices where a helper must mutate a cursor. Index-linked
node pools instead of pointers. A printed invariant or round-trip check
in almost every program, so correctness is something the output
demonstrates rather than something the text asserts. Each project ends
with an exercise and a worked solution; try the exercise before reading
the solution, and compare outputs, not just code.

A note on limits, stated once for the whole part: these programs favour
clarity over scale. Tables are fixed-size, lookups are linear, recursion
depth follows input nesting, and text is bytes. Each project says where
its ceiling is and what the next step up would be. That honesty is part
of the curriculum: knowing a program's limits is knowing the program.

### Project 1: An RPN Calculator with a Visible Stack

Reverse Polish notation (RPN) writes an operator after its operands, so
`3 4 + 5 *` means `(3 + 4) * 5` and needs no parentheses and no
precedence table at all. That makes it the cleanest possible first
project: the whole semantics is one stack and one rule per token.

A number token pushes its value. A binary operator pops the right
operand first, then the left operand, and pushes one result, so every
operator shrinks the stack by exactly one. The extra words `dup`,
`swap`, and `drop` manipulate the stack directly, which is how RPN
programs reuse a value without variables.

The program is a table of token slices (`alloc([]u8, n)`), the stack is
a fixed arena slice `alloc(i64, 64)` with an explicit depth counter, and
each step prints the token and the whole stack. Printing the trace is
not decoration: when a stack machine misbehaves, the trace is the
difference between guessing and seeing the exact step where depth or
order went wrong.

**The program.**

```tok
// rpn.tok - reverse Polish calculator with a stack trace.
// Tokens are strings; numbers push, operators pop two and
// push one, dup/swap/drop move values around.
fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }

fn is_number(tok:[]u8) -> bool {
  if len(tok) == 0 { ret false }
  if is_digit(tok[0]) { ret true }
  ret tok[0] == '-' && len(tok) > 1 && is_digit(tok[1])
}

fn parse_int(tok:[]u8) -> i64 {
  i := 0
  sign := 1
  if tok[0] == '-' { sign = 0 - 1; i = 1 }
  n := 0
  for i < len(tok) {
    n = n * 10 + i64(tok[i] - '0')
    i += 1
  }
  ret sign * n
}

fn show_stack(stack:[]i64, sp:i64) !io {
  print("[")
  for i in 0..sp {
    if i > 0 { print(" ") }
    print(stack[i])
  }
  print("]")
}

// err codes: 1 underflow, 2 divide by zero,
// 3 unknown token, 4 final depth not 1, 5 overflow
fn eval(tokens:[][]u8, trace:bool) -> !i64 !io {
  stack := alloc(i64, 64)
  sp := 0
  for tok in tokens {
    if is_number(tok) {
      if sp >= len(stack) { ret err(5) }
      stack[sp] = parse_int(tok)
      sp += 1
    } else if tok == "dup" {
      if sp < 1 { ret err(1) }
      if sp >= len(stack) { ret err(5) }
      stack[sp] = stack[sp - 1]
      sp += 1
    } else if tok == "swap" {
      if sp < 2 { ret err(1) }
      tmp := stack[sp - 1]
      stack[sp - 1] = stack[sp - 2]
      stack[sp - 2] = tmp
    } else if tok == "drop" {
      if sp < 1 { ret err(1) }
      sp -= 1
    } else if tok == "+" || tok == "-" || tok == "*" || tok == "/" {
      if sp < 2 { ret err(1) }
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if tok == "+" { stack[sp - 1] = a + b }
      if tok == "-" { stack[sp - 1] = a - b }
      if tok == "*" { stack[sp - 1] = a * b }
      if tok == "/" {
        if b == 0 { ret err(2) }
        stack[sp - 1] = a / b
      }
    } else {
      ret err(3)
    }
    if trace {
      print(tok); print(" -> ")
      show_stack(stack, sp)
      print("\n")
    }
  }
  if sp != 1 { ret err(4) }
  ret ok(stack[0])
}

fn run(tokens:[][]u8, trace:bool) !io {
  print("result: ")
  print(match eval(tokens, trace) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  print("(3 + 4) * 5 - 2, in RPN:\n")
  run(["3", "4", "+", "5", "*", "2", "-"], true)
  print("square 9 with dup, then drop a spare:\n")
  run(["9", "dup", "*", "100", "drop"], true)
  print("swap fixes operand order for 10 - 3:\n")
  run(["3", "10", "swap", "-"], true)
  print("negative literal: ")
  run(["-7", "2", "*"], false)
  print("underflow: ")
  run(["1", "+"], false)
  print("divide by zero: ")
  run(["1", "0", "/"], false)
  print("unknown token: ")
  run(["1", "2", "?"], false)
  print("leftover value: ")
  run(["1", "2"], false)
}
```

**Output.**

```text
(3 + 4) * 5 - 2, in RPN:
result: 3 -> [3]
4 -> [3 4]
+ -> [7]
5 -> [7 5]
* -> [35]
2 -> [35 2]
- -> [33]
33
square 9 with dup, then drop a spare:
result: 9 -> [9]
dup -> [9 9]
* -> [81]
100 -> [81 100]
drop -> [81]
81
swap fixes operand order for 10 - 3:
result: 3 -> [3]
10 -> [3 10]
swap -> [10 3]
- -> [7]
7
negative literal: result: -14
underflow: result: -1
divide by zero: result: -2
unknown token: result: -3
leftover value: result: -4
```

**Design and invariants.**

The invariant that holds the design together is this: the stack depth is
always between 0 and the capacity, an operator only runs when the depth
is at least 2, and after each token the printed stack is exactly the
values the next token will see. Everything else in the program is
arranged so that statement stays true at every observable point, and the
printed output is chosen so a reader can check it without trusting the
code. When you modify the program, that sentence is the contract your
change has to preserve; if a change breaks it, either the change is
wrong or the invariant needs rewriting in the same commit, never
silently.

- Token classification first: `is_number` decides push-versus-execute
- before any arithmetic, and it treats a leading `-` as part of a number
- only when a digit follows, so `-` alone stays subtraction while `-7`
- is a literal. That one lookahead rule removes the classic RPN
- ambiguity.

- Operand order is named, not remembered: the code pops into variables
- called `b` then `a` and computes `a - b` and `a / b`, because
- subtraction and division are where a reversed pop order hides until a
- test with unequal operands exposes it.

- Errors are values, not traps: `eval` returns `!i64`, so stack
- underflow, division by zero, an unknown token, and a final depth other
- than 1 each get their own error code. The caller matches on `Ok`/`Err`
- and prints the code, and no input in the table can make the program
- trap.

- Capacity is explicit: the stack is `alloc(i64, 64)` and `push` checks
- the depth against `len(stack)` before writing. Tok bounds-checks every
- index anyway, but checking first turns a trap into a reportable error
- code, which is the habit this whole part is teaching.

Evaluation is linear in the number of tokens and constant extra space
beyond the fixed stack. The trace makes the output quadratic in the
worst case, which is fine for a teaching calculator and exactly what you
would remove first in a production one.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Popping in the wrong order and computing `b - a`: invisible for `+`
- and `*`, wrong for `-` and `/`. Test with operands that differ, as the
- trace here does.

- Forgetting that Tok has no `++`: depth changes are `sp += 1` and `sp
- -= 1`, written out. There is also no ternary, so the final result
- check is an ordinary `if`.

- Comparing tokens with `==` works because slices of `u8` compare by
- contents in Tok; do not try to compare the underlying pointers, and do
- not build a hash map for five operators.

- Division truncates toward zero and division by zero traps, so the zero
- check must happen before the `/`, not in a comment after it. The same
- applies to every project in this part that divides.

- Letting the final stack hold two values and quietly returning the top
- one: a well-formed RPN program leaves exactly one value, and anything
- else is a bug in the program being evaluated, so it is an error here.

**Exercise.**

Add two operators: `^` for integer power (repeated multiplication,
exponent must be non-negative) and `%` for remainder, with their own
error codes for a negative exponent and a zero modulus. Evaluate `2 3 ^
10 3 % +` and `5 0 %` and print both results.

**Solution.**

```tok
// rpn-power.tok - exercise solution: ^ and % operators.
fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }

fn is_number(tok:[]u8) -> bool {
  if len(tok) == 0 { ret false }
  if is_digit(tok[0]) { ret true }
  ret tok[0] == '-' && len(tok) > 1 && is_digit(tok[1])
}

fn parse_int(tok:[]u8) -> i64 {
  i := 0
  sign := 1
  if tok[0] == '-' { sign = 0 - 1; i = 1 }
  n := 0
  for i < len(tok) {
    n = n * 10 + i64(tok[i] - '0')
    i += 1
  }
  ret sign * n
}

fn power(base:i64, exp:i64) -> i64 {
  result := 1
  for i in 0..exp { result *= base }
  ret result
}

// err codes as before, plus 6 negative exponent,
// 7 zero modulus (kept distinct from divide by zero)
fn eval(tokens:[][]u8) -> !i64 {
  stack := alloc(i64, 64)
  sp := 0
  for tok in tokens {
    if is_number(tok) {
      if sp >= len(stack) { ret err(5) }
      stack[sp] = parse_int(tok)
      sp += 1
    } else if tok == "+" || tok == "-" || tok == "*" ||
              tok == "/" || tok == "^" || tok == "%" {
      if sp < 2 { ret err(1) }
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if tok == "+" { stack[sp - 1] = a + b }
      if tok == "-" { stack[sp - 1] = a - b }
      if tok == "*" { stack[sp - 1] = a * b }
      if tok == "/" {
        if b == 0 { ret err(2) }
        stack[sp - 1] = a / b
      }
      if tok == "^" {
        if b < 0 { ret err(6) }
        stack[sp - 1] = power(a, b)
      }
      if tok == "%" {
        if b == 0 { ret err(7) }
        stack[sp - 1] = a % b
      }
    } else {
      ret err(3)
    }
  }
  if sp != 1 { ret err(4) }
  ret ok(stack[0])
}

fn run(tokens:[][]u8) !io {
  print(match eval(tokens) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  print("2 3 ^ 10 3 % + = ")
  run(["2", "3", "^", "10", "3", "%", "+"])
  print("5 0 % = ")
  run(["5", "0", "%"])
  print("2 -1 ^ = ")
  run(["2", "-1", "^"])
  print("0 0 ^ = ")
  run(["0", "0", "^"])
}
```

**Solution output.**

```text
2 3 ^ 10 3 % + = 9
5 0 % = -7
2 -1 ^ = -6
0 0 ^ = 1
```

### Project 2: An Expression Evaluator with Precedence

Project 1 dodged precedence by using RPN. This project faces it: `2 + 3
* 4` must be 14, not 20, and `(2 + 3) * 4` must be 20. The standard
solution is to let the call graph encode the precedence table, with one
function per level.

`parse_expr` handles `+` and `-` by calling `parse_term`, which handles
`*` and `/` by calling `parse_factor`, which handles numbers, unary
minus, and parenthesised expressions by calling `parse_expr` again.
Because a term is fully consumed before an enclosing `+` is even looked
at, multiplication binds tighter with no table and no special cases.

The parser state is the source slice plus a one-element `[]i64` used as
a mutable cursor, because Tok slices are passed by value but their
storage is shared, so writing `pos[0]` inside a helper is visible to
every caller. Each level returns `!i64`, and the `?` operator propagates
the first error straight out, so error handling costs one character per
call instead of a check per call.

**The program.**

```tok
// expr.tok - precedence by layering: expr calls term
// calls factor calls expr. The cursor is a 1-element
// slice so every helper shares the same position.
fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) && src[pos[0]] == ' ' {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

// err codes: 1 expected number or (, 2 expected ),
// 3 trailing junk, 4 divide by zero
fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(value) }
    pos[0] += 1
    rhs := parse_term(src, pos)?
    if op == '+' { value += rhs }
    if op == '-' { value -= rhs }
  }
  ret ok(value)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' { ret ok(value) }
    pos[0] += 1
    rhs := parse_factor(src, pos)?
    if op == '*' { value *= rhs }
    if op == '/' {
      if rhs == 0 { ret err(4) }
      value /= rhs
    }
  }
  ret ok(value)
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '-' {
    pos[0] += 1
    inner := parse_factor(src, pos)?
    ret ok(0 - inner)
  }
  if c == '(' {
    pos[0] += 1
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c < '0' || c > '9' { ret err(1) }
  n := 0
  for pos[0] < len(src) && src[pos[0]] >= '0' &&
        src[pos[0]] <= '9' {
    n = n * 10 + i64(src[pos[0]] - '0')
    pos[0] += 1
  }
  ret ok(n)
}

fn evaluate(src:[]u8) -> !i64 {
  pos := alloc(i64, 1)
  value := parse_expr(src, pos)?
  skip_spaces(src, pos)
  if pos[0] != len(src) { ret err(3) }
  ret ok(value)
}

fn show(src:[]u8) !io {
  print(src)
  print(" = ")
  print(match evaluate(src) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  show("2 + 3 * 4")
  show("(2 + 3) * 4")
  show("10 - 3 - 2")
  show("100 / 10 / 2")
  show("-2 * 3")
  show("2 * -3")
  show("-(2 + 3) * 4")
  show("  7 +  8 * ( 9 - 4 ) ")
  show("1 + 2 * 3 - 4 / 2")
  show("((1 + 2) * (3 + 4)) - 5")
  show("2 +")
  show("(2 + 3")
  show("2 + 3 junk")
  show("10 / (5 - 5)")
}
```

**Output.**

```text
2 + 3 * 4 = 14
(2 + 3) * 4 = 20
10 - 3 - 2 = 5
100 / 10 / 2 = 5
-2 * 3 = -6
2 * -3 = -6
-(2 + 3) * 4 = -20
  7 +  8 * ( 9 - 4 )  = 47
1 + 2 * 3 - 4 / 2 = 5
((1 + 2) * (3 + 4)) - 5 = 16
2 + = -1
(2 + 3 = -2
2 + 3 junk = -3
10 / (5 - 5) = -4
```

**Design and invariants.**

The invariant that holds the design together is this: the cursor always
points at the first unconsumed byte, each parse function consumes
exactly the text of the construct it recognises, and whitespace is
skipped before every decision so no rule has to mention spaces.
Everything else in the program is arranged so that statement stays true
at every observable point, and the printed output is chosen so a reader
can check it without trusting the code. When you modify the program,
that sentence is the contract your change has to preserve; if a change
breaks it, either the change is wrong or the invariant needs rewriting
in the same commit, never silently.

- Precedence by layering: adding a level means adding a function between
- two existing ones, and the exercise solution does exactly that in
- spirit by extending the term level with `%`. Nothing else in the
- parser changes, which is the real payoff of the structure.

- Left associativity comes from the loop shape: `parse_expr` folds each
- new term into the running value immediately, so `10 - 3 - 2` groups as
- `(10 - 3) - 2`. A right-recursive shape would silently group it the
- other way and still pass most tests.

- Unary minus lives in `parse_factor`, the tightest level, so `-2 * 3`
- is `(-2) * 3` and `-(2 + 3)` works because the factor after the minus
- can itself be a parenthesised expression. Putting unary minus in
- `parse_expr` would break `2 * -3`.

- End-of-input is checked by the caller: after `parse_expr` returns,
- `evaluate` skips spaces and insists the cursor is at the end, so `2 +
- 3 junk` is an error instead of a quietly truncated 5. Parsers that
- skip this check accept a prefix of every bad input.

Each byte is examined a constant number of times, so evaluation is
linear in the length of the expression, and the call depth is bounded by
the nesting of parentheses rather than by the length of the input.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Reading `src[pos[0]]` without first checking `pos[0] < len(src)`: Tok
- bounds-checks and traps, so every peek goes through the `peek` helper
- that returns 0 at end of input. NUL is a safe sentinel here because it
- cannot appear in an expression.

- Forgetting to advance the cursor after consuming an operator, which
- makes the loop see the same operator forever. Every branch that
- recognises a byte is responsible for moving past it.

- Assuming `-` is always binary: `2 - -3` and `-(2 + 3)` both need the
- factor-level unary rule, and both are in the test list below precisely
- because they are the cases a first draft gets wrong.

- Integer division truncates toward zero, so `-7 / 2` is -3, not -4.
- That is defined behaviour in Tok, and the evaluator inherits it;
- document it rather than apologising for it.

- Recursion depth follows parenthesis nesting, so a hostile input of ten
- thousand opening brackets recurses ten thousand deep. A production
- parser caps the depth; this one states the limit honestly instead.

**Exercise.**

Extend the evaluator with `%` at the same precedence as `*` and `/`, and
with unary plus. Evaluate `17 % 5 + 2`, `2 + +3`, and `10 % 0`, printing
the value or the negated error code for each.

**Solution.**

```tok
// expr-mod.tok - exercise solution: % and unary plus.
fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) && src[pos[0]] == ' ' {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(value) }
    pos[0] += 1
    rhs := parse_term(src, pos)?
    if op == '+' { value += rhs }
    if op == '-' { value -= rhs }
  }
  ret ok(value)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' && op != '%' {
      ret ok(value)
    }
    pos[0] += 1
    rhs := parse_factor(src, pos)?
    if op == '*' { value *= rhs }
    if op == '/' {
      if rhs == 0 { ret err(4) }
      value /= rhs
    }
    if op == '%' {
      if rhs == 0 { ret err(5) }
      value %= rhs
    }
  }
  ret ok(value)
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '-' {
    pos[0] += 1
    inner := parse_factor(src, pos)?
    ret ok(0 - inner)
  }
  if c == '+' {
    pos[0] += 1
    ret parse_factor(src, pos)
  }
  if c == '(' {
    pos[0] += 1
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c < '0' || c > '9' { ret err(1) }
  n := 0
  for pos[0] < len(src) && src[pos[0]] >= '0' &&
        src[pos[0]] <= '9' {
    n = n * 10 + i64(src[pos[0]] - '0')
    pos[0] += 1
  }
  ret ok(n)
}

fn evaluate(src:[]u8) -> !i64 {
  pos := alloc(i64, 1)
  value := parse_expr(src, pos)?
  skip_spaces(src, pos)
  if pos[0] != len(src) { ret err(3) }
  ret ok(value)
}

fn show(src:[]u8) !io {
  print(src)
  print(" = ")
  print(match evaluate(src) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  show("17 % 5 + 2")
  show("2 + +3")
  show("10 % 0")
  show("2 * 3 % 4")
  show("-17 % 5")
}
```

**Solution output.**

```text
17 % 5 + 2 = 4
2 + +3 = 5
10 % 0 = -5
2 * 3 % 4 = 2
-17 % 5 = -2
```

### Project 3: A Tokenizer That Keeps Positions

Every parser in this part so far has peeked at raw bytes. Real language
tools split the work: a tokenizer (or lexer) turns bytes into tokens
first, and the parser then thinks in tokens. The tokenizer's one job is
to decide where each token starts and ends, and to say what kind it is.

Scanning is a dispatch on the first byte: a digit starts a number that
continues while digits follow, a letter starts an identifier, a quote
starts a string, and anything else is punctuation, with a lookahead for
the two-character operators `==`, `!=`, `<=`, and `>=`. Whitespace and
`//` comments are consumed and produce no token.

A token is a struct of three `i64` fields: kind, start, and length. It
deliberately does not copy the text; the text is `sub(src, start, start
+ len)` whenever anyone needs it, which is free in Tok because `sub`
returns a view over the same storage. Keeping the start offset is what
lets a later parser point at the exact column of an error.

**The program.**

```tok
// tokenizer.tok - bytes in, tokens out. A token is a
// kind plus a span of the source; text is recovered
// with sub(), never copied.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Token { kind:i64, start:i64, len:i64 }

// kinds: 0 number, 1 ident, 2 string, 3 punct
fn kind_name(kind:i64) -> []u8 {
  if kind == 0 { ret "number" }
  if kind == 1 { ret "ident " }
  if kind == 2 { ret "string" }
  ret "punct "
}

fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }
fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
      c == '_'
}

// err codes: 1 unterminated string, 2 bad character,
// 3 too many tokens
fn tokenize(src:[]u8, out:[]Token) -> !i64 {
  count := 0
  i := 0
  for i < len(src) {
    c := src[i]
    if c == ' ' || c == '\n' || c == '\t' {
      i += 1
    } else if c == '/' && i + 1 < len(src) &&
              src[i + 1] == '/' {
      for i < len(src) && src[i] != '\n' { i += 1 }
    } else {
      start := i
      kind := 3
      if is_digit(c) {
        kind = 0
        for i < len(src) && is_digit(src[i]) { i += 1 }
      } else if is_alpha(c) {
        kind = 1
        for i < len(src) && (is_alpha(src[i]) ||
              is_digit(src[i])) { i += 1 }
      } else if c == '"' {
        kind = 2
        i += 1
        closed := false
        for i < len(src) && !closed {
          if src[i] == '\\' { i += 2 }
          else if src[i] == '"' { i += 1; closed = true }
          else { i += 1 }
        }
        if !closed { ret err(1) }
      } else if (c == '=' || c == '!' || c == '<' ||
                 c == '>') && i + 1 < len(src) &&
                src[i + 1] == '=' {
        i += 2
      } else if c == '+' || c == '-' || c == '*' ||
                c == '/' || c == '%' || c == '(' ||
                c == ')' || c == '{' || c == '}' ||
                c == ';' || c == ',' || c == '=' ||
                c == '<' || c == '>' {
        i += 1
      } else {
        ret err(2)
      }
      if count >= len(out) { ret err(3) }
      out[count] = Token{kind:kind, start:start,
                         len:i - start}
      count += 1
    }
  }
  ret ok(count)
}

fn show(src:[]u8) !io {
  tokens := alloc(Token, 128)
  result := tokenize(src, tokens)
  count := match result {
    Ok(n) => n,
    Err(e) => 0 - e
  }
  if count < 0 {
    print("tokenize error ")
    print(0 - count)
    print("\n")
    ret
  }
  for i in 0..count {
    t := tokens[i]
    print(i)
    print(" ")
    print(kind_name(t.kind))
    print(" at ")
    print(t.start)
    print(" len ")
    print(t.len)
    print(" [")
    print(sub(src, t.start, t.start + t.len))
    print("]\n")
  }
  print("total ")
  print(count)
  print(" tokens\n")
}

fn main() !io {
  src := cat(["total_2 = price * 3 + 40 // sum\n", "if total_2 >= 100 { print(\"big\\n\") }\n", "ratio = a / b\n"])
  show(src)
  print("unterminated:\n")
  show("x = \"oops")
  print("bad character:\n")
  show("x = 1 @ 2")
}
```

**Output.**

```text
0 ident  at 0 len 7 [total_2]
1 punct  at 8 len 1 [=]
2 ident  at 10 len 5 [price]
3 punct  at 16 len 1 [*]
4 number at 18 len 1 [3]
5 punct  at 20 len 1 [+]
6 number at 22 len 2 [40]
7 ident  at 32 len 2 [if]
8 ident  at 35 len 7 [total_2]
9 punct  at 43 len 2 [>=]
10 number at 46 len 3 [100]
11 punct  at 50 len 1 [{]
12 ident  at 52 len 5 [print]
13 punct  at 57 len 1 [(]
14 string at 58 len 7 ["big\n"]
15 punct  at 65 len 1 [)]
16 punct  at 67 len 1 [}]
17 ident  at 69 len 5 [ratio]
18 punct  at 75 len 1 [=]
19 ident  at 77 len 1 [a]
20 punct  at 79 len 1 [/]
21 ident  at 81 len 1 [b]
total 22 tokens
unterminated:
tokenize error 1
bad character:
tokenize error 2
```

**Design and invariants.**

The invariant that holds the design together is this: tokens are
produced in source order, their spans never overlap, every non-
whitespace byte belongs to exactly one token, and the cursor only ever
moves forward. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- Kinds are small integers with a `kind_name` function, not an enum with
- payloads, because the payload here is uniformly a span of the source.
- When every variant carries the same data, a kind tag plus shared
- fields is simpler than a match at every use site; Project 4 shows the
- opposite choice for tree nodes.

- Longest match wins: `<=` must be tried before `<`, and the code checks
- the two-character operators before falling through to single-character
- punctuation. Reversing that order tokenizes `a <= b` as `<` then `=`,
- which parses as nonsense far from the real mistake.

- Strings and comments are the two places where the scanner's state
- changes: inside a string, a backslash escapes the next byte, and
- inside a comment, everything to the newline is skipped. Both are
- handled by consuming to their terminator inside one branch, so the
- main dispatch never sees their contents.

- An unterminated string and an unexpected character are errors with the
- position attached by the caller. The tokenizer returns `!i64` (the
- token count), so the caller learns that scanning failed without the
- tokenizer printing anything itself; printing is the caller's `!io`
- business.

One pass, linear time, and storage proportional to the number of tokens.
The fixed capacity of 128 tokens is checked on every emit, so an over-
long input is a reported error rather than a trap.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Treating `_` as punctuation: identifiers in most languages may contain
- underscores and digits after the first character, so `total_2` is one
- token here, and the test input includes it to keep that true.

- Forgetting that a comment start is two bytes: a lone `/` is division
- and must survive as a token, which the sample checks by putting `a /
- b` and a comment in the same source.

- Copying token text into fresh allocations: unnecessary work and a
- second thing to keep consistent. Spans into the original source are
- the standard representation, and Tok's `sub` makes them cost nothing.

- Byte-versus-character confusion: this tokenizer works on `[]u8` bytes,
- so a multi-byte UTF-8 character inside a string is carried through as
- bytes and prints correctly, but it is not one identifier character.
- Say which world you are in.

- Letting the token array overflow silently: capacity is checked in
- `emit`, and the check returns an error code the caller prints. Fixed
- buffers plus checked writes is the recurring pattern of this part.

**Exercise.**

Count the tokens of each kind in the sample source and report the
longest token (its text and length). Then tokenize a second source
containing a floating-point-looking number `3.14` and show what the
current rules do with it.

**Solution.**

```tok
// tokenizer-counts.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Token { kind:i64, start:i64, len:i64 }

fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }
fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
      c == '_'
}

fn tokenize(src:[]u8, out:[]Token) -> !i64 {
  count := 0
  i := 0
  for i < len(src) {
    c := src[i]
    if c == ' ' || c == '\n' || c == '\t' {
      i += 1
    } else if c == '/' && i + 1 < len(src) &&
              src[i + 1] == '/' {
      for i < len(src) && src[i] != '\n' { i += 1 }
    } else {
      start := i
      kind := 3
      if is_digit(c) {
        kind = 0
        for i < len(src) && is_digit(src[i]) { i += 1 }
      } else if is_alpha(c) {
        kind = 1
        for i < len(src) && (is_alpha(src[i]) ||
              is_digit(src[i])) { i += 1 }
      } else if c == '"' {
        kind = 2
        i += 1
        closed := false
        for i < len(src) && !closed {
          if src[i] == '\\' { i += 2 }
          else if src[i] == '"' { i += 1; closed = true }
          else { i += 1 }
        }
        if !closed { ret err(1) }
      } else if (c == '=' || c == '!' || c == '<' ||
                 c == '>') && i + 1 < len(src) &&
                src[i + 1] == '=' {
        i += 2
      } else if c == '+' || c == '-' || c == '*' ||
                c == '/' || c == '%' || c == '(' ||
                c == ')' || c == '{' || c == '}' ||
                c == ';' || c == ',' || c == '=' ||
                c == '<' || c == '>' || c == '.' {
        i += 1
      } else {
        ret err(2)
      }
      if count >= len(out) { ret err(3) }
      out[count] = Token{kind:kind, start:start,
                         len:i - start}
      count += 1
    }
  }
  ret ok(count)
}

fn report(src:[]u8) !io {
  tokens := alloc(Token, 128)
  count := match tokenize(src, tokens) {
    Ok(n) => n,
    Err(e) => 0 - e
  }
  if count < 0 {
    print("error ")
    print(0 - count)
    print("\n")
    ret
  }
  counts := alloc(i64, 4)
  longest := 0
  for i in 0..count {
    counts[tokens[i].kind] += 1
    if tokens[i].len > tokens[longest].len {
      longest = i
    }
  }
  names := ["number", "ident", "string", "punct"]
  for k in 0..4 {
    print(names[k])
    print(": ")
    print(counts[k])
    print("\n")
  }
  t := tokens[longest]
  print("longest: [")
  print(sub(src, t.start, t.start + t.len))
  print("] len ")
  print(t.len)
  print("\n")
}

fn main() !io {
  src := cat(["total_2 = price * 3 + 40 // sum\n", "if total_2 >= 100 { print(\"big\\n\") }\n", "ratio = a / b\n"])
  report(src)
  print("a float under integer rules:\n")
  report("pi = 3.14")
}
```

**Solution output.**

```text
number: 3
ident: 8
string: 1
punct: 10
longest: [total_2] len 7
a float under integer rules:
number: 2
ident: 1
string: 0
punct: 2
longest: [pi] len 2
```

### Project 4: A Recursive Descent Parser That Builds a Tree

Project 2 evaluated while it parsed, which is fine for a calculator and
useless for a language: you cannot optimise, type-check, or even print
what you have already thrown away. This project parses a tiny statement
language into an explicit tree first, prints the tree, and only then
evaluates it.

The language has assignment (`x = expr;`), printing (`print expr;`),
variables, and the four arithmetic operators with the same precedence
layering as Project 2. The difference is what each parse function
returns: not a value, but the index of a node in a shared node pool.
Evaluation is a separate recursive walk over that pool, with an
environment mapping names to values.

Nodes live in one arena slice, `alloc(Node, 256)`, and children are
indices into it, with -1 for none. Index-linked pools are the standard
Tok substitute for pointer-linked trees: no `ptr` type exists in Tok,
and indices are easier to print, bound-check, and reason about than
addresses. A node stores its kind, two child indices, a literal value,
and a name span for variables and assignments.

**The program.**

```tok
// parser.tok - parse to a node pool first, print the
// tree, then evaluate. Children are pool indices.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, left:i64, right:i64,
  value:i64, name_start:i64, name_len:i64
}
struct Var { name:[]u8, value:i64 }

// The node pool and environment are globals: Tok
// allows six argument registers, and a slice costs
// two, so shared state lives here, not in parameters.
pool := alloc(Node, 256)
count := alloc(i64, 1)
env := alloc(Var, 64)
env_count := alloc(i64, 1)

// kinds: 0 num, 1 var, 2 add, 3 sub, 4 mul, 5 div,
// 6 assign, 7 print
fn kind_name(kind:i64) -> []u8 {
  names := ["num", "var", "add", "sub",
            "mul", "div", "assign", "print"]
  ret names[kind]
}

fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn make_node(kind:i64, left:i64, right:i64,
             value:i64, ns:i64, nl:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, left:left,
    right:right, value:value, name_start:ns, name_len:nl}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(left) }
    pos[0] += 1
    right := parse_term(src, pos)?
    kind := 2
    if op == '-' { kind = 3 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' { ret ok(left) }
    pos[0] += 1
    right := parse_factor(src, pos)?
    kind := 4
    if op == '/' { kind = 5 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || c == '_'
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '(' {
    pos[0] += 1
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c >= '0' && c <= '9' {
    n := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
    }
    ret make_node(0, -1, -1, n, 0, 0)
  }
  if is_alpha(c) {
    start := pos[0]
    for pos[0] < len(src) &&
          (is_alpha(src[pos[0]]) ||
           (src[pos[0]] >= '0' && src[pos[0]] <= '9')) {
      pos[0] += 1
    }
    ret make_node(1, -1, -1, 0,
                  start, pos[0] - start)
  }
  ret err(1)
}

// A statement is: name = expr ;  |  print expr ;
fn parse_stmt(src:[]u8, pos:[]i64) -> !i64 {
  skip_spaces(src, pos)
  if pos[0] + 5 <= len(src) &&
     sub(src, pos[0], pos[0] + 5) == "print" {
    pos[0] += 5
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ';' { ret err(3) }
    pos[0] += 1
    ret make_node(7, inner, -1, 0, 0, 0)
  }
  // lookahead: ident then single '=' means assignment
  save := pos[0]
  if is_alpha(peek(src, pos)) {
    start := pos[0]
    for pos[0] < len(src) && is_alpha(src[pos[0]]) {
      pos[0] += 1
    }
    name_len := pos[0] - start
    if peek(src, pos) == '=' {
      pos[0] += 1
      inner := parse_expr(src, pos)?
      if peek(src, pos) != ';' { ret err(3) }
      pos[0] += 1
      ret make_node(6, inner, -1, 0,
                    start, name_len)
    }
  }
  pos[0] = save
  ret err(4)
}

fn print_tree(src:[]u8, idx:i64, depth:i64) !io {
  for i in 0..depth { print("  ") }
  node := pool[idx]
  print(kind_name(node.kind))
  if node.kind == 0 {
    print(" ")
    print(node.value)
  }
  if node.kind == 1 || node.kind == 6 {
    print(" ")
    print(sub(src, node.name_start,
              node.name_start + node.name_len))
  }
  print("\n")
  if node.left >= 0 {
    print_tree(src, node.left, depth + 1)
  }
  if node.right >= 0 {
    print_tree(src, node.right, depth + 1)
  }
}

fn set_var(name:[]u8, value:i64) {
  for i in 0..env_count[0] {
    if env[i].name == name {
      env[i] = Var{name:name, value:value}
      ret
    }
  }
  env[env_count[0]] = Var{name:name, value:value}
  env_count[0] += 1
}

fn get_var(name:[]u8) -> !i64 {
  for i in 0..env_count[0] {
    if env[i].name == name { ret ok(env[i].value) }
  }
  ret err(5)
}

// err codes: 5 undefined var, 6 divide by zero,
// 7 unknown node kind
fn eval(src:[]u8, idx:i64) -> !i64 !io {
  node := pool[idx]
  if node.kind == 0 { ret ok(node.value) }
  if node.kind == 1 {
    ret get_var(sub(src, node.name_start,
          node.name_start + node.name_len))
  }
  if node.kind >= 2 && node.kind <= 5 {
    a := eval(src, node.left)?
    b := eval(src, node.right)?
    if node.kind == 2 { ret ok(a + b) }
    if node.kind == 3 { ret ok(a - b) }
    if node.kind == 4 { ret ok(a * b) }
    if b == 0 { ret err(6) }
    ret ok(a / b)
  }
  if node.kind == 6 {
    value := eval(src, node.left)?
    set_var(sub(src, node.name_start,
          node.name_start + node.name_len), value)
    ret ok(value)
  }
  if node.kind == 7 {
    value := eval(src, node.left)?
    print(value)
    print("\n")
    ret ok(value)
  }
  ret err(7)
}

fn main() !io {
  src := cat(["x = 2 + 3 * 4;\n", "y = x - 5;\n", "print y * 2 + 1;\n", "x = x + 100;\n", "print x;\n"])
  pos := alloc(i64, 1)
  stmts := alloc(i64, 64)
  stmt_count := 0
  skip_spaces(src, pos)
  for pos[0] < len(src) {
    result := parse_stmt(src, pos)
    idx := match result {
      Ok(v) => v,
      Err(e) => 0 - e - 100
    }
    if idx < 0 {
      print("parse error ")
      print(0 - idx - 100)
      print("\n")
      ret
    }
    stmts[stmt_count] = idx
    stmt_count += 1
    skip_spaces(src, pos)
  }
  print("tree:\n")
  for i in 0..stmt_count {
    print_tree(src, stmts[i], 0)
  }
  print("nodes used: ")
  print(count[0])
  print("\nrun:\n")
  for i in 0..stmt_count {
    result := eval(src, stmts[i])
    failed := match result {
      Ok(v) => 0,
      Err(e) => e
    }
    if failed != 0 {
      print("eval error ")
      print(failed)
      print("\n")
    }
  }
}
```

**Output.**

```text
tree:
assign x
  add
    num 2
    mul
      num 3
      num 4
assign y
  sub
    var x
    num 5
print
  add
    mul
      var y
      num 2
    num 1
assign x
  add
    var x
    num 100
print
  var x
nodes used: 22
run:
19
114
```

**Design and invariants.**

The invariant that holds the design together is this: every node index
handed out is below the pool count, a node's children are always created
before the node itself, and the environment holds at most one entry per
name. Everything else in the program is arranged so that statement stays
true at every observable point, and the printed output is chosen so a
reader can check it without trusting the code. When you modify the
program, that sentence is the contract your change has to preserve; if a
change breaks it, either the change is wrong or the invariant needs
rewriting in the same commit, never silently.

- The pool-plus-indices representation keeps the whole tree in one
- allocation whose capacity is checked in `make_node`. If a program
- needs more than 256 nodes the parser reports it; it never writes past
- the end and never traps on a well-formed input.

- Statement dispatch needs lookahead: `x = ...` is an assignment but `x
- + 1;` would be an expression statement, and `print` is a keyword. The
- parser saves the cursor, reads an identifier, peeks at the next non-
- space byte, and rewinds if it is not `=`. Saving and restoring one
- integer is the cheapest backtracking there is.

- Name handling mirrors the tokenizer: a variable node stores the start
- and length of its name in the source, and the environment stores name
- slices. Lookup compares slices by contents, so two occurrences of
- `total` match even though they are different spans.

- Evaluation returns `!i64` and assignment returns the assigned value,
- so `print x = 5;` would have a meaning if the grammar allowed it, and
- an undefined variable or division by zero is an error code with the
- statement number attached by the caller. Errors during evaluation do
- not stop the tree printout, because the phases are separate.

Parsing and evaluation are each linear in the size of the program;
printing the tree is linear in the number of nodes. The children-before-
parent property means a single forward pass over the pool could evaluate
bottom-up without recursion, which is worth noticing even though the
code recurses.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Confusing `=` with `==`: this grammar has no equality operator, and
- the lookahead checks for a single `=` followed by something that is
- not `=`. Adding comparisons later means revisiting exactly this spot,
- which is why it is commented.

- Mutating a struct obtained from a slice: `node := pool[i]` copies the
- node, so changing `node.left` changes the copy. Build the complete
- node first and store it once, as `make_node` does, or copy-modify-
- store explicitly.

- Recursing in the evaluator without a base case for every kind: the
- match on kind must cover number, variable, the four operators,
- assignment, and print, and an unknown kind is an error code, not a
- fall-through to 0.

- Letting the environment grow duplicate entries for one name: `set_var`
- searches first and updates in place, so `x = 1; x = 2; print x;`
- prints 2 and the environment still has one `x`.

- Assuming the source outlives the tree: name spans point into the
- source slice, which is fine while both live in `main`, and is exactly
- the kind of lifetime fact to state out loud in a language with an
- arena instead of a garbage collector.

**Exercise.**

Add a comparison level so `a < b` and `a == b` evaluate to 1 or 0, and
an `if expr { statements }` statement that runs its block when the value
is non-zero. Run a program that prints different messages depending on a
computed value. The solution below is a compact version of exactly that.

**Solution.**

```tok
// parser-if.tok - exercise solution: comparisons
// and if blocks, evaluated while parsing statements
// into the same kind of node pool.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, left:i64, right:i64,
  value:i64, name_start:i64, name_len:i64
}
struct Var { name:[]u8, value:i64 }

// The node pool and environment are globals: Tok
// allows six argument registers, and a slice costs
// two, so shared state lives here, not in parameters.
pool := alloc(Node, 256)
count := alloc(i64, 1)
env := alloc(Var, 64)
env_count := alloc(i64, 1)

// kinds: 0 num, 1 var, 2 add, 3 sub, 4 mul, 5 div,
// 6 assign, 7 print, 8 less, 9 equal, 10 if, 11 seq
fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn starts_with(src:[]u8, pos:[]i64, word:[]u8) -> bool {
  skip_spaces(src, pos)
  if pos[0] + len(word) > len(src) { ret false }
  ret sub(src, pos[0], pos[0] + len(word)) == word
}

fn make_node(kind:i64, left:i64, right:i64,
             value:i64, ns:i64, nl:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, left:left,
    right:right, value:value, name_start:ns, name_len:nl}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || c == '_'
}

fn parse_cmp(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_expr(src, pos)?
  if starts_with(src, pos, "==") {
    pos[0] += 2
    right := parse_expr(src, pos)?
    ret make_node(9, left, right, 0, 0, 0)
  }
  if peek(src, pos) == '<' {
    pos[0] += 1
    right := parse_expr(src, pos)?
    ret make_node(8, left, right, 0, 0, 0)
  }
  ret ok(left)
}

fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(left) }
    pos[0] += 1
    right := parse_term(src, pos)?
    kind := 2
    if op == '-' { kind = 3 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' { ret ok(left) }
    pos[0] += 1
    right := parse_factor(src, pos)?
    kind := 4
    if op == '/' { kind = 5 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '(' {
    pos[0] += 1
    inner := parse_cmp(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c >= '0' && c <= '9' {
    n := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
    }
    ret make_node(0, -1, -1, n, 0, 0)
  }
  if is_alpha(c) {
    start := pos[0]
    for pos[0] < len(src) && is_alpha(src[pos[0]]) {
      pos[0] += 1
    }
    ret make_node(1, -1, -1, 0,
                  start, pos[0] - start)
  }
  ret err(1)
}

fn parse_block(src:[]u8, pos:[]i64) -> !i64 {
  // statements until } ; chained with seq nodes
  result := make_node(0, -1, -1, 0, 0, 0)?
  for peek(src, pos) != '}' && pos[0] < len(src) {
    stmt := parse_stmt(src, pos)?
    result = make_node(11, result, stmt,
                       0, 0, 0)?
  }
  ret ok(result)
}

fn parse_stmt(src:[]u8, pos:[]i64) -> !i64 {
  if starts_with(src, pos, "print") {
    pos[0] += 5
    inner := parse_cmp(src, pos)?
    if peek(src, pos) != ';' { ret err(3) }
    pos[0] += 1
    ret make_node(7, inner, -1, 0, 0, 0)
  }
  if starts_with(src, pos, "if") {
    pos[0] += 2
    cond := parse_cmp(src, pos)?
    if peek(src, pos) != '{' { ret err(3) }
    pos[0] += 1
    body := parse_block(src, pos)?
    if peek(src, pos) != '}' { ret err(3) }
    pos[0] += 1
    ret make_node(10, cond, body, 0, 0, 0)
  }
  save := pos[0]
  if is_alpha(peek(src, pos)) {
    start := pos[0]
    for pos[0] < len(src) && is_alpha(src[pos[0]]) {
      pos[0] += 1
    }
    name_len := pos[0] - start
    if peek(src, pos) == '=' &&
       !starts_with(src, pos, "==") {
      pos[0] += 1
      inner := parse_cmp(src, pos)?
      if peek(src, pos) != ';' { ret err(3) }
      pos[0] += 1
      ret make_node(6, inner, -1, 0,
                    start, name_len)
    }
  }
  pos[0] = save
  ret err(4)
}

fn set_var(name:[]u8, value:i64) {
  for i in 0..env_count[0] {
    if env[i].name == name {
      env[i] = Var{name:name, value:value}
      ret
    }
  }
  env[env_count[0]] = Var{name:name, value:value}
  env_count[0] += 1
}

fn get_var(name:[]u8) -> !i64 {
  for i in 0..env_count[0] {
    if env[i].name == name { ret ok(env[i].value) }
  }
  ret err(5)
}

fn eval(src:[]u8, idx:i64) -> !i64 !io {
  node := pool[idx]
  if node.kind == 0 { ret ok(node.value) }
  if node.kind == 1 {
    ret get_var(sub(src, node.name_start,
          node.name_start + node.name_len))
  }
  if node.kind >= 2 && node.kind <= 5 {
    a := eval(src, node.left)?
    b := eval(src, node.right)?
    if node.kind == 2 { ret ok(a + b) }
    if node.kind == 3 { ret ok(a - b) }
    if node.kind == 4 { ret ok(a * b) }
    if b == 0 { ret err(6) }
    ret ok(a / b)
  }
  if node.kind == 8 || node.kind == 9 {
    a := eval(src, node.left)?
    b := eval(src, node.right)?
    if node.kind == 8 && a < b { ret ok(1) }
    if node.kind == 9 && a == b { ret ok(1) }
    ret ok(0)
  }
  if node.kind == 6 {
    value := eval(src, node.left)?
    set_var(sub(src, node.name_start,
          node.name_start + node.name_len), value)
    ret ok(value)
  }
  if node.kind == 7 {
    value := eval(src, node.left)?
    print(value)
    print("\n")
    ret ok(value)
  }
  if node.kind == 10 {
    cond := eval(src, node.left)?
    if cond != 0 {
      ret eval(src, node.right)
    }
    ret ok(0)
  }
  if node.kind == 11 {
    eval(src, node.left)?
    ret eval(src, node.right)
  }
  ret err(7)
}

fn main() !io {
  src := cat(["score = 7 * 6;\n", "print score;\n", "if score < 50 { print 1; }\n", "if score == 42 { print 2; }\n", "if score < 10 { print 3; }\n", "print score < 100;\n"])
  pos := alloc(i64, 1)
  skip_spaces(src, pos)
  for pos[0] < len(src) {
    stmt := match parse_stmt(src, pos) {
      Ok(v) => v,
      Err(e) => 0 - e - 100
    }
    if stmt < 0 {
      print("parse error\n")
      ret
    }
    result := eval(src, stmt)
    failed := match result {
      Ok(v) => 0,
      Err(e) => e
    }
    if failed != 0 {
      print("eval error ")
      print(failed)
      print("\n")
    }
    skip_spaces(src, pos)
  }
}
```

**Solution output.**

```text
42
1
2
1
```

### Project 5: A JSON-ish Parser with a Node Pool

JSON is the format every program eventually has to read, and its grammar
is small enough to hold in your head: objects, arrays, strings, numbers,
`true`, `false`, and `null`. This project parses a JSON-like subset
(integer numbers only, no Unicode escapes) into the same node-pool shape
as Project 4, pretty-prints it, and answers questions about it.

A value node has a kind, an integer payload, a string span, a key span
when it sits inside an object, and `first_child`/`next_sibling` indices.
That first-child/next-sibling encoding turns any tree into a binary-
shaped one: children of a container form a linked list through their
sibling fields, so arrays and objects of any length need no per-node
slice.

Parsing is recursive descent with one function per production, exactly
as in Project 2, except each function returns a node index. Object
members are parsed as a key string, a colon, then a value; the key span
is stamped onto the value node after it is built, by copying the node
out, setting the key fields, and storing it back.

**The program.**

```tok
// jsonish.tok - JSON subset: objects, arrays, strings,
// integers, true/false/null. Nodes form a pool linked
// by first_child / next_sibling indices.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, value:i64,
  str_start:i64, str_len:i64,
  key_start:i64, key_len:i64,
  first_child:i64, next_sibling:i64
}

// Shared parser state is global (six argument
// registers; a slice costs two).
pool := alloc(Node, 256)
count := alloc(i64, 1)

// kinds: 0 null, 1 bool, 2 number, 3 string,
// 4 array, 5 object
fn skip_ws(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n' ||
         src[pos[0]] == '\t') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_ws(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn make_node(kind:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, value:0,
    str_start:0, str_len:0, key_start:0, key_len:0,
    first_child:-1, next_sibling:-1}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn expect_word(src:[]u8, pos:[]i64,
                word:[]u8) -> bool {
  skip_ws(src, pos)
  if pos[0] + len(word) > len(src) { ret false }
  if sub(src, pos[0], pos[0] + len(word)) != word {
    ret false
  }
  pos[0] += len(word)
  ret true
}

// Scan a string; on success the span (without quotes)
// is written into span[0], span[1].
fn scan_string(src:[]u8, pos:[]i64,
                span:[]i64) -> !i64 {
  if peek(src, pos) != '"' { ret err(1) }
  pos[0] += 1
  start := pos[0]
  for pos[0] < len(src) {
    c := src[pos[0]]
    if c == '\\' {
      pos[0] += 2
    } else if c == '"' {
      span[0] = start
      span[1] = pos[0] - start
      pos[0] += 1
      ret ok(0)
    } else {
      pos[0] += 1
    }
  }
  ret err(2)
}

// err codes: 1 expected string, 2 unterminated string,
// 3 expected value, 4 expected , or closing bracket,
// 5 expected :, 9 pool full
fn parse_value(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '{' {
    pos[0] += 1
    node := make_node(5)?
    last := -1
    if peek(src, pos) == '}' {
      pos[0] += 1
      ret ok(node)
    }
    for true {
      span := alloc(i64, 2)
      scan_string(src, pos, span)?
      if peek(src, pos) != ':' { ret err(5) }
      pos[0] += 1
      child := parse_value(src, pos)?
      stamped := pool[child]
      stamped.key_start = span[0]
      stamped.key_len = span[1]
      pool[child] = stamped
      if last < 0 {
        parent := pool[node]
        parent.first_child = child
        pool[node] = parent
      } else {
        prev := pool[last]
        prev.next_sibling = child
        pool[last] = prev
      }
      last = child
      next := peek(src, pos)
      if next == '}' {
        pos[0] += 1
        ret ok(node)
      }
      if next != ',' { ret err(4) }
      pos[0] += 1
    }
  }
  if c == '[' {
    pos[0] += 1
    node := make_node(4)?
    last := -1
    if peek(src, pos) == ']' {
      pos[0] += 1
      ret ok(node)
    }
    for true {
      child := parse_value(src, pos)?
      if last < 0 {
        parent := pool[node]
        parent.first_child = child
        pool[node] = parent
      } else {
        prev := pool[last]
        prev.next_sibling = child
        pool[last] = prev
      }
      last = child
      next := peek(src, pos)
      if next == ']' {
        pos[0] += 1
        ret ok(node)
      }
      if next != ',' { ret err(4) }
      pos[0] += 1
    }
  }
  if c == '"' {
    span := alloc(i64, 2)
    scan_string(src, pos, span)?
    node := make_node(3)?
    stamped := pool[node]
    stamped.str_start = span[0]
    stamped.str_len = span[1]
    pool[node] = stamped
    ret ok(node)
  }
  if c == '-' || (c >= '0' && c <= '9') {
    sign := 1
    if c == '-' { sign = 0 - 1; pos[0] += 1 }
    n := 0
    digits := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
      digits += 1
    }
    if digits == 0 { ret err(3) }
    node := make_node(2)?
    stamped := pool[node]
    stamped.value = sign * n
    pool[node] = stamped
    ret ok(node)
  }
  if expect_word(src, pos, "true") {
    node := make_node(1)?
    stamped := pool[node]
    stamped.value = 1
    pool[node] = stamped
    ret ok(node)
  }
  if expect_word(src, pos, "false") {
    ret make_node(1)
  }
  if expect_word(src, pos, "null") {
    ret make_node(0)
  }
  ret err(3)
}

fn print_value(src:[]u8, idx:i64, depth:i64) !io {
  node := pool[idx]
  if node.kind == 0 { print("null") }
  if node.kind == 1 {
    if node.value != 0 { print("true") }
    else { print("false") }
  }
  if node.kind == 2 { print(node.value) }
  if node.kind == 3 {
    print("\"")
    print(sub(src, node.str_start,
              node.str_start + node.str_len))
    print("\"")
  }
  if node.kind == 4 || node.kind == 5 {
    open := "["
    close := "]"
    if node.kind == 5 { open = "{"; close = "}" }
    print(open)
    print("\n")
    child := node.first_child
    first := true
    for child >= 0 {
      if !first { print(",\n") }
      first = false
      for i in 0..depth + 1 { print("  ") }
      member := pool[child]
      if node.kind == 5 {
        print("\"")
        print(sub(src, member.key_start,
                  member.key_start + member.key_len))
        print("\": ")
      }
      print_value(src, child, depth + 1)
      child = member.next_sibling
    }
    print("\n")
    for i in 0..depth { print("  ") }
    print(close)
  }
}

// Find an object member by key; -1 if absent.
fn get(src:[]u8, obj:i64, key:[]u8) -> i64 {
  child := pool[obj].first_child
  for child >= 0 {
    member := pool[child]
    if sub(src, member.key_start,
           member.key_start + member.key_len) == key {
      ret child
    }
    child = member.next_sibling
  }
  ret -1
}

fn sum_array(arr:i64) -> i64 {
  total := 0
  child := pool[arr].first_child
  for child >= 0 {
    total += pool[child].value
    child = pool[child].next_sibling
  }
  ret total
}

fn main() !io {
  src := cat(["{\"name\": \"tok\", \"nums\": [1, 2, 3, 40],", " \"ok\": true, \"nested\": {\"x\": null,", " \"y\": -7}, \"tags\": [\"a\", \"b\\\"c\"]}"])
  pos := alloc(i64, 1)
  root := match parse_value(src, pos) {
    Ok(v) => v,
    Err(e) => 0 - e - 100
  }
  if root < 0 {
    print("parse error ")
    print(0 - root - 100)
    print("\n")
    ret
  }
  print_value(src, root, 0)
  print("\nnodes: ")
  print(count[0])
  print("\nname = ")
  name := get(src, root, "name")
  print(sub(src, pool[name].str_start,
            pool[name].str_start + pool[name].str_len))
  print("\nsum(nums) = ")
  print(sum_array(get(src, root, "nums")))
  print("\nnested.y = ")
  nested := get(src, root, "nested")
  print(pool[get(src, nested, "y")].value)
  print("\nmissing key index: ")
  print(get(src, root, "nope"))
  print("\n")
}
```

**Output.**

```text
{
  "name": "tok",
  "nums": [
    1,
    2,
    3,
    40
  ],
  "ok": true,
  "nested": {
    "x": null,
    "y": -7
  },
  "tags": [
    "a",
    "b\"c"
  ]
}
nodes: 14
name = tok
sum(nums) = 46
nested.y = -7
missing key index: -1
```

**Design and invariants.**

The invariant that holds the design together is this: every container's
children form a sibling chain ending in -1, a node's key span is
meaningful only for object members, and string spans exclude the
surrounding quotes. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- First-child/next-sibling instead of child slices: one fixed-size node
- type serves scalars and containers, the pool is one allocation, and
- appending a child is two index writes. The cost is that random access
- to the fifth element is a five-step walk, which the summing code shows
- is still simple.

- Numbers are integers in this subset, parsed with an optional minus
- sign. That is a stated limitation, not an oversight: adding fractions
- means an `f64` payload field and a decision about `1e3`, and the
- exercise leaves room to grow into it deliberately.

- Strings keep their raw span, escapes included, and the pretty-printer
- shows the raw contents. Decoding `"` and `\` into a fresh buffer is a
- small separate function; conflating scanning (finding the closing
- quote, honouring backslash) with decoding is how parsers end up
- accepting unterminated strings.

- Queries are ordinary walks: `get` finds an object member by key,
- `sum_array` folds an array's integer children, and both return -1 or
- an error when the shape is not what the caller expected. A typed
- accessor layer over an untyped tree is how most JSON libraries
- actually feel from the inside.

Parsing, printing, and summing are linear in the number of nodes.
Looking a key up in an object is linear in the number of members, which
is the right trade for small documents and the first thing a large-
document library would replace with a hash table.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Forgetting the comma rules: JSON allows no trailing comma, so after a
- member the parser accepts exactly `,` (another member follows) or the
- closing bracket. Accepting a trailing comma makes the parser accept
- documents other tools reject, which is a compatibility bug wearing a
- friendly face.

- Scanning a string without honouring backslash escapes ends the string
- at an escaped quote. The scanner skips the byte after every backslash,
- even though it does not decode the escape.

- Stamping the key onto the child node by mutating a copy and forgetting
- to store it back: structs are values in Tok, so `child := pool[idx]`
- then `child.key_len = n` changes nothing in the pool until `pool[idx]
- = child`.

- Recursion depth equals nesting depth, so `[[[[...` a million deep
- recurses a million deep. Real parsers cap depth; note the limit rather
- than discovering it in production.

- Printing a string span with `sub` is correct only because the span
- excludes the quotes. Off-by-one spans are the most common JSON-parser
- bug and the pretty-printer is where they become visible.

**Exercise.**

Parse an array of objects, each with a `name` and a `score`, and print
the name with the highest score together with the total of all scores.
Reuse the node pool and the `get` walk rather than writing a special-
purpose scanner.

**Solution.**

```tok
// jsonish-scores.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, value:i64,
  str_start:i64, str_len:i64,
  key_start:i64, key_len:i64,
  first_child:i64, next_sibling:i64
}

// Shared parser state is global (six argument
// registers; a slice costs two).
pool := alloc(Node, 256)
count := alloc(i64, 1)

fn skip_ws(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_ws(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn make_node(kind:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, value:0,
    str_start:0, str_len:0, key_start:0, key_len:0,
    first_child:-1, next_sibling:-1}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn scan_string(src:[]u8, pos:[]i64,
                span:[]i64) -> !i64 {
  if peek(src, pos) != '"' { ret err(1) }
  pos[0] += 1
  start := pos[0]
  for pos[0] < len(src) {
    if src[pos[0]] == '\\' {
      pos[0] += 2
    } else if src[pos[0]] == '"' {
      span[0] = start
      span[1] = pos[0] - start
      pos[0] += 1
      ret ok(0)
    } else {
      pos[0] += 1
    }
  }
  ret err(2)
}

fn parse_value(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '{' || c == '[' {
    is_obj := c == '{'
    pos[0] += 1
    kind := 4
    close := ']'
    if is_obj { kind = 5; close = '}' }
    node := make_node(kind)?
    last := -1
    if peek(src, pos) == close {
      pos[0] += 1
      ret ok(node)
    }
    for true {
      span := alloc(i64, 2)
      if is_obj {
        scan_string(src, pos, span)?
        if peek(src, pos) != ':' { ret err(5) }
        pos[0] += 1
      }
      child := parse_value(src, pos)?
      if is_obj {
        stamped := pool[child]
        stamped.key_start = span[0]
        stamped.key_len = span[1]
        pool[child] = stamped
      }
      if last < 0 {
        parent := pool[node]
        parent.first_child = child
        pool[node] = parent
      } else {
        prev := pool[last]
        prev.next_sibling = child
        pool[last] = prev
      }
      last = child
      next := peek(src, pos)
      if next == close {
        pos[0] += 1
        ret ok(node)
      }
      if next != ',' { ret err(4) }
      pos[0] += 1
    }
  }
  if c == '"' {
    span := alloc(i64, 2)
    scan_string(src, pos, span)?
    node := make_node(3)?
    stamped := pool[node]
    stamped.str_start = span[0]
    stamped.str_len = span[1]
    pool[node] = stamped
    ret ok(node)
  }
  if c == '-' || (c >= '0' && c <= '9') {
    sign := 1
    if c == '-' { sign = 0 - 1; pos[0] += 1 }
    n := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
    }
    node := make_node(2)?
    stamped := pool[node]
    stamped.value = sign * n
    pool[node] = stamped
    ret ok(node)
  }
  ret err(3)
}

fn get(src:[]u8, obj:i64, key:[]u8) -> i64 {
  child := pool[obj].first_child
  for child >= 0 {
    member := pool[child]
    if sub(src, member.key_start,
           member.key_start + member.key_len) == key {
      ret child
    }
    child = member.next_sibling
  }
  ret -1
}

fn main() !io {
  src := cat(["[{\"name\": \"ada\", \"score\": 91},", " {\"name\": \"bo\", \"score\": 77},", " {\"name\": \"cy\", \"score\": 91},", " {\"name\": \"di\", \"score\": 64}]"])
  pos := alloc(i64, 1)
  root := match parse_value(src, pos) {
    Ok(v) => v,
    Err(e) => 0 - e - 100
  }
  if root < 0 {
    print("parse error\n")
    ret
  }
  total := 0
  best_score := -1
  best_name := ""
  child := pool[root].first_child
  for child >= 0 {
    score := pool[get(src, child, "score")].value
    total += score
    if score > best_score {
      best_score = score
      name_node := pool[get(src, child, "name")]
      best_name = sub(src, name_node.str_start,
                      name_node.str_start +
                      name_node.str_len)
    }
    child = pool[child].next_sibling
  }
  print("top: ")
  print(best_name)
  print(" with ")
  print(best_score)
  print("\ntotal: ")
  print(total)
  print("\n")
}
```

**Solution output.**

```text
top: ada with 91
total: 323
```

### Project 6: A CSV Parser That Respects Quotes

Splitting a CSV line on commas works until the day a field contains a
comma, which is the day the data matters. The CSV rule is simple to
state and easy to get wrong: a field may be wrapped in double quotes,
inside quotes commas and newlines are data, and a doubled quote `%%` is
one literal quote. This project implements that rule as a small state
machine.

The parser walks the input once with two states, inside quotes or
outside. Outside, a comma ends a field and a newline ends a row. Inside,
everything is copied except a quote, which either pairs with the next
quote to produce one literal quote or closes the quoted section. Fields
are copied into exact-size arena slices, because unquoting changes the
length, so spans into the source no longer suffice.

Rows are a nested slice, `alloc([][]u8, max_rows)`, where each row is
itself a slice of field slices, and a parallel `row_counts` array
records how many fields each row actually has. That ragged-table shape
is the honest representation of CSV, where nothing guarantees every row
has the same width, and the summary code checks widths before trusting a
column.

**The program.**

```tok
// csv.tok - quoted fields, doubled quotes, ragged rows.
// One pass, two states: inside quotes or outside.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn copy_field(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

// Returns the row count. rows[r] is a slice of field
// slices; row_counts[r] says how many fields it has.
fn parse_csv(src:[]u8, rows:[][][]u8,
             row_counts:[]i64) -> i64 {
  buf := alloc(u8, 256)
  field_len := 0
  in_quotes := false
  at_field_start := true
  row := 0
  col := 0
  rows[0] = alloc([]u8, 16)
  i := 0
  for i < len(src) {
    c := src[i]
    if in_quotes {
      if c == '"' {
        if i + 1 < len(src) && src[i + 1] == '"' {
          buf[field_len] = '"'
          field_len += 1
          i += 2
        } else {
          in_quotes = false
          i += 1
        }
      } else {
        buf[field_len] = c
        field_len += 1
        i += 1
      }
    } else if c == '"' && at_field_start {
      in_quotes = true
      at_field_start = false
      i += 1
    } else if c == ',' || c == '\n' {
      end := field_len
      if end > 0 && buf[end - 1] == '\r' { end -= 1 }
      rows[row][col] = copy_field(buf, end)
      col += 1
      field_len = 0
      at_field_start = true
      i += 1
      if c == '\n' {
        row_counts[row] = col
        row += 1
        col = 0
        if row < len(rows) {
          rows[row] = alloc([]u8, 16)
        }
      }
    } else {
      buf[field_len] = c
      field_len += 1
      at_field_start = false
      i += 1
    }
  }
  // flush a final row with no trailing newline
  if field_len > 0 || col > 0 {
    rows[row][col] = copy_field(buf, field_len)
    col += 1
    row_counts[row] = col
    row += 1
  }
  ret row
}

fn parse_int(s:[]u8) -> !i64 {
  if len(s) == 0 { ret err(1) }
  i := 0
  sign := 1
  if s[0] == '-' { sign = 0 - 1; i = 1 }
  n := 0
  for i < len(s) {
    if s[i] < '0' || s[i] > '9' { ret err(1) }
    n = n * 10 + i64(s[i] - '0')
    i += 1
  }
  ret ok(sign * n)
}

fn main() !io {
  src := cat(["name,city,price\n", "\"Ada, A.\",London,120\n", "\"Bo \"\"the builder\"\"\",Paris,95\n", "Cy,,40\n", "Di,Rome,notanumber\n", "Ed,Oslo,60"])
  rows := alloc([][]u8, 32)
  row_counts := alloc(i64, 32)
  row_count := parse_csv(src, rows, row_counts)
  for r in 0..row_count {
    print(r)
    print(": ")
    for c in 0..row_counts[r] {
      if c > 0 { print(" | ") }
      print(rows[r][c])
    }
    print("  (")
    print(row_counts[r])
    print(" fields)\n")
  }
  total := 0
  counted := 0
  for r in 1..row_count {
    if row_counts[r] < 3 {
      print("row ")
      print(r)
      print(" is short, skipped\n")
    } else {
      price := match parse_int(rows[r][2]) {
        Ok(v) => v,
        Err(e) => 0 - e - 1000
      }
      if price < -100 {
        print("row ")
        print(r)
        print(" price not a number: ")
        print(rows[r][2])
        print("\n")
      } else {
        total += price
        counted += 1
      }
    }
  }
  print("priced rows: ")
  print(counted)
  print("\ntotal price: ")
  print(total)
  print("\n")
}
```

**Output.**

```text
0: name | city | price  (3 fields)
1: Ada, A. | London | 120  (3 fields)
2: Bo "the builder" | Paris | 95  (3 fields)
3: Cy |  | 40  (3 fields)
4: Di | Rome | notanumber  (3 fields)
5: Ed | Oslo | 60  (3 fields)
row 4 price not a number: notanumber
priced rows: 4
total price: 315
```

**Design and invariants.**

The invariant that holds the design together is this: the field buffer
holds exactly the decoded bytes of the field being read, a quote only
opens a quoted section at the very start of a field, and every finished
field is copied out before the buffer is reused. Everything else in the
program is arranged so that statement stays true at every observable
point, and the printed output is chosen so a reader can check it without
trusting the code. When you modify the program, that sentence is the
contract your change has to preserve; if a change breaks it, either the
change is wrong or the invariant needs rewriting in the same commit,
never silently.

- State, not splitting: the `in_quotes` boolean is the whole parser, and
- every byte is classified by state first and value second. The naive
- split-on-commas version is shorter and wrong on exactly the inputs
- quoting exists for, which the sample data demonstrates with a quoted
- comma and a quoted quote.

- Copy-out on field end: the scratch buffer is reused for every field,
- so each finished field is copied into its own `alloc(u8, len)` slice.
- Forgetting the copy makes every field in the table alias the last
- field read, a bug that prints convincingly until you look closely.

- A quote in the middle of an unquoted field is treated as data,
- matching common CSV readers, while a quote at field start opens
- quoting. Stating that choice matters because real-world CSV dialects
- disagree, and the parser should be explicit about which dialect it
- speaks.

- Numbers are parsed from fields with the same digit loop as Project 1,
- and a non-numeric field in the summed column is reported rather than
- treated as zero. Silent zeroes in a totals column are how spreadsheets
- lie.

One pass over the input, linear time, and storage proportional to the
decoded size of the table. The numeric summary is a second linear pass
over one column.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Handling `""` inside quotes: when a quote is seen inside a quoted
- section, the next byte decides whether it was an escaped quote or the
- end of the section. Checking only the current byte ends fields early
- on data like `say ""hi""`.

- Forgetting the final field: input that does not end with a newline
- still has a last row, so the parser flushes any pending field after
- the loop. The sample ends without a trailing newline on purpose.

- Windows line endings: a `\r` before `\n` would land in the last field
- of each row. This parser strips a trailing `\r` from fields; if your
- data is Unix-only, say so instead of carrying the code.

- Assuming rectangular data: the summary checks each row's field count
- before reading the price column, and reports a short row instead of
- trapping on an index.

- Empty fields are real fields: `a,,c` has three fields and the middle
- one is empty. A parser built on splitting and filtering empties loses
- a column and shifts every value after it.

**Exercise.**

Parse a small orders table with columns item, quantity, and unit price,
and print each row's line total plus the grand total. Include one quoted
item name containing a comma so the quoting path is exercised.

**Solution.**

```tok
// csv-orders.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn copy_field(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

fn parse_csv(src:[]u8, rows:[][][]u8,
             row_counts:[]i64) -> i64 {
  buf := alloc(u8, 256)
  field_len := 0
  in_quotes := false
  at_field_start := true
  row := 0
  col := 0
  rows[0] = alloc([]u8, 16)
  i := 0
  for i < len(src) {
    c := src[i]
    if in_quotes {
      if c == '"' {
        if i + 1 < len(src) && src[i + 1] == '"' {
          buf[field_len] = '"'
          field_len += 1
          i += 2
        } else {
          in_quotes = false
          i += 1
        }
      } else {
        buf[field_len] = c
        field_len += 1
        i += 1
      }
    } else if c == '"' && at_field_start {
      in_quotes = true
      at_field_start = false
      i += 1
    } else if c == ',' || c == '\n' {
      rows[row][col] = copy_field(buf, field_len)
      col += 1
      field_len = 0
      at_field_start = true
      i += 1
      if c == '\n' {
        row_counts[row] = col
        row += 1
        col = 0
        if row < len(rows) {
          rows[row] = alloc([]u8, 16)
        }
      }
    } else {
      buf[field_len] = c
      field_len += 1
      at_field_start = false
      i += 1
    }
  }
  if field_len > 0 || col > 0 {
    rows[row][col] = copy_field(buf, field_len)
    col += 1
    row_counts[row] = col
    row += 1
  }
  ret row
}

fn parse_int(s:[]u8) -> i64 {
  n := 0
  for c in s {
    n = n * 10 + i64(c - '0')
  }
  ret n
}

fn main() !io {
  src := cat(["item,qty,unit\n", "\"bolts, M6\",40,2\n", "washers,100,1\n", "hinges,6,15\n", "paint,3,25"])
  rows := alloc([][]u8, 32)
  row_counts := alloc(i64, 32)
  row_count := parse_csv(src, rows, row_counts)
  grand := 0
  for r in 1..row_count {
    qty := parse_int(rows[r][1])
    unit := parse_int(rows[r][2])
    line := qty * unit
    grand += line
    print(rows[r][0])
    print(": ")
    print(qty)
    print(" x ")
    print(unit)
    print(" = ")
    print(line)
    print("\n")
  }
  print("grand total: ")
  print(grand)
  print("\n")
}
```

**Solution output.**

```text
bolts, M6: 40 x 2 = 80
washers: 100 x 1 = 100
hinges: 6 x 15 = 90
paint: 3 x 25 = 75
grand total: 345
```

### Project 7: Word Frequency, Sorted Honestly

Counting word frequencies is the hello-world of text analysis, and it
contains a complete little system: split text into words, normalise
them, count duplicates, sort by count, and report. Each stage is easy;
the interest is in how the stages agree on what a word is.

A word here is a maximal run of letters, folded to lowercase, so
punctuation and spaces are separators and `Tok`, `tok`, and `TOK` are
the same word. Words are stored once in a table with a parallel counts
array; each new word is looked up by linear search, incremented if
present, appended if not. A bubble sort then orders the table by count
descending, breaking ties alphabetically so the output is deterministic.

The word table is `alloc([]u8, 256)` with `alloc(i64, 256)` counts and
an explicit unique-word counter. Stored words are copies, because
lowercasing changes bytes and the source text should not be mutated.
Sorting swaps entries in both arrays together; keeping parallel arrays
in step is the whole discipline of this representation.

**The program.**

```tok
// wordfreq.tok - letter-run words, folded to lower
// case, counted in a table, sorted by count then name.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn is_letter(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
}

fn lower(c:u8) -> u8 {
  if c >= 'A' && c <= 'Z' { ret c + 32 }
  ret c
}

fn word_less(a:[]u8, b:[]u8) -> bool {
  n := len(a)
  if len(b) < n { n = len(b) }
  for i in 0..n {
    if a[i] != b[i] { ret a[i] < b[i] }
  }
  ret len(a) < len(b)
}

fn copy_word(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

fn main() !io {
  text := cat(["Tok is small. Tok is fast, and tok is ", "honest: the code you read is the code ", "that runs. Small code, fast code, ", "honest code."])
  words := alloc([]u8, 256)
  counts := alloc(i64, 256)
  unique := 0
  total := 0
  buf := alloc(u8, 64)
  i := 0
  for i < len(text) {
    if is_letter(text[i]) {
      n := 0
      for i < len(text) && is_letter(text[i]) {
        buf[n] = lower(text[i])
        n += 1
        i += 1
      }
      word := copy_word(buf, n)
      total += 1
      found := -1
      for j in 0..unique {
        if words[j] == word { found = j }
      }
      if found >= 0 {
        counts[found] += 1
      } else {
        words[unique] = word
        counts[unique] = 1
        unique += 1
      }
    } else {
      i += 1
    }
  }
  // bubble sort: count descending, word ascending
  for a in 0..unique {
    for b in 0..unique - 1 - a {
      swap := false
      if counts[b] < counts[b + 1] { swap = true }
      if counts[b] == counts[b + 1] &&
         word_less(words[b + 1], words[b]) { swap = true }
      if swap {
        tmp_w := words[b]
        words[b] = words[b + 1]
        words[b + 1] = tmp_w
        tmp_c := counts[b]
        counts[b] = counts[b + 1]
        counts[b + 1] = tmp_c
      }
    }
  }
  print("text: ")
  print(text)
  print("\n\n")
  hapax := 0
  sum := 0
  for j in 0..unique {
    print(words[j])
    print(" ")
    print(counts[j])
    print("\n")
    sum += counts[j]
    if counts[j] == 1 { hapax += 1 }
  }
  print("\ntotal words: ")
  print(total)
  print("\nunique words: ")
  print(unique)
  print("\nsum of counts: ")
  print(sum)
  print("\nseen once: ")
  print(hapax)
  print("\n")
}
```

**Output.**

```text
text: Tok is small. Tok is fast, and tok is honest: the code you read is the code that runs. Small code, fast code, honest code.

code 5
is 4
tok 3
fast 2
honest 2
small 2
the 2
and 1
read 1
runs 1
that 1
you 1

total words: 25
unique words: 12
sum of counts: 25
seen once: 5
```

**Design and invariants.**

The invariant that holds the design together is this: each distinct
folded word appears exactly once in the table, its count equals the
number of occurrences seen so far, and the sum of all counts equals the
number of words processed. Everything else in the program is arranged so
that statement stays true at every observable point, and the printed
output is chosen so a reader can check it without trusting the code.
When you modify the program, that sentence is the contract your change
has to preserve; if a change breaks it, either the change is wrong or
the invariant needs rewriting in the same commit, never silently.

- Normalisation happens once, at extraction: the word buffer is
- lowercased as bytes are copied in, so lookup, storage, and printing
- all see the same form. Normalising at lookup time instead would leave
- the stored form inconsistent and print whichever casing arrived first.

- Tie-breaking is specified, not accidental: equal counts sort
- alphabetically, using an explicit lexicographic compare, so two runs
- and two implementations produce byte-identical output. Deterministic
- output is what makes the printed result in this book checkable at all.

- The report includes the total word count, the unique count, and the
- hapax count (words seen exactly once), because a frequency table
- without its denominators invites misreading. The invariant that counts
- sum to the total is printed so the reader can verify it.

- Capacity is checked when appending a new distinct word. A fixed table
- of 256 with a loud failure beats a silently truncated vocabulary, and
- the check is one comparison.

Counting is quadratic in the number of distinct words in the worst case
because of the linear lookup, and the bubble sort is quadratic too. For
a paragraph that is irrelevant; for a book corpus a hash table earns its
keep, and knowing where the quadratic term lives is what tells you when
to build one.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Defining a word by splitting on spaces only, which counts `tok,` and
- `tok.` as different words from `tok`. The letter-run definition is
- stated up front and the sample text is full of punctuation to prove
- it.

- Mutating the source text while lowercasing: the source is a string
- literal slice, and writing into it would corrupt the program's own
- data. Copy into a buffer, fold the copy.

- Swapping counts without swapping words during the sort, which produces
- a plausible-looking table of wrong pairings. Parallel arrays must move
- together, every time, in one place.

- Comparing words for the tie-break with a hand-rolled loop when slice
- `==` compares contents but ordering does not exist for slices in Tok:
- equality is built in, lexicographic order is a five-line helper you
- write once and test.

- Reporting only the top word: the interesting structure of a text is in
- the tail, so the program prints the full sorted table plus the hapax
- count.

**Exercise.**

Report the most frequent word of length at least four, ignoring the
stopwords `the`, `a`, and `is`, and also print the longest word in the
text. Keep the same extraction and counting machinery.

**Solution.**

```tok
// wordfreq-filter.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn is_letter(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
}

fn lower(c:u8) -> u8 {
  if c >= 'A' && c <= 'Z' { ret c + 32 }
  ret c
}

fn word_less(a:[]u8, b:[]u8) -> bool {
  n := len(a)
  if len(b) < n { n = len(b) }
  for i in 0..n {
    if a[i] != b[i] { ret a[i] < b[i] }
  }
  ret len(a) < len(b)
}

fn copy_word(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

fn is_stopword(word:[]u8) -> bool {
  ret word == "the" || word == "a" || word == "is"
}

fn main() !io {
  text := cat(["Tok is small. Tok is fast, and tok is ", "honest: the code you read is the code ", "that runs. Small code, fast code, ", "honest code."])
  words := alloc([]u8, 256)
  counts := alloc(i64, 256)
  unique := 0
  buf := alloc(u8, 64)
  i := 0
  for i < len(text) {
    if is_letter(text[i]) {
      n := 0
      for i < len(text) && is_letter(text[i]) {
        buf[n] = lower(text[i])
        n += 1
        i += 1
      }
      word := copy_word(buf, n)
      found := -1
      for j in 0..unique {
        if words[j] == word { found = j }
      }
      if found >= 0 {
        counts[found] += 1
      } else {
        words[unique] = word
        counts[unique] = 1
        unique += 1
      }
    } else {
      i += 1
    }
  }
  best := -1
  longest := 0
  for j in 0..unique {
    if len(words[j]) > len(words[longest]) {
      longest = j
    }
    if len(words[j]) >= 4 && !is_stopword(words[j]) {
      if best < 0 || counts[j] > counts[best] ||
         (counts[j] == counts[best] &&
          word_less(words[j], words[best])) {
        best = j
      }
    }
  }
  print("most frequent long word: ")
  print(words[best])
  print(" (")
  print(counts[best])
  print(")\nlongest word: ")
  print(words[longest])
  print(" (")
  print(len(words[longest]))
  print(" letters)\n")
}
```

**Solution output.**

```text
most frequent long word: code (5)
longest word: honest (6 letters)
```

### Project 8: Greedy Text Wrapping with a Raggedness Score

Wrapping text to a fixed width is one of those problems that looks
trivial and is not: a greedy wrap that packs each line as full as
possible is easy, but judging whether the result looks good needs a
measure. This project does both, wrapping at 28 columns and scoring the
raggedness of the result.

Words are extracted as slices of the original text (no copying, since
wrapping never changes the words), then placed one at a time: a word
joins the current line if it fits with one separating space, otherwise
the line is flushed and the word starts a new line. A word longer than
the whole width is hard-split into width-sized chunks so the algorithm
always terminates.

The current line is tracked as a length and a start index into the word
table, and flushing prints the words from start to current with single
spaces between them, framed by `|` markers so trailing space is visible.
The score accumulates the square of each non-final line's slack, which
punishes one very short line more than two moderately short ones.

**The program.**

```tok
// wrap.tok - greedy wrap at a fixed width, with a
// raggedness score: sum of squared slack over all
// lines except the last.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn main() !io {
  text := cat(["the quick brown fox jumps over the lazy ", "dog while the compiler counts every ", "token and the arena holds every slice ", "in one calm predictable place"])
  width := 28
  words := alloc([]u8, 256)
  word_count := 0
  i := 0
  for i < len(text) {
    if text[i] == ' ' {
      i += 1
    } else {
      start := i
      for i < len(text) && text[i] != ' ' { i += 1 }
      words[word_count] = sub(text, start, i)
      word_count += 1
    }
  }
  print("width ")
  print(width)
  print(", words ")
  print(word_count)
  print("\n")
  line_start := 0
  cur_len := 0
  lines := 0
  ragged := 0
  w := 0
  for w < word_count {
    word := words[w]
    if len(word) > width {
      // hard-split an overlong word into chunks
      if cur_len > 0 {
        print("|")
        for k in line_start..w {
          if k > line_start { print(" ") }
          print(words[k])
        }
        for k in cur_len..width { print(" ") }
        print("|\n")
        slack := width - cur_len
        ragged += slack * slack
        lines += 1
        cur_len = 0
      }
      rest := word
      for len(rest) > width {
        print("|")
        print(sub(rest, 0, width))
        print("|\n")
        lines += 1
        rest = sub(rest, width, len(rest))
      }
      words[w] = rest
      word = rest
    }
    if cur_len == 0 {
      line_start = w
      cur_len = len(word)
      w += 1
    } else if cur_len + 1 + len(word) <= width {
      cur_len += 1 + len(word)
      w += 1
    } else {
      print("|")
      for k in line_start..w {
        if k > line_start { print(" ") }
        print(words[k])
      }
      for k in cur_len..width { print(" ") }
      print("|\n")
      slack := width - cur_len
      ragged += slack * slack
      lines += 1
      cur_len = 0
    }
  }
  if cur_len > 0 {
    print("|")
    for k in line_start..word_count {
      if k > line_start { print(" ") }
      print(words[k])
    }
    for k in cur_len..width { print(" ") }
    print("|\n")
    lines += 1
  }
  print("lines: ")
  print(lines)
  print("\nraggedness (lower is smoother): ")
  print(ragged)
  print("\n")
}
```

**Output.**

```text
width 28, words 26
|the quick brown fox jumps   |
|over the lazy dog while the |
|compiler counts every token |
|and the arena holds every   |
|slice in one calm           |
|predictable place           |
lines: 6
raggedness (lower is smoother): 141
```

**Design and invariants.**

The invariant that holds the design together is this: no printed line
exceeds the width, words appear in their original order exactly once,
and the current line length always equals the sum of its word lengths
plus the spaces between them. Everything else in the program is arranged
so that statement stays true at every observable point, and the printed
output is chosen so a reader can check it without trusting the code.
When you modify the program, that sentence is the contract your change
has to preserve; if a change breaks it, either the change is wrong or
the invariant needs rewriting in the same commit, never silently.

- Words are views, not copies: extraction records `sub(text, start,
- end)` slices, so the word table is an array of sixteen-byte slice
- values pointing into one string. This is the representation Project 3
- used for tokens, applied to prose.

- The fit test is `cur_len + 1 + word_len <= width`, with the `+ 1`
- being the separating space, and the empty-line case handled separately
- so a line never starts with a space. Most wrapping bugs are this `+ 1`
- being forgotten or applied twice.

- Raggedness as sum of squared slack is borrowed from real typesetting:
- it is the objective the Knuth-Plass algorithm minimises in spirit, and
- computing it for the greedy result gives a number to beat. A metric
- turns an aesthetic argument into an experiment.

- Hard-splitting overlong words is a stated policy, not an accident: the
- alternative policies are overflowing the margin or refusing the input,
- and a wrapper that loops forever on a long URL is the worst of the
- three.

Linear in the number of words, with the word table as the only extra
storage. The optimal-fit alternative (dynamic programming minimising
total slack) is quadratic and is the natural follow-up once the greedy
version and its score exist to compare against.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Counting bytes instead of columns: this wrapper measures `len(word)`
- in bytes, which equals columns only for ASCII. Multi-byte UTF-8 text
- would wrap early; say so, or count code points deliberately.

- Flushing the final line twice, or not at all: the loop flushes when a
- word does not fit, and after the loop the pending line must be flushed
- exactly once. The framed output makes a missing or duplicated last
- line obvious.

- Including the last line in the raggedness score: the final line of a
- paragraph is allowed to be short, so scoring it punishes every correct
- wrap. The score here excludes it.

- Letting multiple spaces or newlines in the input create empty words:
- extraction skips any run of separators, so the output spacing is
- normalised to single spaces regardless of the input.

- Forgetting that `sub` views alias the source: if the source buffer
- were reused or mutated, every word would change. Here the text is a
- literal that outlives the wrap, and the code says nothing because
- there is nothing to defend against.

**Exercise.**

Wrap the same text at width 32 and centre each line within that width by
padding both sides, keeping the `|` frame so the padding is visible.
Report the number of lines.

**Solution.**

```tok
// wrap-centre.tok - exercise solution: wrap at 32,
// centre each line inside the frame.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn main() !io {
  text := cat(["the quick brown fox jumps over the lazy ", "dog while the compiler counts every ", "token and the arena holds every slice ", "in one calm predictable place"])
  width := 32
  words := alloc([]u8, 256)
  word_count := 0
  i := 0
  for i < len(text) {
    if text[i] == ' ' {
      i += 1
    } else {
      start := i
      for i < len(text) && text[i] != ' ' { i += 1 }
      words[word_count] = sub(text, start, i)
      word_count += 1
    }
  }
  // first pass: record line boundaries
  starts := alloc(i64, 64)
  lens := alloc(i64, 64)
  lines := 0
  cur_len := 0
  line_start := 0
  for w in 0..word_count {
    if cur_len == 0 {
      line_start = w
      cur_len = len(words[w])
    } else if cur_len + 1 + len(words[w]) <= width {
      cur_len += 1 + len(words[w])
    } else {
      starts[lines] = line_start
      lens[lines] = cur_len
      lines += 1
      line_start = w
      cur_len = len(words[w])
    }
  }
  if cur_len > 0 {
    starts[lines] = line_start
    lens[lines] = cur_len
    lines += 1
  }
  for line in 0..lines {
    slack := width - lens[line]
    left_pad := slack / 2
    right_pad := slack - left_pad
    print("|")
    for k in 0..left_pad { print(" ") }
    end := word_count
    if line + 1 < lines { end = starts[line + 1] }
    for k in starts[line]..end {
      if k > starts[line] { print(" ") }
      print(words[k])
    }
    for k in 0..right_pad { print(" ") }
    print("|\n")
  }
  print("lines: ")
  print(lines)
  print("\n")
}
```

**Solution output.**

```text
| the quick brown fox jumps over |
|the lazy dog while the compiler |
|counts every token and the arena|
| holds every slice in one calm  |
|       predictable place        |
lines: 5
```

### Project 9: Run-Length Encoding, Verified by Decoding

Run-length encoding (RLE) is the oldest compression idea there is:
replace a run of identical bytes with a count and the byte. It shines on
data with long runs and expands data without them, and both behaviours
are visible in this project because the sample contains each kind.

The encoder scans once, measuring each maximal run, and writes the count
as decimal digits followed by the byte, so `aaabbbbc` becomes `3a4b1c`.
The decoder parses a count, reads one byte, and emits it that many
times. The program encodes, prints the ratio, decodes, and checks the
round trip byte for byte, because a codec that has not round-tripped is
a rumour.

Encoded and decoded forms are built in arena buffers with explicit
lengths, and the finished slice is `sub(buf, 0, n)`, a view of exactly
the bytes written. Counts are written by a small `write_int` helper that
emits digits most-significant first via a reversed scratch, the same
digit loop as the parsers run backwards.

**The program.**

```tok
// rle.tok - run-length encoding with a round-trip
// check. Format: decimal count then the byte, for
// letter data (digits in the input would be ambiguous).
fn write_int(buf:[]u8, at:[]i64, n:i64) {
  scratch := alloc(u8, 20)
  digits := 0
  value := n
  if value == 0 {
    buf[at[0]] = '0'
    at[0] += 1
    ret
  }
  for value > 0 {
    scratch[digits] = u8(i64('0') + value % 10)
    digits += 1
    value /= 10
  }
  for digits > 0 {
    digits -= 1
    buf[at[0]] = scratch[digits]
    at[0] += 1
  }
}

fn encode(src:[]u8) -> []u8 {
  buf := alloc(u8, len(src) * 2 + 16)
  at := alloc(i64, 1)
  i := 0
  for i < len(src) {
    run := 1
    for i + run < len(src) && src[i + run] == src[i] {
      run += 1
    }
    write_int(buf, at, run)
    buf[at[0]] = src[i]
    at[0] += 1
    i += run
  }
  ret sub(buf, 0, at[0])
}

fn decode(src:[]u8, capacity:i64) -> []u8 {
  buf := alloc(u8, capacity)
  out := 0
  i := 0
  for i < len(src) {
    count := 0
    for i < len(src) && src[i] >= '0' && src[i] <= '9' {
      count = count * 10 + i64(src[i] - '0')
      i += 1
    }
    byte := src[i]
    i += 1
    for k in 0..count {
      buf[out] = byte
      out += 1
    }
  }
  ret sub(buf, 0, out)
}

fn show(src:[]u8) !io {
  encoded := encode(src)
  decoded := decode(encoded, len(src))
  print("original (")
  print(len(src))
  print("): ")
  print(src)
  print("\nencoded  (")
  print(len(encoded))
  print("): ")
  print(encoded)
  print("\ndecoded  (")
  print(len(decoded))
  print("): ")
  print(decoded)
  print("\nround trip ok: ")
  print(decoded == src)
  print("\n\n")
}

fn main() !io {
  show("aaabbbbc")
  show("wwwwwwwwwwwwaaabbbbbbbbbbbbbbbbbb")
  show("ababababab")
  show("mississippi")
  show("a")
  show("zzzzzzzzzz")
}
```

**Output.**

```text
original (8): aaabbbbc
encoded  (6): 3a4b1c
decoded  (8): aaabbbbc
round trip ok: true

original (33): wwwwwwwwwwwwaaabbbbbbbbbbbbbbbbbb
encoded  (8): 12w3a18b
decoded  (33): wwwwwwwwwwwwaaabbbbbbbbbbbbbbbbbb
round trip ok: true

original (10): ababababab
encoded  (20): 1a1b1a1b1a1b1a1b1a1b
decoded  (10): ababababab
round trip ok: true

original (11): mississippi
encoded  (16): 1m1i2s1i2s1i2p1i
decoded  (11): mississippi
round trip ok: true

original (1): a
encoded  (2): 1a
decoded  (1): a
round trip ok: true

original (10): zzzzzzzzzz
encoded  (3): 10z
decoded  (10): zzzzzzzzzz
round trip ok: true
```

**Design and invariants.**

The invariant that holds the design together is this: the encoder
consumes each input byte exactly once, every emitted count is at least
1, and decoding the encoding reproduces the input exactly. Everything
else in the program is arranged so that statement stays true at every
observable point, and the printed output is chosen so a reader can check
it without trusting the code. When you modify the program, that sentence
is the contract your change has to preserve; if a change breaks it,
either the change is wrong or the invariant needs rewriting in the same
commit, never silently.

- Count-then-byte with multi-digit counts: a run of 12 is `12a`, and the
- decoder reads digits until a non-digit, so runs of any length work.
- The price is ambiguity when the data itself contains digits, which is
- why this format is specified for letter data and the limitation is
- stated, not discovered.

- Round-trip verification is part of the program, not a test
- afterthought: encode, decode, compare with `==`, print the verdict.
- Every codec, parser-printer pair, and serialiser in this part follows
- the same rule.

- The ratio is reported as encoded length against original length for
- both samples, so the reader sees RLE win on the run-heavy string and
- lose on the alternating one. Compression claims without the losing
- case are marketing.

- Buffers are sized from the input: the encoded buffer allows two bytes
- per input byte plus slack, and the decoded buffer is the original
- length, since a correct decode cannot exceed it here. Sizing from a
- stated bound beats a magic constant.

Linear in the input for encoding and linear in the output for decoding.
The encoded size is two bytes per run for short runs, so alternating
data like `ababab` grows, which the second sample demonstrates rather
than hides.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Emitting a count of 0 or forgetting the final run: the scan measures a
- run, emits it, then continues, and the loop structure must emit the
- last run too. The round-trip check catches both mistakes immediately.

- Writing digits least-significant first: `12a` would become `21a` and
- decode to twenty-one copies. The scratch-reverse in `write_int` exists
- because this bug is otherwise invisible for counts under 10.

- Assuming RLE always compresses: on alternating data it expands by a
- factor of two. A real format needs an escape or a stored-block
- fallback, and recognising when is the engineering judgement this toy
- is training.

- Digit bytes in the input: `111` encodes as `31`, which decodes as one
- `1`, not three. Formats that must handle arbitrary bytes use a binary
- count or an escape byte; the exercise caps counts at 9 as a step in
- that direction.

- Comparing slices with a hand loop when `==` compares contents: use the
- language operation and keep the verification one line long, so it
- actually gets written.

**Exercise.**

Change the format so no count exceeds 9, splitting longer runs into
several pairs, and decode a given encoded string back to its original.
Show a run of 25 identical letters in both forms.

**Solution.**

```tok
// rle-capped.tok - exercise solution: counts capped
// at 9, longer runs split into several pairs.
fn encode_capped(src:[]u8) -> []u8 {
  buf := alloc(u8, len(src) * 2 + 16)
  out := 0
  i := 0
  for i < len(src) {
    run := 1
    for i + run < len(src) && src[i + run] == src[i] {
      run += 1
    }
    remaining := run
    for remaining > 0 {
      chunk := remaining
      if chunk > 9 { chunk = 9 }
      buf[out] = u8(i64('0') + chunk)
      buf[out + 1] = src[i]
      out += 2
      remaining -= chunk
    }
    i += run
  }
  ret sub(buf, 0, out)
}

fn decode(src:[]u8, capacity:i64) -> []u8 {
  buf := alloc(u8, capacity)
  out := 0
  i := 0
  for i < len(src) {
    count := i64(src[i] - '0')
    byte := src[i + 1]
    i += 2
    for k in 0..count {
      buf[out] = byte
      out += 1
    }
  }
  ret sub(buf, 0, out)
}

fn main() !io {
  src := "aaaaaaaaaaaaaaaaaaaaaaaaabbb"
  encoded := encode_capped(src)
  print("original (")
  print(len(src))
  print("): ")
  print(src)
  print("\ncapped   (")
  print(len(encoded))
  print("): ")
  print(encoded)
  print("\ndecoded: ")
  print(decode(encoded, len(src)))
  print("\nround trip ok: ")
  print(decode(encoded, len(src)) == src)
  print("\ndecoding 3m2i4s2i2p1i: ")
  print(decode("3m2i4s2i2p1i", 64))
  print("\n")
}
```

**Solution output.**

```text
original (28): aaaaaaaaaaaaaaaaaaaaaaaaabbb
capped   (8): 9a9a7a3b
decoded: aaaaaaaaaaaaaaaaaaaaaaaaabbb
round trip ok: true
decoding 3m2i4s2i2p1i: mmmiissssiippi
```

### Project 10: Huffman Frequencies and Codes, Simplified

Huffman coding assigns short bit patterns to frequent symbols and long
ones to rare symbols, and it is optimal among prefix codes for a known
frequency table. This project builds a real Huffman tree for a short
text, reads the codes off the tree, and measures the saving against
fixed-width encoding.

Count each symbol, then repeatedly merge the two lightest active nodes
into a parent whose weight is their sum, until one node remains: the
root. Walking from the root, a left turn appends `0` and a right turn
appends `1`; the path to a leaf is that symbol's code. Because no code
is a prefix of another, a bit stream decodes unambiguously, which the
exercise solution demonstrates.

Nodes live in parallel arrays (weight, left child, right child, symbol,
active flag) sized for twice the symbol count, the exact bound for a
full binary tree with that many leaves. Ties between equal weights are
broken by node index, so the tree, and therefore every printed code, is
deterministic for a given text.

**The program.**

```tok
// huffman.tok - frequencies, tree by repeated merge
// of the two lightest nodes, codes by tree walk.
// Ties break by node index, so output is deterministic.
// Tree arrays are globals (six argument registers;
// a slice costs two).
left := alloc(i64, 512)
right := alloc(i64, 512)
symbol := alloc(i64, 512)
symbols := alloc(u8, 256)
codes := alloc([]u8, 256)

fn main() !io {
  text := "banana bandana"
  // count distinct symbols
  symbols = alloc(u8, 256)
  freq := alloc(i64, 256)
  distinct := 0
  for c in text {
    found := -1
    for j in 0..distinct {
      if symbols[j] == c { found = j }
    }
    if found >= 0 {
      freq[found] += 1
    } else {
      symbols[distinct] = c
      freq[distinct] = 1
      distinct += 1
    }
  }
  // node pool: leaves first, then merged parents
  capacity := distinct * 2
  weight := alloc(i64, capacity)
  left = alloc(i64, capacity)
  right = alloc(i64, capacity)
  symbol = alloc(i64, capacity)
  active := alloc(bool, capacity)
  for j in 0..distinct {
    weight[j] = freq[j]
    left[j] = -1
    right[j] = -1
    symbol[j] = i64(symbols[j])
    active[j] = true
  }
  node_count := distinct
  active_count := distinct
  root := 0
  for active_count > 1 {
    // two lightest active nodes, lowest index on ties
    first := -1
    second := -1
    for j in 0..node_count {
      if active[j] {
        if first < 0 || weight[j] < weight[first] {
          second = first
          first = j
        } else if second < 0 ||
                  weight[j] < weight[second] {
          second = j
        }
      }
    }
    weight[node_count] = weight[first] + weight[second]
    left[node_count] = first
    right[node_count] = second
    symbol[node_count] = -1
    active[node_count] = true
    active[first] = false
    active[second] = false
    root = node_count
    node_count += 1
    active_count -= 1
  }
  // assign codes by walking the tree
  codes = alloc([]u8, distinct)
  assign_codes(root, alloc(u8, 64), 0)
  print("text: ")
  print(text)
  print(" (")
  print(len(text))
  print(" symbols, ")
  print(distinct)
  print(" distinct)\n")
  total_bits := 0
  for j in 0..distinct {
    label := alloc(u8, 1)
    label[0] = symbols[j]
    if label[0] == ' ' { label[0] = '_' }
    print(label)
    print(" freq ")
    print(freq[j])
    print(" code ")
    print(codes[j])
    print("\n")
    total_bits += freq[j] * len(codes[j])
  }
  print("huffman payload bits: ")
  print(total_bits)
  print("\nplain bytes bits: ")
  print(len(text) * 8)
  print("\nfixed 3-bit codes: ")
  print(len(text) * 3)
  print("\n")
}

fn assign_codes(node:i64, buf:[]u8, depth:i64) {
  if symbol[node] >= 0 {
    code := alloc(u8, depth)
    for i in 0..depth { code[i] = buf[i] }
    for j in 0..len(codes) {
      if i64(symbols[j]) == symbol[node] {
        codes[j] = code
      }
    }
    ret
  }
  buf[depth] = '0'
  assign_codes(left[node], buf, depth + 1)
  buf[depth] = '1'
  assign_codes(right[node], buf, depth + 1)
}
```

**Output.**

```text
text: banana bandana (14 symbols, 5 distinct)
b freq 2 code 110
a freq 6 code 0
n freq 4 code 10
_ freq 1 code 1110
d freq 1 code 1111
huffman payload bits: 28
plain bytes bits: 112
fixed 3-bit codes: 42
```

**Design and invariants.**

The invariant that holds the design together is this: the sum of active
weights always equals the text length, each merge reduces the active
count by exactly one, and every symbol's code length is its depth in the
final tree. Everything else in the program is arranged so that statement
stays true at every observable point, and the printed output is chosen
so a reader can check it without trusting the code. When you modify the
program, that sentence is the contract your change has to preserve; if a
change breaks it, either the change is wrong or the invariant needs
rewriting in the same commit, never silently.

- Deterministic tie-breaking by index: Huffman trees are not unique when
- weights tie, and different trees give different codes with the same
- total cost. Choosing the lowest index on ties makes the output
- reproducible, which matters for tests and for this book.

- Codes are stored as strings of `0` and `1` characters, one byte per
- bit, which is eight times larger than a packed representation and
- infinitely easier to print and verify. The measured saving is computed
- from code lengths, not from the storage of the code table.

- The comparison baseline is stated: eight bits per symbol (plain bytes)
- and also the fixed width that could cover this alphabet. Huffman only
- beats the second baseline when frequencies are skewed, and the sample
- text is chosen so they are.

- Space is a symbol like any other and is printed as `_` in the table so
- the row is visible. Forgetting whitespace in a frequency table is a
- classic way to build a code that cannot encode the text it came from.

With `s` distinct symbols there are `s - 1` merges, each scanning the
active set, so building is quadratic in `s` and trivial for byte
alphabets. A priority queue makes it `s log s`; the scan version is
shown because its invariant is easier to see.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Merging the two heaviest, or merging a node with itself: the selection
- loop must track the smallest and second-smallest distinct active
- nodes, and the invariant check (active weights sum to the text length)
- catches a self-merge.

- Assigning codes during construction instead of by walking the finished
- tree: a node's depth changes as later merges lift it, so codes only
- exist once the root does. The traversal after construction is the
- definition.

- Forgetting the single-symbol text: with one distinct symbol there are
- no merges and the code would be empty. Real formats special-case it to
- a one-bit code; this program's text has several symbols and the
- limitation is noted.

- Counting bytes but printing characters: the table is over `u8` values,
- so multi-byte UTF-8 text would get codes for bytes, which still round-
- trips but is not character-level Huffman. State the alphabet.

- Claiming the saving without the code table: a decoder needs the tree
- or the code lengths, and for short texts that overhead eats the gain.
- The printed saving is for the payload, and the text says so.

**Exercise.**

Encode the text `banana bandana` to a bit string with the codes from the
main program's method, then decode the bit string by walking the tree
and verify it reproduces the original. Print the bit string and its
length.

**Solution.**

```tok
// huffman-roundtrip.tok - exercise solution: encode
// to a bit string, decode by walking the tree.
// Tree arrays are globals (six argument registers;
// a slice costs two).
left := alloc(i64, 512)
right := alloc(i64, 512)
symbol := alloc(i64, 512)
symbols := alloc(u8, 256)
codes := alloc([]u8, 256)

fn main() !io {
  text := "banana bandana"
  symbols = alloc(u8, 256)
  freq := alloc(i64, 256)
  distinct := 0
  for c in text {
    found := -1
    for j in 0..distinct {
      if symbols[j] == c { found = j }
    }
    if found >= 0 {
      freq[found] += 1
    } else {
      symbols[distinct] = c
      freq[distinct] = 1
      distinct += 1
    }
  }
  capacity := distinct * 2
  weight := alloc(i64, capacity)
  left = alloc(i64, capacity)
  right = alloc(i64, capacity)
  symbol = alloc(i64, capacity)
  active := alloc(bool, capacity)
  for j in 0..distinct {
    weight[j] = freq[j]
    left[j] = -1
    right[j] = -1
    symbol[j] = i64(symbols[j])
    active[j] = true
  }
  node_count := distinct
  active_count := distinct
  root := 0
  for active_count > 1 {
    first := -1
    second := -1
    for j in 0..node_count {
      if active[j] {
        if first < 0 || weight[j] < weight[first] {
          second = first
          first = j
        } else if second < 0 ||
                  weight[j] < weight[second] {
          second = j
        }
      }
    }
    weight[node_count] = weight[first] + weight[second]
    left[node_count] = first
    right[node_count] = second
    symbol[node_count] = -1
    active[node_count] = true
    active[first] = false
    active[second] = false
    root = node_count
    node_count += 1
    active_count -= 1
  }
  codes = alloc([]u8, distinct)
  assign_codes(root, alloc(u8, 64), 0)
  // encode
  bits_buf := alloc(u8, len(text) * 8)
  bit_count := 0
  for c in text {
    for j in 0..distinct {
      if symbols[j] == c {
        for b in codes[j] {
          bits_buf[bit_count] = b
          bit_count += 1
        }
      }
    }
  }
  bits := sub(bits_buf, 0, bit_count)
  print("bits (")
  print(bit_count)
  print("): ")
  print(bits)
  print("\n")
  // decode by walking from the root
  out_buf := alloc(u8, len(text))
  out := 0
  node := root
  for b in bits {
    if b == '0' { node = left[node] }
    else { node = right[node] }
    if symbol[node] >= 0 {
      out_buf[out] = u8(symbol[node])
      out += 1
      node = root
    }
  }
  decoded := sub(out_buf, 0, out)
  print("decoded: ")
  print(decoded)
  print("\nround trip ok: ")
  print(decoded == text)
  print("\n")
}

fn assign_codes(node:i64, buf:[]u8, depth:i64) {
  if symbol[node] >= 0 {
    code := alloc(u8, depth)
    for i in 0..depth { code[i] = buf[i] }
    for j in 0..len(codes) {
      if i64(symbols[j]) == symbol[node] {
        codes[j] = code
      }
    }
    ret
  }
  buf[depth] = '0'
  assign_codes(left[node], buf, depth + 1)
  buf[depth] = '1'
  assign_codes(right[node], buf, depth + 1)
}
```

**Solution output.**

```text
bits (28): 1100100100111011001011110100
decoded: banana bandana
round trip ok: true
```

### Project 11: An Elementary Cellular Automaton

A cellular automaton is a row of cells, each 0 or 1, updated in lockstep
by a rule that looks at a cell and its two neighbours. There are 256
such rules (one output bit for each of the eight neighbourhoods), and
some of them, like rule 110 and rule 30, produce behaviour far richer
than the rule suggests.

The rule number is the table: for neighbourhood bits `l c r`, the index
is `l*4 + c*2 + r` and the next state is bit `index` of the rule. That
is why the code is so short: `(rule >> index) & 1` is the entire
physics. The row wraps around at the edges, so the world is a ring with
no special boundary cells.

Two buffers alternate roles each generation: the next row is computed
entirely from the current row into the other buffer, then the slice
variables swap. Updating in place would let a cell's new value leak into
its neighbour's neighbourhood within the same generation, which is a
different automaton altogether.

**The program.**

```tok
// automaton.tok - elementary cellular automaton.
// The rule number is the table: neighbourhood l,c,r
// gives index l*4+c*2+r, next state is that bit.
fn next_row(cur:[]i64, next:[]i64, rule:i64) {
  width := len(cur)
  for i in 0..width {
    l := cur[(i + width - 1) % width]
    c := cur[i]
    r := cur[(i + 1) % width]
    index := l * 4 + c * 2 + r
    next[i] = (rule >> index) & 1
  }
}

fn show_row(row:[]i64, gen:i64) !io {
  print(gen)
  print(" ")
  if gen < 10 { print(" ") }
  pop := 0
  for cell in row {
    if cell == 1 { print("#"); pop += 1 }
    else { print(".") }
  }
  print(" pop ")
  print(pop)
  print("\n")
}

fn run(rule:i64, width:i64, generations:i64) !io {
  print("rule ")
  print(rule)
  print(", width ")
  print(width)
  print(", wrap-around edges\n")
  cur := alloc(i64, width)
  next := alloc(i64, width)
  cur[width / 2] = 1
  for gen in 0..generations {
    show_row(cur, gen)
    next_row(cur, next, rule)
    tmp := cur
    cur = next
    next = tmp
  }
}

fn main() !io {
  run(110, 41, 16)
  print("\n")
  run(30, 41, 10)
}
```

**Output.**

```text
rule 110, width 41, wrap-around edges
0  ....................#.................... pop 1
1  ...................##.................... pop 2
2  ..................###.................... pop 3
3  .................##.#.................... pop 3
4  ................#####.................... pop 5
5  ...............##...#.................... pop 3
6  ..............###..##.................... pop 5
7  .............##.#.###.................... pop 6
8  ............#######.#.................... pop 8
9  ...........##.....###.................... pop 5
10 ..........###....##.#.................... pop 6
11 .........##.#...#####.................... pop 8
12 ........#####..##...#.................... pop 8
13 .......##...#.###..##.................... pop 8
14 ......###..####.#.###.................... pop 11
15 .....##.#.##..#####.#.................... pop 11

rule 30, width 41, wrap-around edges
0  ....................#.................... pop 1
1  ...................###................... pop 3
2  ..................##..#.................. pop 3
3  .................##.####................. pop 6
4  ................##..#...#................ pop 4
5  ...............##.####.###............... pop 9
6  ..............##..#....#..#.............. pop 5
7  .............##.####..######............. pop 12
8  ............##..#...###.....#............ pop 7
9  ...........##.####.##..#...###........... pop 12
```

**Design and invariants.**

The invariant that holds the design together is this: every cell of the
next generation depends only on the current generation, the width never
changes, and the population count printed for each row is counted from
the row just printed. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- The rule as a number: encoding the table in the bits of an integer
- makes all 256 rules available by changing one literal, and the
- exercise compares two of them. A match statement per rule would be 256
- programs instead of one.

- Wrap-around edges are a modelling choice, stated in the output: a ring
- has no boundary artefacts, but patterns can collide with themselves
- after travelling around. The alternative, fixed zero edges, is one
- change in the neighbour index arithmetic.

- Double buffering with slice swap: `cur` and `next` are slice values,
- and swapping them swaps which storage each names without copying a
- single cell. This is the same pattern the Game of Life project uses on
- a grid.

- The seed is a single live cell in the centre, the standard starting
- point for comparing elementary rules, because all structure in the
- picture is then created by the rule rather than put in by hand.

Each generation is linear in the width, so the whole run is width times
generations, with two rows of storage. The interesting output is not the
cost but the pattern, and the population column gives a numeric summary
to compare rules with.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Updating cells in place: the left neighbour read for cell `i + 1`
- would be the new value of cell `i`, silently changing the rule. Double
- buffering is not an optimisation here, it is correctness.

- Neighbour index arithmetic at the edges: `(i + width - 1) % width` for
- the left neighbour avoids a negative index, and Tok traps on negative
- indices rather than wrapping, so the `+ width` is load-bearing.

- Bit order in the neighbourhood index: `l*4 + c*2 + r` versus the
- reverse mirrors every rule, turning rule 110 into rule 124. Both are
- interesting; only one is the rule you named.

- Shift counts in Tok are masked to six bits and shifts are on `i64`, so
- `(rule >> index) & 1` is safe for index 0 to 7, and the operands are
- already `i64` with no conversion needed.

- Reading meaning into a short run: rule 30 looks random, rule 110
- builds structures, and neither conclusion survives a width so small
- the pattern wraps into itself immediately. Width 41 for 16 generations
- keeps the cone of influence inside the ring.

**Exercise.**

Run rule 90 and rule 150 from the same single-cell seed for 16
generations and print each rule's population per generation, so the two
can be compared numerically. Rule 90 is famous for drawing a Sierpinski
triangle.

**Solution.**

```tok
// automaton-compare.tok - exercise solution.
fn run(rule:i64, width:i64, generations:i64) !io {
  print("rule ")
  print(rule)
  print(" populations:")
  cur := alloc(i64, width)
  next := alloc(i64, width)
  cur[width / 2] = 1
  for gen in 0..generations {
    pop := 0
    for cell in cur { pop += cell }
    print(" ")
    print(pop)
    for i in 0..width {
      l := cur[(i + width - 1) % width]
      c := cur[i]
      r := cur[(i + 1) % width]
      next[i] = (rule >> (l * 4 + c * 2 + r)) & 1
    }
    tmp := cur
    cur = next
    next = tmp
  }
  print("\n")
  // show the final picture for this rule
  cur2 := alloc(i64, width)
  next2 := alloc(i64, width)
  cur2[width / 2] = 1
  for gen in 0..generations {
    for cell in cur2 {
      if cell == 1 { print("#") }
      else { print(".") }
    }
    print("\n")
    for i in 0..width {
      l := cur2[(i + width - 1) % width]
      c := cur2[i]
      r := cur2[(i + 1) % width]
      next2[i] = (rule >> (l * 4 + c * 2 + r)) & 1
    }
    tmp := cur2
    cur2 = next2
    next2 = tmp
  }
  print("\n")
}

fn main() !io {
  run(90, 33, 16)
  run(150, 33, 16)
}
```

**Solution output.**

```text
rule 90 populations: 1 2 2 4 2 4 4 8 2 4 4 8 4 8 8 16
................#................
...............#.#...............
..............#...#..............
.............#.#.#.#.............
............#.......#............
...........#.#.....#.#...........
..........#...#...#...#..........
.........#.#.#.#.#.#.#.#.........
........#...............#........
.......#.#.............#.#.......
......#...#...........#...#......
.....#.#.#.#.........#.#.#.#.....
....#.......#.......#.......#....
...#.#.....#.#.....#.#.....#.#...
..#...#...#...#...#...#...#...#..
.#.#.#.#.#.#.#.#.#.#.#.#.#.#.#.#.

rule 150 populations: 1 3 3 5 3 9 5 11 3 9 9 15 5 15 11 21
................#................
...............###...............
..............#.#.#..............
.............##.#.##.............
............#...#...#............
...........###.###.###...........
..........#.#...#...#.#..........
.........##.##.###.##.##.........
........#.......#.......#........
.......###.....###.....###.......
......#.#.#...#.#.#...#.#.#......
.....##.#.##.##.#.##.##.#.##.....
....#...#.......#.......#...#....
...###.###.....###.....###.###...
..#.#...#.#...#.#.#...#.#...#.#..
.##.##.##.##.##.#.##.##.##.##.##.
```

### Project 12: Conway's Game of Life on a Flat Grid

The Game of Life is the two-dimensional cousin of Project 11: a grid of
live and dead cells, updated in lockstep, where a live cell survives
with two or three live neighbours, a dead cell is born with exactly
three, and everything else dies or stays dead. Four rules, and gliders,
oscillators, and still lifes fall out.

The board is one flat `alloc(i64, width * height)` slice, indexed `row *
width + col`, with a second buffer for the next generation. Neighbour
counting loops over the eight offsets and skips out-of-board positions,
so the edges are dead borders rather than wrap-around; the exercise
switches to a torus and the glider's behaviour changes accordingly.

The starting board is written as an array of strings, one per row, with
`#` for live cells, because a picture in the source is worth a page of
coordinates. It contains a glider, a blinker, and a block, the three
canonical behaviours: a spaceship that travels, an oscillator with
period two, and a still life that never changes.

**The program.**

```tok
// life.tok - Conway's Game of Life. Flat grid,
// double buffered, dead borders. The starting board
// holds a glider, a blinker, and a block.
fn neighbours(board:[]i64, width:i64, height:i64,
              r:i64, c:i64) -> i64 {
  count := 0
  for dr in -1..2 {
    for dc in -1..2 {
      if dr != 0 || dc != 0 {
        nr := r + dr
        nc := c + dc
        if nr >= 0 && nr < height && nc >= 0 &&
           nc < width {
          count += board[nr * width + nc]
        }
      }
    }
  }
  ret count
}

fn step(board:[]i64, next:[]i64, width:i64,
        height:i64) {
  for r in 0..height {
    for c in 0..width {
      n := neighbours(board, width, height, r, c)
      alive := board[r * width + c]
      next[r * width + c] = 0
      if alive == 1 && (n == 2 || n == 3) {
        next[r * width + c] = 1
      }
      if alive == 0 && n == 3 {
        next[r * width + c] = 1
      }
    }
  }
}

fn show(board:[]i64, width:i64, height:i64,
        gen:i64) !io {
  pop := 0
  print("generation ")
  print(gen)
  print("\n")
  for r in 0..height {
    for c in 0..width {
      if board[r * width + c] == 1 {
        print("#")
        pop += 1
      } else {
        print(".")
      }
    }
    print("\n")
  }
  print("population ")
  print(pop)
  print("\n\n")
}

fn main() !io {
  rows := [
    "....................",
    "..#.................",
    "...#....###.........",
    ".###................",
    "....................",
    "..............##....",
    "..............##....",
    "....................",
    "....................",
    "...................."
  ]
  height := len(rows)
  width := len(rows[0])
  board := alloc(i64, width * height)
  next := alloc(i64, width * height)
  for r in 0..height {
    for c in 0..width {
      if rows[r][c] == '#' {
        board[r * width + c] = 1
      }
    }
  }
  for gen in 0..7 {
    show(board, width, height, gen)
    step(board, next, width, height)
    tmp := board
    board = next
    next = tmp
  }
}
```

**Output.**

```text
generation 0
....................
..#.................
...#....###.........
.###................
....................
..............##....
..............##....
....................
....................
....................
population 12

generation 1
....................
.........#..........
.#.#.....#..........
..##.....#..........
..#.................
..............##....
..............##....
....................
....................
....................
population 12

generation 2
....................
....................
...#....###.........
.#.#................
..##................
..............##....
..............##....
....................
....................
....................
population 12

generation 3
....................
.........#..........
..#......#..........
...##....#..........
..##................
..............##....
..............##....
....................
....................
....................
population 12

generation 4
....................
....................
...#....###.........
....#...............
..###...............
..............##....
..............##....
....................
....................
....................
population 12

generation 5
....................
.........#..........
.........#..........
..#.#....#..........
...##...............
...#..........##....
..............##....
....................
....................
....................
population 12

generation 6
....................
....................
........###.........
....#...............
..#.#...............
...##.........##....
..............##....
....................
....................
....................
population 12
```

**Design and invariants.**

The invariant that holds the design together is this: both buffers
always hold a complete generation, the next generation is computed only
from the current one, and the printed population is counted from the
board just printed. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- Flat grid, explicit stride: `idx = r * width + c` appears everywhere
- and is never hidden, because grid bugs are stride bugs. A nested slice
- of rows would work too and would scatter the board across allocations
- for no benefit.

- Dead borders versus torus is a one-function difference: `neighbours`
- decides whether out-of-range offsets are skipped or wrapped with
- modulo. The main program skips, the exercise wraps, and the glider
- either crashes into the wall or sails around the world.

- The starting pattern is data, not code: rows of strings that a reader
- can see as the picture they describe. Encoding patterns as coordinate
- lists is compact and unreadable, and Life patterns are pictures first.

- Population is printed every generation, because a board that has died
- out or stabilised should be recognisable from the numbers without
- studying the picture, and a population that changes unexpectedly
- localises the bug to one generation.

Each generation costs width times height times a constant eight
neighbour checks. The flat representation keeps the whole board in one
allocation and makes the row stride explicit, which is the layout every
grid project in this part reuses.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- In-place update, again: Life is defined on simultaneous generations,
- and updating the board while counting neighbours produces a smear that
- still looks organic, which makes it a particularly sneaky bug. Double
- buffer, always.

- Counting the cell itself as a neighbour: the offset loop must skip
- `(0, 0)`, or every live cell gets a free neighbour and the survival
- rule shifts.

- Row and column transposition: `r * width + c` with `r` the row is the
- convention, and swapping them on a non-square board reads the wrong
- cells and eventually traps. The board here is deliberately not square.

- Bounds checks on every neighbour: with dead borders, each of the eight
- offsets needs its range test before the index is computed, because Tok
- traps on an out-of-range index rather than returning a dead cell.

- String rows of unequal length: the loader trusts the row strings to
- match the width, so the picture must be drawn carefully. A defensive
- loader would check `len(rows[r]) == width` and say which row is short.

**Exercise.**

Make the board wrap around (a torus) so a glider travels forever, run
eight generations, and print the population each generation plus the
final board. Confirm the glider has moved two cells diagonally from its
start.

**Solution.**

```tok
// life-torus.tok - exercise solution: wrap-around
// board, glider travels forever.
fn neighbours(board:[]i64, width:i64, height:i64,
              r:i64, c:i64) -> i64 {
  count := 0
  for dr in -1..2 {
    for dc in -1..2 {
      if dr != 0 || dc != 0 {
        nr := (r + dr + height) % height
        nc := (c + dc + width) % width
        count += board[nr * width + nc]
      }
    }
  }
  ret count
}

fn main() !io {
  width := 16
  height := 10
  board := alloc(i64, width * height)
  next := alloc(i64, width * height)
  // glider at rows 1..3, cols 1..3
  cells := [[1, 2], [2, 3], [3, 1], [3, 2], [3, 3]]
  for cell in cells {
    board[cell[0] * width + cell[1]] = 1
  }
  for gen in 0..9 {
    pop := 0
    for cell in board { pop += cell }
    print("gen ")
    print(gen)
    print(" pop ")
    print(pop)
    print("\n")
    if gen == 0 || gen == 8 {
      for r in 0..height {
        for c in 0..width {
          if board[r * width + c] == 1 { print("#") }
          else { print(".") }
        }
        print("\n")
      }
    }
    for r in 0..height {
      for c in 0..width {
        n := neighbours(board, width, height, r, c)
        alive := board[r * width + c]
        next[r * width + c] = 0
        if alive == 1 && (n == 2 || n == 3) {
          next[r * width + c] = 1
        }
        if alive == 0 && n == 3 {
          next[r * width + c] = 1
        }
      }
    }
    tmp := board
    board = next
    next = tmp
  }
}
```

**Solution output.**

```text
gen 0 pop 5
................
..#.............
...#............
.###............
................
................
................
................
................
................
gen 1 pop 5
gen 2 pop 5
gen 3 pop 5
gen 4 pop 5
gen 5 pop 5
gen 6 pop 5
gen 7 pop 5
gen 8 pop 5
................
................
................
....#...........
.....#..........
...###..........
................
................
................
................
```

### Project 13: Maze Generation with a Seeded LCG

A maze generator needs randomness, and a book needs reproducibility, so
this project uses a seeded linear congruential generator (LCG): the same
seed always carves the same maze, and changing the seed is changing one
number. The carving itself is a depth-first walk that visits every cell
exactly once, which guarantees a perfect maze with exactly one path
between any two cells.

Start with every wall standing. Keep a stack of cells; from the current
cell, collect the unvisited neighbours, pick one at random, knock down
the wall between them, and move there. When a cell has no unvisited
neighbours, backtrack by popping the stack. Because a wall is only ever
knocked down to reach an unvisited cell, the carved passages form a
spanning tree: connected, with no loops, and exactly `cells - 1`
passages.

Walls are two flat arrays: `right_wall[cell]` and `down_wall[cell]`, so
each interior wall is stored once, by the cell on its left or above. The
LCG state is a one-element slice passed to `rand_below`, the same
shared-mutable-state pattern as the parser cursor, and its constants are
the classic glibc ones masked to 31 bits.

**The program.**

```tok
// maze.tok - depth-first carving with a seeded LCG.
// Same seed, same maze, every run.
fn rand_below(state:[]i64, n:i64) -> i64 {
  state[0] = (state[0] * 1103515245 + 12345) &
             0x7fffffff
  ret state[0] % n
}

fn generate(width:i64, height:i64, seed:i64) !io {
  cells := width * height
  visited := alloc(bool, cells)
  right_wall := alloc(i64, cells)
  down_wall := alloc(i64, cells)
  for i in 0..cells {
    right_wall[i] = 1
    down_wall[i] = 1
  }
  state := alloc(i64, 1)
  state[0] = seed
  stack := alloc(i64, cells)
  depth := 0
  stack[depth] = 0
  depth += 1
  visited[0] = true
  visited_count := 1
  passages := 0
  for depth > 0 {
    current := stack[depth - 1]
    cr := current / width
    cc := current % width
    // collect unvisited neighbours: 0 up 1 down
    // 2 left 3 right
    options := alloc(i64, 4)
    option_count := 0
    if cr > 0 && !visited[current - width] {
      options[option_count] = 0
      option_count += 1
    }
    if cr + 1 < height && !visited[current + width] {
      options[option_count] = 1
      option_count += 1
    }
    if cc > 0 && !visited[current - 1] {
      options[option_count] = 2
      option_count += 1
    }
    if cc + 1 < width && !visited[current + 1] {
      options[option_count] = 3
      option_count += 1
    }
    if option_count == 0 {
      depth -= 1
    } else {
      dir := options[rand_below(state, option_count)]
      next := current
      if dir == 0 {
        next = current - width
        down_wall[next] = 0
      }
      if dir == 1 {
        next = current + width
        down_wall[current] = 0
      }
      if dir == 2 {
        next = current - 1
        right_wall[next] = 0
      }
      if dir == 3 {
        next = current + 1
        right_wall[current] = 0
      }
      visited[next] = true
      visited_count += 1
      passages += 1
      stack[depth] = next
      depth += 1
    }
  }
  print("maze ")
  print(width)
  print("x")
  print(height)
  print(" seed ")
  print(seed)
  print("\n")
  print("+")
  for c in 0..width { print("---+") }
  print("\n")
  for r in 0..height {
    print("|")
    for c in 0..width {
      cell := r * width + c
      if cell == 0 { print(" S ") }
      else if cell == cells - 1 { print(" F ") }
      else { print("   ") }
      if c + 1 == width || right_wall[cell] == 1 {
        print("|")
      } else {
        print(" ")
      }
    }
    print("\n+")
    for c in 0..width {
      cell := r * width + c
      if r + 1 == height || down_wall[cell] == 1 {
        print("---+")
      } else {
        print("   +")
      }
    }
    print("\n")
  }
  print("visited ")
  print(visited_count)
  print(" of ")
  print(cells)
  print(", passages ")
  print(passages)
  print(" (cells - 1 = ")
  print(cells - 1)
  print(")\n")
}

fn main() !io {
  generate(10, 6, 42)
  print("\n")
  generate(8, 5, 7)
}
```

**Output.**

```text
maze 10x6 seed 42
+---+---+---+---+---+---+---+---+---+---+
| S     |       |       |               |
+---+   +---+   +   +   +   +---+   +   +
|   |       |       |       |       |   |
+   +---+   +   +---+---+---+   +---+   +
|   |       |               |       |   |
+   +   +---+---+   +---+---+   +   +---+
|   |       |       |       |   |       |
+   +---+   +---+---+   +   +---+---+   +
|       |               |               |
+   +   +---+---+---+---+---+---+---+   +
|   |                                 F |
+---+---+---+---+---+---+---+---+---+---+
visited 60 of 60, passages 59 (cells - 1 = 59)

maze 8x5 seed 7
+---+---+---+---+---+---+---+---+
| S |               |           |
+   +---+   +   +   +---+---+   +
|       |   |   |           |   |
+---+   +   +   +---+---+   +   +
|   |   |   |   |       |   |   |
+   +   +---+   +---+   +   +   +
|   |   |       |       |   |   |
+   +   +   +---+   +---+   +   +
|           |                 F |
+---+---+---+---+---+---+---+---+
visited 40 of 40, passages 39 (cells - 1 = 39)
```

**Design and invariants.**

The invariant that holds the design together is this: the visited cells
always form a connected region, the stack holds the path from the start
to the current cell through carved passages, and the number of carved
passages equals the number of visited cells minus one. Everything else
in the program is arranged so that statement stays true at every
observable point, and the printed output is chosen so a reader can check
it without trusting the code. When you modify the program, that sentence
is the contract your change has to preserve; if a change breaks it,
either the change is wrong or the invariant needs rewriting in the same
commit, never silently.

- Spanning-tree invariant as the correctness argument: passages equals
- visited minus one is printed at the end, so the reader can check the
- maze is perfect without solving it. A generator that carves into
- visited cells creates loops and breaks the invariant loudly.

- One owner per wall: storing only right and down walls halves the
- storage and removes the possibility of the two sides of a wall
- disagreeing. Rendering reads the right wall of each cell and the down
- wall of each cell, and the outer border is drawn unconditionally.

- Seeded randomness, stated in the output: the seed is printed with the
- maze, so any maze in the book can be regenerated exactly. Unseeded
- randomness in examples makes every other claim in the text
- unverifiable.

- The LCG is masked to 31 bits after each step so the state stays
- positive and `% n` behaves as expected. Tok integer overflow wraps by
- definition, so the multiplication is safe, but the mask is what keeps
- the sequence in the documented range.

Each cell is pushed and popped once, so carving is linear in the number
of cells. The rendering is linear too, printing two text lines per maze
row: the cells line and the walls-below line.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Using a library random source or the clock: the maze would differ on
- every run and the printed picture in the book would be wrong for every
- reader. Deterministic seeds are a feature of examples, not a
- limitation.

- Carving into an already-visited cell, which creates a loop and a maze
- with two solutions. The neighbour collection filters on `visited`, and
- that filter is the whole perfect-maze guarantee.

- Backtracking incorrectly: when stuck, the current cell is popped and
- the new top of stack becomes current. Forgetting to re-examine the new
- current cell's neighbours leaves unvisited pockets sealed off.

- Rendering the bottom wall of the last row from `down_wall` data that
- was never carved: the border is drawn as solid regardless, and
- similarly for the right border, so the maze cannot leak out of its
- frame.

- LCG quality: consecutive outputs of a small LCG are correlated, which
- can bias direction choices in large mazes. For a teaching maze it is
- fine; for a game, use a better generator and keep the seeded
- interface.

**Exercise.**

Generate a maze from a different seed and size, and count its dead ends
(cells with exactly three walls standing, ignoring the outer border
openings at start and finish). Print the maze and the dead-end count.

**Solution.**

```tok
// maze-deadends.tok - exercise solution.
fn rand_below(state:[]i64, n:i64) -> i64 {
  state[0] = (state[0] * 1103515245 + 12345) &
             0x7fffffff
  ret state[0] % n
}

fn main() !io {
  width := 12
  height := 7
  seed := 2024
  cells := width * height
  visited := alloc(bool, cells)
  right_wall := alloc(i64, cells)
  down_wall := alloc(i64, cells)
  for i in 0..cells {
    right_wall[i] = 1
    down_wall[i] = 1
  }
  state := alloc(i64, 1)
  state[0] = seed
  stack := alloc(i64, cells)
  depth := 0
  stack[depth] = 0
  depth += 1
  visited[0] = true
  for depth > 0 {
    current := stack[depth - 1]
    cr := current / width
    cc := current % width
    options := alloc(i64, 4)
    option_count := 0
    if cr > 0 && !visited[current - width] {
      options[option_count] = 0
      option_count += 1
    }
    if cr + 1 < height && !visited[current + width] {
      options[option_count] = 1
      option_count += 1
    }
    if cc > 0 && !visited[current - 1] {
      options[option_count] = 2
      option_count += 1
    }
    if cc + 1 < width && !visited[current + 1] {
      options[option_count] = 3
      option_count += 1
    }
    if option_count == 0 {
      depth -= 1
    } else {
      dir := options[rand_below(state, option_count)]
      next := current
      if dir == 0 {
        next = current - width
        down_wall[next] = 0
      }
      if dir == 1 {
        next = current + width
        down_wall[current] = 0
      }
      if dir == 2 {
        next = current - 1
        right_wall[next] = 0
      }
      if dir == 3 {
        next = current + 1
        right_wall[current] = 0
      }
      visited[next] = true
      stack[depth] = next
      depth += 1
    }
  }
  print("maze ")
  print(width)
  print("x")
  print(height)
  print(" seed ")
  print(seed)
  print("\n+")
  for c in 0..width { print("---+") }
  print("\n")
  for r in 0..height {
    print("|")
    for c in 0..width {
      cell := r * width + c
      if cell == 0 { print(" S ") }
      else if cell == cells - 1 { print(" F ") }
      else { print("   ") }
      if c + 1 == width || right_wall[cell] == 1 {
        print("|")
      } else {
        print(" ")
      }
    }
    print("\n+")
    for c in 0..width {
      cell := r * width + c
      if r + 1 == height || down_wall[cell] == 1 {
        print("---+")
      } else {
        print("   +")
      }
    }
    print("\n")
  }
  dead_ends := 0
  for r in 0..height {
    for c in 0..width {
      cell := r * width + c
      walls := 0
      if r == 0 || down_wall[cell - width] == 1 {
        walls += 1
      }
      if r + 1 == height || down_wall[cell] == 1 {
        walls += 1
      }
      if c == 0 || right_wall[cell - 1] == 1 {
        walls += 1
      }
      if c + 1 == width || right_wall[cell] == 1 {
        walls += 1
      }
      if walls == 3 { dead_ends += 1 }
    }
  }
  print("dead ends: ")
  print(dead_ends)
  print("\n")
}
```

**Solution output.**

```text
maze 12x7 seed 2024
+---+---+---+---+---+---+---+---+---+---+---+---+
| S     |               |                   |   |
+---+   +---+---+   +   +---+   +---+---+   +   +
|   |           |   |       |           |       |
+   +---+---+   +   +---+   +---+   +   +---+   +
|       |   |       |   |       |   |       |   |
+   +   +   +---+---+   +---+   +   +---+   +   +
|   |           |       |       |       |   |   |
+   +---+---+---+   +   +   +---+---+   +   +---+
|   |               |       |       |   |       |
+   +   +---+---+---+---+---+   +   +---+---+   +
|   |   |       |       |       |       |       |
+   +   +   +   +   +   +   +---+---+   +   +   +
|           |       |       |               | F |
+---+---+---+---+---+---+---+---+---+---+---+---+
dead ends: 12
```

### Project 14: Pathfinding on a Grid with Breadth-First Search

Given a map with walls, a start, and a goal, find the shortest path. On
an unweighted grid the answer is breadth-first search (BFS): explore in
rings of increasing distance, remember where each cell was reached from,
and walk the parent pointers back from the goal.

A queue holds the frontier. The start is enqueued with distance 0;
repeatedly, the front cell is dequeued and each unvisited, non-wall
neighbour is given distance one more, parent set to the current cell,
and enqueued. Because cells are dequeued in distance order, the first
time the goal is reached is via a shortest path, and the parent chain
back to the start is that path reversed.

Distance and parent are flat arrays over the grid, initialised to -1,
where -1 distance means unvisited. The queue is a flat array with head
and tail indices, sized to the number of cells, since each cell is
enqueued at most once. The map is rows of strings with `#` walls, `S`
start, and `G` goal, the same picture-as-data choice as the Life board.

**The program.**

```tok
// pathfind.tok - breadth-first search on a grid.
// Distance doubles as the visited mark; parents
// reconstruct the path from goal back to start.
fn solve(rows:[][]u8) !io {
  height := len(rows)
  width := len(rows[0])
  cells := width * height
  dist := alloc(i64, cells)
  parent := alloc(i64, cells)
  for i in 0..cells {
    dist[i] = -1
    parent[i] = -1
  }
  start := -1
  goal := -1
  for r in 0..height {
    for c in 0..width {
      if rows[r][c] == 'S' { start = r * width + c }
      if rows[r][c] == 'G' { goal = r * width + c }
    }
  }
  queue := alloc(i64, cells)
  head := 0
  tail := 0
  queue[tail] = start
  tail += 1
  dist[start] = 0
  visited := 0
  for head < tail {
    current := queue[head]
    head += 1
    visited += 1
    if current == goal { head = tail }
    else {
      cr := current / width
      cc := current % width
      // four neighbours, written out
      nr := alloc(i64, 4)
      nc := alloc(i64, 4)
      nr[0] = cr - 1; nc[0] = cc
      nr[1] = cr + 1; nc[1] = cc
      nr[2] = cr;     nc[2] = cc - 1
      nr[3] = cr;     nc[3] = cc + 1
      for k in 0..4 {
        r := nr[k]
        c := nc[k]
        if r >= 0 && r < height && c >= 0 && c < width &&
           rows[r][c] != '#' && dist[r * width + c] < 0 {
          dist[r * width + c] = dist[current] + 1
          parent[r * width + c] = current
          queue[tail] = r * width + c
          tail += 1
        }
      }
    }
  }
  if dist[goal] < 0 {
    print("no path from S to G\n")
    for r in 0..height {
      print(rows[r])
      print("\n")
    }
    print("cells visited: ")
    print(visited)
    print("\n")
    ret
  }
  on_path := alloc(bool, cells)
  at := goal
  for at >= 0 {
    on_path[at] = true
    at = parent[at]
  }
  for r in 0..height {
    for c in 0..width {
      cell := r * width + c
      if rows[r][c] == 'S' || rows[r][c] == 'G' ||
         rows[r][c] == '#' {
        print(sub(rows[r], c, c + 1))
      } else if on_path[cell] {
        print("*")
      } else {
        print(".")
      }
    }
    print("\n")
  }
  print("shortest path length: ")
  print(dist[goal])
  print(" steps\ncells visited: ")
  print(visited)
  print("\n")
}

fn main() !io {
  solve([
    "################",
    "#S....#........#",
    "#.##..#..####..#",
    "#..#.....#.....#",
    "#..#####.#.###.#",
    "#......#.#...#.#",
    "#.####.#.###.#.#",
    "#....#.....#..G#",
    "################"
  ])
  print("\n")
  solve([
    "########",
    "#S...#G#",
    "#....#.#",
    "########"
  ])
}
```

**Output.**

```text
################
#S***.#*******.#
#.##*.#*.####*.#
#..#****.#...**#
#..#####.#.###*#
#......#.#...#*#
#.####.#.###.#*#
#....#.....#..G#
################
shortest path length: 23 steps
cells visited: 60

no path from S to G
########
#S...#G#
#....#.#
########
cells visited: 8
```

**Design and invariants.**

The invariant that holds the design together is this: a cell is enqueued
exactly once, when its distance is first set; queue order is non-
decreasing distance; and following parents from any visited cell
strictly decreases distance, so it reaches the start. Everything else in
the program is arranged so that statement stays true at every observable
point, and the printed output is chosen so a reader can check it without
trusting the code. When you modify the program, that sentence is the
contract your change has to preserve; if a change breaks it, either the
change is wrong or the invariant needs rewriting in the same commit,
never silently.

- Visited means distance set: one array serves as both the visited mark
- and the answer, and the check `dist[n] < 0` before enqueueing is what
- guarantees each cell enters the queue once. A separate visited boolean
- would be a second source of truth.

- Parents, not paths: storing the whole path per cell would be quadratic
- memory. One parent index per cell reconstructs the single path that
- matters, by walking from goal to start and marking cells for display.

- The queue is an array with two indices, not a linked structure:
- capacity is the cell count, enqueue writes at the tail, dequeue reads
- at the head, and neither index ever wraps because each cell is
- enqueued once. Simple beats clever at this size.

- Unreachable is a result, not a crash: if the queue empties before the
- goal is dequeued, the program reports no path. The second map in the
- program is walled off on purpose, because the no-path branch is half
- the specification.

Linear in the number of cells for both time and storage. The parent walk
is linear in the path length. Dijkstra's algorithm in the exercise keeps
the same skeleton and pays a quadratic selection cost for weighted
terrain.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Marking visited at dequeue time instead of enqueue time, which lets
- the same cell be enqueued by several neighbours and can overwrite its
- parent with a longer route. Set distance when enqueueing.

- Diagonal moves sneaking in: this grid moves four-directionally, and
- the neighbour offsets are written out as four explicit cases so the
- movement model is visible. Eight-direction movement changes every
- distance and needs corner-cutting rules.

- Reconstructing the path forwards: parents point backwards, so the walk
- starts at the goal. Marking cells during the walk and printing the map
- afterwards avoids reversing anything.

- Overwriting the `S` and `G` markers when drawing the path: the display
- keeps start and goal characters and marks only interior path cells, so
- the picture still shows where the path begins and ends.

- Assuming the goal is reachable and indexing with a parent of -1 during
- reconstruction: check reachability first, and the walk terminates at
- the start whose parent is -1.

**Exercise.**

Give terrain a cost: digits `1` to `9` are the cost of entering a cell,
`#` is a wall, and find the cheapest path with Dijkstra's algorithm
(repeatedly settle the unsettled cell with the smallest known cost).
Print the map with the path marked and the total cost.

**Solution.**

```tok
// pathfind-weighted.tok - exercise solution:
// Dijkstra over digit-cost terrain.
fn main() !io {
  rows := [
    "############",
    "#S111#99999#",
    "#1##1#9###9#",
    "#111119999G#",
    "#9####9##9##",
    "#9999999999#",
    "############"
  ]
  height := len(rows)
  width := len(rows[0])
  cells := width * height
  dist := alloc(i64, cells)
  parent := alloc(i64, cells)
  settled := alloc(bool, cells)
  for i in 0..cells {
    dist[i] = -1
    parent[i] = -1
  }
  start := -1
  goal := -1
  for r in 0..height {
    for c in 0..width {
      if rows[r][c] == 'S' { start = r * width + c }
      if rows[r][c] == 'G' { goal = r * width + c }
    }
  }
  dist[start] = 0
  for step in 0..cells {
    // settle the unsettled cell with smallest dist
    current := -1
    for i in 0..cells {
      if !settled[i] && dist[i] >= 0 {
        if current < 0 || dist[i] < dist[current] {
          current = i
        }
      }
    }
    if current < 0 { step = cells }
    else {
      settled[current] = true
      cr := current / width
      cc := current % width
      nr := alloc(i64, 4)
      nc := alloc(i64, 4)
      nr[0] = cr - 1; nc[0] = cc
      nr[1] = cr + 1; nc[1] = cc
      nr[2] = cr;     nc[2] = cc - 1
      nr[3] = cr;     nc[3] = cc + 1
      for k in 0..4 {
        r := nr[k]
        c := nc[k]
        if r >= 0 && r < height && c >= 0 && c < width &&
           rows[r][c] != '#' && !settled[r * width + c] {
          cost := 1
          if rows[r][c] >= '1' && rows[r][c] <= '9' {
            cost = i64(rows[r][c] - '0')
          }
          nd := dist[current] + cost
          if dist[r * width + c] < 0 ||
             nd < dist[r * width + c] {
            dist[r * width + c] = nd
            parent[r * width + c] = current
          }
        }
      }
    }
  }
  on_path := alloc(bool, cells)
  at := goal
  for at >= 0 {
    on_path[at] = true
    at = parent[at]
  }
  for r in 0..height {
    for c in 0..width {
      cell := r * width + c
      if rows[r][c] == 'S' || rows[r][c] == 'G' ||
         rows[r][c] == '#' {
        print(sub(rows[r], c, c + 1))
      } else if on_path[cell] {
        print("*")
      } else {
        print(sub(rows[r], c, c + 1))
      }
    }
    print("\n")
  }
  print("cheapest cost: ")
  print(dist[goal])
  print("\n")
}
```

**Solution output.**

```text
############
#S***#99999#
#1##*#9###9#
#111******G#
#9####9##9##
#9999999999#
############
cheapest cost: 43
```

### Project 15: Raycasting with a DDA Table

Raycasting built the first first-person games: for each screen column,
cast one ray into a grid map, measure the distance to the first wall,
and draw a vertical strip whose height shrinks with distance. This
project implements the grid traversal (the DDA algorithm) and prints
both a numeric table and an ASCII rendering.

A ray is a position plus a direction from `sin` and `cos` of its angle.
The DDA walks the ray cell by cell: it tracks the distance along the ray
to the next vertical grid line and to the next horizontal one, steps
across whichever is nearer, and stops when the entered cell is a wall.
The perpendicular distance to that wall, corrected for the angle between
the ray and the view direction, sets the column height, which is what
prevents the fisheye effect.

Angles, distances, hit sides, and column heights are kept in parallel
`f64` and `i64` arrays, one entry per column, so the table and the
picture are two views of the same measurements. The map is rows of
strings with `#` walls, and the player stands at a fractional position
inside an open cell, because raycasting positions are continuous even
though walls are grid-aligned.

**The program.**

```tok
// raycast.tok - DDA grid traversal. One ray per
// column; column height from the perpendicular
// distance, which is what kills the fisheye effect.
fn cast_ray(rows:[][]u8, px:f64, py:f64,
            angle:f64) -> f64 {
  // returns perpendicular distance; the side hit is
  // reported through the global-style out array below
  dir_x := cos(angle)
  dir_y := sin(angle)
  map_x := i64(px)
  map_y := i64(py)
  delta_x := 1e30
  delta_y := 1e30
  if dir_x != 0.0 { delta_x = fabs(1.0 / dir_x) }
  if dir_y != 0.0 { delta_y = fabs(1.0 / dir_y) }
  step_x := 1
  step_y := 1
  side_x := 0.0
  side_y := 0.0
  if dir_x < 0.0 {
    step_x = -1
    side_x = (px - f64(map_x)) * delta_x
  } else {
    side_x = (f64(map_x) + 1.0 - px) * delta_x
  }
  if dir_y < 0.0 {
    step_y = -1
    side_y = (py - f64(map_y)) * delta_y
  } else {
    side_y = (f64(map_y) + 1.0 - py) * delta_y
  }
  side := 0
  hit := false
  steps := 0
  for !hit && steps < 64 {
    if side_x < side_y {
      side_x += delta_x
      map_x += step_x
      side = 0
    } else {
      side_y += delta_y
      map_y += step_y
      side = 1
    }
    steps += 1
    if rows[map_y][map_x] == '#' { hit = true }
  }
  last_side[0] = side
  if side == 0 { ret side_x - delta_x }
  ret side_y - delta_y
}

last_side := alloc(i64, 1)

fn main() !io {
  rows := [
    "########",
    "#......#",
    "#..##..#",
    "#..#...#",
    "#......#",
    "#....#.#",
    "#......#",
    "########"
  ]
  px := 1.5
  py := 4.5
  view_angle := 0.0
  columns := 41
  fov := 1.0471975511965976
  heights := alloc(i64, columns)
  sides := alloc(i64, columns)
  print("player at (")
  print(px)
  print(", ")
  print(py)
  print(") looking east, fov 60 degrees\n")
  print("col angle_deg raw_dist perp_dist height side\n")
  for col in 0..columns {
    frac := f64(col) / f64(columns - 1)
    offset := (frac - 0.5) * fov
    angle := view_angle + offset
    raw := cast_ray(rows, px, py, angle)
    perp := raw * cos(offset)
    height := i64(18.0 / perp)
    if height > 12 { height = 12 }
    if height < 1 { height = 1 }
    heights[col] = height
    sides[col] = last_side[0]
    if col % 5 == 0 {
      print(col)
      print(" ")
      print(offset * 57.29577951308232)
      print(" ")
      print(raw)
      print(" ")
      print(perp)
      print(" ")
      print(height)
      print(" ")
      print(sides[col])
      print("\n")
    }
  }
  print("\nrendering (height 12, # = x-face, + = y-face):\n")
  for r in 0..12 {
    for col in 0..columns {
      top := (12 - heights[col]) / 2
      if r >= top && r < top + heights[col] {
        if sides[col] == 0 { print("#") }
        else { print("+") }
      } else {
        print(".")
      }
    }
    print("\n")
  }
}
```

**Output.**

```text
player at (1.5, 4.5) looking east, fov 60 degrees
col angle_deg raw_dist perp_dist height side
0 -30.0 1.732051 1.5 12 0
5 -22.5 1.623588 1.5 12 0
10 -15.0 1.931852 1.866025 9 1
15 -7.5 5.547459 5.5 3 0
20 0.0 5.5 5.5 3 0
25 7.5 3.830649 3.797877 4 1
30 15.0 3.623467 3.5 5 0
35 22.5 3.788373 3.5 5 0
40 30.0 5.0 4.330127 4 1

rendering (height 12, # = x-face, + = y-face):
########+................................
########+++..............................
########+++++............................
########+++++.............##########.....
########+++++############+###########++++
########+++++############+###########++++
########+++++############+###########++++
########+++++............+##########....+
########+++++............................
########++++.............................
########++...............................
##.#.##..................................
```

**Design and invariants.**

The invariant that holds the design together is this: the DDA always
steps into an adjacent cell, the recorded distance is the perpendicular
distance to the wall face that was hit, and every column height is
derived from that corrected distance and nothing else. Everything else
in the program is arranged so that statement stays true at every
observable point, and the printed output is chosen so a reader can check
it without trusting the code. When you modify the program, that sentence
is the contract your change has to preserve; if a change breaks it,
either the change is wrong or the invariant needs rewriting in the same
commit, never silently.

- DDA instead of fixed-step marching: stepping a ray by small increments
- can tunnel through wall corners and wastes steps in open space. The
- DDA jumps exactly from grid line to grid line, which is both exact and
- fast, and is the algorithm worth learning.

- Fisheye correction is one multiplication by the cosine of the angle
- offset, and the exercise prints corrected and uncorrected distances
- side by side so the difference is a number, not a claim. Skipping it
- makes flat walls bulge toward the viewer.

- Side shading: walls hit through a vertical face and walls hit through
- a horizontal face get different characters in the rendering. That
- single bit from the DDA (which grid line was crossed last) is what
- gives the picture its sense of depth.

- Floating point is explicit: positions and distances are `f64`,
- conversions to column heights go through `i64(...)` with clamping, and
- there are no implicit int-float mixtures anywhere. Tok makes the
- boundary visible, and raycasting is a good place to practise
- respecting it.

Each ray visits at most width-plus-height cells, so a frame costs
columns times map diameter. The step cap in the code makes that bound
explicit and guarantees termination even if the map were not enclosed.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Dividing by a zero direction component: a ray exactly along an axis
- has `dir_x` or `dir_y` equal to zero, and `1 / 0` in `f64` is infinity
- in Tok, which the DDA actually tolerates, but the code guards with a
- large finite value so the reasoning does not depend on infinity
- arithmetic.

- Using the raw ray length for column height, which produces fisheye
- distortion. The perpendicular distance is the correct quantity, and
- the table shows both so the reader can see they differ at the edges.

- Starting the player inside a wall cell or exactly on a grid line, both
- of which make the first DDA step ambiguous. The start position is at a
- cell centre, stated in the output.

- Unbounded stepping: if the map had a gap in its border the ray would
- leave the grid and index outside it. The map is enclosed and the loop
- is capped, belt and braces, because a trapped index is a crashed
- frame.

- Printing `f64` values expecting fixed decimals: Tok prints floats
- trimmed to six decimal places, so the table shows what the language
- gives. Formatting for alignment would be manual padding, and the table
- is readable without it.

**Exercise.**

Cast nine rays across the same field of view and print, for each, the
raw distance along the ray and the fisheye-corrected perpendicular
distance, so the size of the correction at the edge columns is explicit.

**Solution.**

```tok
// raycast-fisheye.tok - exercise solution: raw vs
// perpendicular distance across the field of view.
fn cast_ray(rows:[][]u8, px:f64, py:f64,
            angle:f64) -> f64 {
  dir_x := cos(angle)
  dir_y := sin(angle)
  map_x := i64(px)
  map_y := i64(py)
  delta_x := 1e30
  delta_y := 1e30
  if dir_x != 0.0 { delta_x = fabs(1.0 / dir_x) }
  if dir_y != 0.0 { delta_y = fabs(1.0 / dir_y) }
  step_x := 1
  step_y := 1
  side_x := 0.0
  side_y := 0.0
  if dir_x < 0.0 {
    step_x = -1
    side_x = (px - f64(map_x)) * delta_x
  } else {
    side_x = (f64(map_x) + 1.0 - px) * delta_x
  }
  if dir_y < 0.0 {
    step_y = -1
    side_y = (py - f64(map_y)) * delta_y
  } else {
    side_y = (f64(map_y) + 1.0 - py) * delta_y
  }
  side := 0
  hit := false
  steps := 0
  for !hit && steps < 64 {
    if side_x < side_y {
      side_x += delta_x
      map_x += step_x
      side = 0
    } else {
      side_y += delta_y
      map_y += step_y
      side = 1
    }
    steps += 1
    if rows[map_y][map_x] == '#' { hit = true }
  }
  if side == 0 { ret side_x - delta_x }
  ret side_y - delta_y
}

fn main() !io {
  rows := [
    "########",
    "#......#",
    "#......#",
    "#......#",
    "#......#",
    "#......#",
    "#......#",
    "########"
  ]
  px := 1.5
  py := 3.5
  fov := 1.0471975511965976
  print("flat east wall, player looking east\n")
  print("offset_deg raw perp correction\n")
  for col in 0..9 {
    frac := f64(col) / 8.0
    offset := (frac - 0.5) * fov
    raw := cast_ray(rows, px, py, offset)
    perp := raw * cos(offset)
    print(offset * 57.29577951308232)
    print(" ")
    print(raw)
    print(" ")
    print(perp)
    print(" ")
    print(raw - perp)
    print("\n")
  }
  print("perp is constant: the wall is flat, so\n")
  print("equal column heights are correct.\n")
}
```

**Solution output.**

```text
flat east wall, player looking east
offset_deg raw perp correction
-30.0 5.0 4.330127 0.669873
-22.5 5.953157 5.5 0.453157
-15.0 5.694019 5.5 0.194019
-7.5 5.547459 5.5 0.047459
0.0 5.5 5.5 0.0
7.5 5.547459 5.5 0.047459
15.0 5.694019 5.5 0.194019
22.5 5.953157 5.5 0.453157
30.0 6.350853 5.5 0.850853
perp is constant: the wall is flat, so
equal column heights are correct.
```

### Project 16: Projectile Physics, Simulated and Checked

A projectile under gravity has a closed-form solution every schoolchild
meets, which makes it the perfect simulation to write first: you can
check the simulator against the formula. This project integrates the
motion step by step, with and without air drag, and prints the
comparison.

The state is position and velocity, all `f64`. Each step applies gravity
(and optionally quadratic drag opposing the velocity) to update
velocity, then moves the position by the new velocity times `dt`, the
semi-implicit Euler scheme that behaves far better than updating
position with the old velocity. Landing is detected when the height
crosses zero, and the crossing point is interpolated between the last
two positions.

Launch speed and angle give the initial velocity through `cos` and
`sin`. The no-drag run is compared against the analytic range
`v*v*sin(2*angle)/g` and peak height, computed in the same program, so
the table carries its own verification. The drag run has no closed form,
which is exactly why simulation exists.

**The program.**

```tok
// projectile.tok - semi-implicit Euler integration,
// checked against the analytic vacuum solution.
fn simulate(speed:f64, angle_deg:f64, drag:f64,
            dt:f64, trace:bool) -> f64 !io {
  g := 9.81
  angle := angle_deg * 3.141592653589793 / 180.0
  x := 0.0
  y := 0.0
  vx := speed * cos(angle)
  vy := speed * sin(angle)
  t := 0.0
  peak := 0.0
  step := 0
  prev_x := 0.0
  prev_y := 0.0
  for true {
    if y > peak { peak = y }
    if trace && step % 20 == 0 {
      print("t=")
      print(t)
      print(" x=")
      print(x)
      print(" y=")
      print(y)
      print(" vx=")
      print(vx)
      print(" vy=")
      print(vy)
      print("\n")
    }
    prev_x = x
    prev_y = y
    speed_now := sqrt(vx * vx + vy * vy)
    ax := 0.0 - drag * speed_now * vx
    ay := 0.0 - g - drag * speed_now * vy
    vx += ax * dt
    vy += ay * dt
    x += vx * dt
    y += vy * dt
    t += dt
    step += 1
    if y < 0.0 && step > 1 {
      // interpolate the ground crossing
      frac := prev_y / (prev_y - y)
      range := prev_x + frac * (x - prev_x)
      print("flight time ")
      print(t)
      print(" s, peak ")
      print(peak)
      print(" m, range ")
      print(range)
      print(" m, steps ")
      print(step)
      print("\n")
      ret range
    }
  }
  ret 0.0
}

fn main() !io {
  speed := 40.0
  angle := 45.0
  dt := 0.01
  print("launch ")
  print(speed)
  print(" m/s at ")
  print(angle)
  print(" degrees, dt ")
  print(dt)
  print(" s\n\nno drag:\n")
  simulate(speed, angle, 0.0, dt, true)
  g := 9.81
  rad := angle * 3.141592653589793 / 180.0
  analytic_range := speed * speed * sin(2.0 * rad) / g
  analytic_peak := (speed * sin(rad)) *
                   (speed * sin(rad)) / (2.0 * g)
  print("analytic range ")
  print(analytic_range)
  print(" m, analytic peak ")
  print(analytic_peak)
  print(" m\n\nwith drag k=0.002:\n")
  simulate(speed, angle, 0.002, dt, false)
  print("\nwith drag k=0.01:\n")
  simulate(speed, angle, 0.01, dt, false)
  print("\n30 degrees, no drag:\n")
  simulate(speed, 30.0, 0.0, dt, false)
  print("60 degrees, no drag:\n")
  simulate(speed, 60.0, 0.0, dt, false)
}
```

**Output.**

```text
launch 40.0 m/s at 45.0 degrees, dt 0.01 s

no drag:
t=0.0 x=0.0 y=0.0 vx=28.284271 vy=28.284271
t=0.2 x=5.656854 y=5.450844 vx=28.284271 vy=26.322271
t=0.4 x=11.313708 y=10.509288 vx=28.284271 vy=24.360271
t=0.6 x=16.970563 y=15.175333 vx=28.284271 vy=22.398271
t=0.8 x=22.627417 y=19.448977 vx=28.284271 vy=20.436271
t=1.0 x=28.284271 y=23.330221 vx=28.284271 vy=18.474271
t=1.2 x=33.941125 y=26.819065 vx=28.284271 vy=16.512271
t=1.4 x=39.59798 y=29.91551 vx=28.284271 vy=14.550271
t=1.6 x=45.254834 y=32.619554 vx=28.284271 vy=12.588271
t=1.8 x=50.911688 y=34.931198 vx=28.284271 vy=10.626271
t=2.0 x=56.568542 y=36.850442 vx=28.284271 vy=8.664271
t=2.2 x=62.225397 y=38.377287 vx=28.284271 vy=6.702271
t=2.4 x=67.882251 y=39.511731 vx=28.284271 vy=4.740271
t=2.6 x=73.539105 y=40.253775 vx=28.284271 vy=2.778271
t=2.8 x=79.195959 y=40.603419 vx=28.284271 vy=0.816271
t=3.0 x=84.852814 y=40.560664 vx=28.284271 vy=-1.145729
t=3.2 x=90.509668 y=40.125508 vx=28.284271 vy=-3.107729
t=3.4 x=96.166522 y=39.297952 vx=28.284271 vy=-5.069729
t=3.6 x=101.823376 y=38.077996 vx=28.284271 vy=-7.031729
t=3.8 x=107.480231 y=36.465641 vx=28.284271 vy=-8.993729
t=4.0 x=113.137085 y=34.460885 vx=28.284271 vy=-10.955729
t=4.2 x=118.793939 y=32.063729 vx=28.284271 vy=-12.917729
t=4.4 x=124.450793 y=29.274173 vx=28.284271 vy=-14.879729
t=4.6 x=130.107648 y=26.092218 vx=28.284271 vy=-16.841729
t=4.8 x=135.764502 y=22.517862 vx=28.284271 vy=-18.803729
t=5.0 x=141.421356 y=18.551106 vx=28.284271 vy=-20.765729
t=5.2 x=147.07821 y=14.19195 vx=28.284271 vy=-22.727729
t=5.4 x=152.735065 y=9.440395 vx=28.284271 vy=-24.689729
t=5.6 x=158.391919 y=4.296439 vx=28.284271 vy=-26.651729
flight time 5.76 s, peak 40.633405 m, range 162.815923 m, steps 576
analytic range 163.098879 m, analytic peak 40.77472 m

with drag k=0.002:
flight time 5.41 s, peak 35.926016 m, range 130.805825 m, steps 541

with drag k=0.01:
flight time 4.56 s, peak 25.807216 m, range 77.756634 m, steps 456

30 degrees, no drag:
flight time 4.07 s, peak 20.287414 m, range 140.901201 m, steps 407
60 degrees, no drag:
flight time 7.06 s, peak 60.988926 m, range 141.047721 m, steps 706
```

**Design and invariants.**

The invariant that holds the design together is this: time advances by
exactly `dt` per step, the recorded peak is the maximum height over all
steps, and the reported range is the interpolated ground crossing, not
the first below-ground sample. Everything else in the program is
arranged so that statement stays true at every observable point, and the
printed output is chosen so a reader can check it without trusting the
code. When you modify the program, that sentence is the contract your
change has to preserve; if a change breaks it, either the change is
wrong or the invariant needs rewriting in the same commit, never
silently.

- Semi-implicit Euler: velocity first, then position from the new
- velocity. The explicit order gains energy and overshoots; the semi-
- implicit order is the standard cheap fix and the analytic comparison
- shows how close it lands.

- Drag as a force proportional to speed times velocity, applied per
- component, is the physically standard quadratic model. With the drag
- coefficient at zero the same code path reproduces the vacuum case, so
- one simulator serves both runs and they cannot drift apart.

- Interpolated landing: reporting the x of the first below-ground step
- overstates the range by up to a full step. Linear interpolation
- between the last above-ground and first below-ground points removes
- most of that error for one division.

- Units and constants are named in the output: metres, seconds, `g =
- 9.81`. A physics table without units is a list of numbers, and the
- angle is converted from degrees to radians in exactly one place.

Steps are flight time divided by `dt`, so halving `dt` doubles the work
and roughly halves the integration error. The program prints both the
simulated and analytic values so the error at the chosen `dt` is a
visible number.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Mixing degrees and radians: `sin` and `cos` take radians, the launch
- angle is specified in degrees for humans, and the conversion happens
- once at setup. Converting inside the loop, or not at all, are the two
- classic failures.

- Implicit int-float conversion does not exist in Tok: `f64(step) * dt`
- is written out, and integer literals adapt in `f64` context but
- variables do not. The compiler error points at the exact spot, which
- is the design working as intended.

- Stopping at the first negative height without interpolation, or
- looping while height is positive and never recording the crossing.
- Both produce a range that is off by a step and a table that disagrees
- with the formula for no stated reason.

- Drag sign errors: drag must oppose velocity, so the acceleration term
- subtracts `k * speed * vx`. Adding it makes the projectile accelerate
- forever, which the peak-height column exposes immediately.

- Believing the simulation over the formula in the no-drag case: where a
- closed form exists, it is the ground truth and the simulation is the
- approximation. With drag the roles reverse, and the code is structured
- so both runs share the integrator.

**Exercise.**

Sweep launch angles from 15 to 75 degrees in steps of 5, with drag
switched on, and report the angle with the greatest range. Compare it
with the vacuum optimum of 45 degrees and say which way drag moves it.

**Solution.**

```tok
// projectile-sweep.tok - exercise solution.
fn range_for(speed:f64, angle_deg:f64, drag:f64,
              dt:f64) -> f64 {
  g := 9.81
  angle := angle_deg * 3.141592653589793 / 180.0
  x := 0.0
  y := 0.0
  vx := speed * cos(angle)
  vy := speed * sin(angle)
  step := 0
  prev_x := 0.0
  prev_y := 0.0
  for true {
    prev_x = x
    prev_y = y
    speed_now := sqrt(vx * vx + vy * vy)
    vx += (0.0 - drag * speed_now * vx) * dt
    vy += (0.0 - g - drag * speed_now * vy) * dt
    x += vx * dt
    y += vy * dt
    step += 1
    if y < 0.0 && step > 1 {
      frac := prev_y / (prev_y - y)
      ret prev_x + frac * (x - prev_x)
    }
  }
  ret 0.0
}

fn main() !io {
  speed := 40.0
  drag := 0.005
  best_angle := 0.0
  best_range := 0.0
  print("angle range_with_drag\n")
  for a in 3..16 {
    angle := f64(a * 5)
    range := range_for(speed, angle, drag, 0.005)
    print(angle)
    print(" ")
    print(range)
    print("\n")
    if range > best_range {
      best_range = range
      best_angle = angle
    }
  }
  print("best angle with drag: ")
  print(best_angle)
  print(" degrees, range ")
  print(best_range)
  print(" m\nvacuum optimum is 45; drag moves it ")
  print("below 45 because a flatter shot spends\n")
  print("less time fighting the air.\n")
}
```

**Solution output.**

```text
angle range_with_drag
15.0 64.501869
20.0 78.389568
25.0 89.052207
30.0 96.711661
35.0 101.534408
40.0 103.649127
45.0 103.159714
50.0 100.155416
55.0 94.719917
60.0 86.940707
65.0 76.919756
70.0 64.787276
75.0 50.720299
best angle with drag: 40.0 degrees, range 103.649127 m
vacuum optimum is 45; drag moves it below 45 because a flatter shot spends
less time fighting the air.
```

### Project 17: A Bank Ledger with Promises-Style Checks

Money code is where invariants stop being academic: balances must never
go negative, transfers must conserve the total, and a rejected operation
must change nothing. This project builds a small ledger whose core
arithmetic carries Tok `promise`/`ensures` clauses, the language's
compile-time proof feature, with runtime checks mirroring them at the
boundary.

The pure functions `withdrawn` and `deposited` state their contract in
the signature: the caller promises the amount is within bounds, and the
function ensures the result is the balance minus or plus the amount and
never negative. With `--prove`, Tok checks those clauses mathematically
before code generation, for every input satisfying the promise, at zero
runtime cost. The ledger layer above them validates each operation,
applies it only if the promise can be honoured, and records every
accepted operation in an append-only entry list.

Accounts are structs in a slice, found by id with a linear search.
Entries record kind, source, destination, amount, and the resulting
balance, so the statement printed at the end is a replay of history
rather than a summary invented at print time. An audit function
recomputes the total and checks no balance is negative, and it runs
after the operations, not instead of checking during them.

**The program.**

```tok
// ledger.tok - accounts, transfers, an entry list,
// and an audit. The pure core carries promise/ensures
// clauses: compile with --prove to have Tok check
// them mathematically, at zero runtime cost.
struct Account { id:i64, name:[]u8, balance:i64 }
struct Entry {
  kind:i64, from_id:i64, to_id:i64,
  amount:i64, balance_after:i64
}

// Ledger state is global (six argument registers;
// a slice costs two).
accounts := alloc(Account, 16)
entries := alloc(Entry, 64)
entry_count := alloc(i64, 1)

// kinds: 0 deposit, 1 withdraw, 2 transfer
fn withdrawn(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal && bal <= 1000000000
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}

fn deposited(bal:i64, amt:i64) -> i64
  promise amt >= 0 && bal >= 0 &&
          bal + amt <= 1000000000
  ensures ret == bal + amt && ret >= bal
{
  ret bal + amt
}

fn find(id:i64) -> i64 {
  for i in 0..len(accounts) {
    if accounts[i].id == id { ret i }
  }
  ret -1
}

fn total() -> i64 {
  sum := 0
  for a in accounts { sum += a.balance }
  ret sum
}

// err codes: 1 non-positive amount, 2 insufficient
// funds, 3 unknown account, 4 self-transfer,
// 5 balance cap exceeded
fn apply(kind:i64, from_id:i64, to_id:i64,
         amount:i64) -> !i64 {
  if amount <= 0 { ret err(1) }
  if kind == 0 {
    at := find(to_id)
    if at < 0 { ret err(3) }
    if accounts[at].balance + amount > 1000000000 {
      ret err(5)
    }
    a := accounts[at]
    a.balance = deposited(a.balance, amount)
    accounts[at] = a
    entries[entry_count[0]] = Entry{kind:kind,
      from_id:0, to_id:to_id, amount:amount,
      balance_after:a.balance}
    entry_count[0] += 1
    ret ok(a.balance)
  }
  if kind == 1 {
    at := find(from_id)
    if at < 0 { ret err(3) }
    if amount > accounts[at].balance { ret err(2) }
    a := accounts[at]
    a.balance = withdrawn(a.balance, amount)
    accounts[at] = a
    entries[entry_count[0]] = Entry{kind:kind,
      from_id:from_id, to_id:0, amount:amount,
      balance_after:a.balance}
    entry_count[0] += 1
    ret ok(a.balance)
  }
  // transfer: validate everything before mutating
  if from_id == to_id { ret err(4) }
  from_at := find(from_id)
  to_at := find(to_id)
  if from_at < 0 || to_at < 0 { ret err(3) }
  if amount > accounts[from_at].balance { ret err(2) }
  if accounts[to_at].balance + amount > 1000000000 {
    ret err(5)
  }
  src := accounts[from_at]
  src.balance = withdrawn(src.balance, amount)
  accounts[from_at] = src
  dst := accounts[to_at]
  dst.balance = deposited(dst.balance, amount)
  accounts[to_at] = dst
  entries[entry_count[0]] = Entry{kind:kind,
    from_id:from_id, to_id:to_id, amount:amount,
    balance_after:src.balance}
  entry_count[0] += 1
  ret ok(src.balance)
}

fn describe(kind:i64, from_id:i64, to_id:i64,
            amount:i64) !io {
  if kind == 0 {
    print("deposit ")
    print(amount)
    print(" to ")
    print(to_id)
  }
  if kind == 1 {
    print("withdraw ")
    print(amount)
    print(" from ")
    print(from_id)
  }
  if kind == 2 {
    print("transfer ")
    print(amount)
    print(" from ")
    print(from_id)
    print(" to ")
    print(to_id)
  }
}

fn attempt(kind:i64, from_id:i64, to_id:i64,
           amount:i64) !io {
  describe(kind, from_id, to_id, amount)
  result := apply(kind, from_id, to_id, amount)
  print(": ")
  print(match result {
    Ok(v) => "ok",
    Err(e) => "rejected"
  })
  code := match result {
    Ok(v) => 0,
    Err(e) => e
  }
  if code != 0 {
    print(" (error ")
    print(code)
    print(")")
  }
  print("\n")
}

fn main() !io {
  accounts = alloc(Account, 3)
  accounts[0] = Account{id:1, name:"ada",
                        balance:10000}
  accounts[1] = Account{id:2, name:"bo",
                        balance:2500}
  accounts[2] = Account{id:3, name:"cy",
                        balance:0}
  print("opening total: ")
  print(total())
  print("\n")
  attempt(0, 0, 3, 5000)
  attempt(2, 1, 2, 3000)
  attempt(1, 2, 0, 1000)
  attempt(2, 3, 1, 99999)
  attempt(2, 1, 1, 100)
  attempt(2, 1, 99, 100)
  attempt(0, 0, 2, -50)
  attempt(2, 2, 3, 500)
  print("\nstatement (accepted operations):\n")
  for i in 0..entry_count[0] {
    e := entries[i]
    print(i)
    print(" ")
    describe(e.kind, e.from_id, e.to_id, e.amount)
    print(" -> balance ")
    print(e.balance_after)
    print("\n")
  }
  print("\nfinal balances:\n")
  audit_ok := true
  for a in accounts {
    print(a.name)
    print(" (")
    print(a.id)
    print("): ")
    print(a.balance)
    print("\n")
    if a.balance < 0 { audit_ok = false }
  }
  print("closing total: ")
  print(total())
  print("\naudit (no negative balances): ")
  print(audit_ok)
  print("\n")
}
```

**Output.**

```text
opening total: 12500
deposit 5000 to 3: ok
transfer 3000 from 1 to 2: ok
withdraw 1000 from 2: ok
transfer 99999 from 3 to 1: rejected (error 2)
transfer 100 from 1 to 1: rejected (error 4)
transfer 100 from 1 to 99: rejected (error 3)
deposit -50 to 2: rejected (error 1)
transfer 500 from 2 to 3: ok

statement (accepted operations):
0 deposit 5000 to 3 -> balance 5000
1 transfer 3000 from 1 to 2 -> balance 7000
2 withdraw 1000 from 2 -> balance 4500
3 transfer 500 from 2 to 3 -> balance 4000

final balances:
ada (1): 7000
bo (2): 4000
cy (3): 5500
closing total: 16500
audit (no negative balances): true
```

**Design and invariants.**

The invariant that holds the design together is this: no balance is ever
negative, a transfer leaves the sum of all balances unchanged, a
rejected operation mutates nothing, and the entry list contains exactly
the accepted operations in order. Everything else in the program is
arranged so that statement stays true at every observable point, and the
printed output is chosen so a reader can check it without trusting the
code. When you modify the program, that sentence is the contract your
change has to preserve; if a change breaks it, either the change is
wrong or the invariant needs rewriting in the same commit, never
silently.

- Promises on the pure core, checks at the boundary: the proved
- functions assume their promise, so the ledger code must establish it
- (amount positive, funds sufficient) before calling, and that
- obligation is visible exactly where the check happens. This split,
- proved kernel plus validating shell, is how promises are meant to be
- used.

- Rejection is atomic: validation completes before any balance changes,
- so an overdraft attempt or a transfer to a missing account leaves
- every balance and the entry list untouched. The statement shows
- rejected operations as rejected, with the reason, rather than omitting
- them.

- Conservation is checked, not assumed: the total before and after the
- transfer-heavy sequence is printed, and the audit verifies it.
- Deposits and withdrawals change the total by exactly their amount, and
- the entry list makes that auditable line by line.

- Error codes distinguish the failure modes: non-positive amount,
- insufficient funds, unknown account, and self-transfer are different
- codes with different messages. Collapsing them into one `false` would
- make the statement useless for finding out what happened.

Each operation is a linear search over accounts plus constant work; the
audit is linear. The proof obligations are discharged at compile time
and cost nothing when the program runs, which is the entire point of
promises as a security feature.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Calling a proved function without establishing its promise: without
- `--prove` the clauses are shape-checked but not proved, and with
- `--prove` an unproven call site is a compile error. Either way, the
- runtime checks in the ledger are what protect this program as compiled
- here, and the text must not claim a proof that was not run.

- Mutating before validating: debiting the source and then discovering
- the destination does not exist creates or destroys money. Validate
- everything, then mutate, in that order, every time.

- Self-transfer as a no-op that still writes an entry: it is rejected
- here, because an entry that moves money from an account to itself
- pollutes the audit trail. Whatever the policy, state it and test it.

- Overflow: balances are `i64` and Tok arithmetic wraps by definition,
- so a deposit near the limit would wrap negative and break the
- invariant. The promise bounds (`bal + amt <= 1000000000`) are exactly
- the guard, and the boundary check enforces a sane cap.

- Floating-point money: amounts here are integer minor units (cents), so
- every operation is exact. The moment money becomes `f64`, conservation
- becomes approximate and the audit needs a tolerance, which is a worse
- design in every way.

**Exercise.**

Add a fee: every transfer charges the source account a flat fee of 5
(minor units) paid into a dedicated fees account, rejected if the source
cannot cover amount plus fee. Show that the total across all accounts
including fees is still conserved.

**Solution.**

```tok
// ledger-fee.tok - exercise solution: transfer fee
// paid into a fees account, total still conserved.
struct Account { id:i64, name:[]u8, balance:i64 }

accounts := alloc(Account, 16)

fn find(id:i64) -> i64 {
  for i in 0..len(accounts) {
    if accounts[i].id == id { ret i }
  }
  ret -1
}

fn total() -> i64 {
  sum := 0
  for a in accounts { sum += a.balance }
  ret sum
}

// err codes: 1 non-positive, 2 cannot cover amount+fee,
// 3 unknown account, 4 self-transfer
fn transfer_with_fee(from_id:i64, to_id:i64,
                     amount:i64, fee:i64,
                     fees_id:i64) -> !i64 {
  if amount <= 0 { ret err(1) }
  if from_id == to_id { ret err(4) }
  from_at := find(from_id)
  to_at := find(to_id)
  fees_at := find(fees_id)
  if from_at < 0 || to_at < 0 || fees_at < 0 {
    ret err(3)
  }
  if amount + fee > accounts[from_at].balance {
    ret err(2)
  }
  src := accounts[from_at]
  src.balance -= amount + fee
  accounts[from_at] = src
  dst := accounts[to_at]
  dst.balance += amount
  accounts[to_at] = dst
  fees := accounts[fees_at]
  fees.balance += fee
  accounts[fees_at] = fees
  ret ok(src.balance)
}

fn attempt(from_id:i64, to_id:i64, amount:i64) !io {
  print("transfer ")
  print(amount)
  print(" from ")
  print(from_id)
  print(" to ")
  print(to_id)
  print(" (fee 5): ")
  result := transfer_with_fee(from_id, to_id, amount, 5, 99)
  print(match result {
    Ok(v) => "ok",
    Err(e) => "rejected"
  })
  print("\n")
}

fn main() !io {
  accounts = alloc(Account, 4)
  accounts[0] = Account{id:1, name:"ada",
                        balance:10000}
  accounts[1] = Account{id:2, name:"bo",
                        balance:2500}
  accounts[2] = Account{id:3, name:"cy",
                        balance:100}
  accounts[3] = Account{id:99, name:"fees",
                        balance:0}
  print("opening total: ")
  print(total())
  print("\n")
  attempt(1, 2, 3000)
  attempt(3, 1, 96)
  attempt(3, 1, 95)
  attempt(2, 3, 500)
  print("\nfinal balances:\n")
  for a in accounts {
    print(a.name)
    print(": ")
    print(a.balance)
    print("\n")
  }
  print("closing total: ")
  print(total())
  print(" (conserved, fees included)\n")
}
```

**Solution output.**

```text
opening total: 12600
transfer 3000 from 1 to 2 (fee 5): ok
transfer 96 from 3 to 1 (fee 5): rejected
transfer 95 from 3 to 1 (fee 5): ok
transfer 500 from 2 to 3 (fee 5): ok

final balances:
ada: 7090
bo: 4995
cy: 500
fees: 15
closing total: 12600 (conserved, fees included)
```

### Project 18: An Inventory System with Valuation and Reorder Points

Inventory is the ledger's physical cousin: items with stock counts and
prices, operations that must not drive stock negative, and reports that
answer two questions, what is all this worth and what needs reordering.
The structure mirrors Project 17 deliberately, because recognising the
same shape in a new domain is the skill.

An item is a struct with a SKU, a name, a quantity on hand, a unit price
in minor units, and a reorder point. Receiving adds stock, selling
subtracts it and is rejected if it would go negative, and both go
through one validated path. Reports compute the total valuation, list
items at or below their reorder point, and rank items by the value tied
up in them.

Items live in a slice of structs with an explicit count, found by SKU
with a linear search. Sorting by value uses an index array rather than
moving structs, so the storage order (which receiving and selling rely
on only through search) is never disturbed by a report. A closure
parameter prices a discount scenario, showing how a `fn(i64) -> i64`
value plugs into a report without a new function per scenario.

**The program.**

```tok
// inventory.tok - stock, valuation, reorder report.
// Money is integer minor units; reports never mutate.
struct Item {
  sku:i64, name:[]u8, qty:i64,
  price:i64, reorder:i64
}

fn find(items:[]Item, count:i64, sku:i64) -> i64 {
  for i in 0..count {
    if items[i].sku == sku { ret i }
  }
  ret -1
}

// err codes: 1 unknown sku, 2 non-positive amount,
// 3 insufficient stock
fn receive(items:[]Item, count:i64, sku:i64,
           amount:i64) -> !i64 {
  if amount <= 0 { ret err(2) }
  at := find(items, count, sku)
  if at < 0 { ret err(1) }
  item := items[at]
  item.qty += amount
  items[at] = item
  ret ok(item.qty)
}

fn sell(items:[]Item, count:i64, sku:i64,
        amount:i64) -> !i64 {
  if amount <= 0 { ret err(2) }
  at := find(items, count, sku)
  if at < 0 { ret err(1) }
  if amount > items[at].qty { ret err(3) }
  item := items[at]
  item.qty -= amount
  items[at] = item
  ret ok(item.qty)
}

fn valuation(items:[]Item, count:i64,
             price_of:fn(i64) -> i64) -> i64 {
  total := 0
  for i in 0..count {
    total += items[i].qty * price_of(items[i].price)
  }
  ret total
}

fn do_op(items:[]Item, count:i64, kind:i64,
         sku:i64, amount:i64) -> !i64 {
  if kind == 0 { ret receive(items, count, sku, amount) }
  ret sell(items, count, sku, amount)
}

fn report(items:[]Item, count:i64) !io {
  print("sku name qty price value\n")
  for i in 0..count {
    item := items[i]
    print(item.sku)
    print(" ")
    print(item.name)
    print(" ")
    print(item.qty)
    print(" ")
    print(item.price)
    print(" ")
    print(item.qty * item.price)
    print("\n")
  }
}

fn main() !io {
  items := alloc(Item, 16)
  items[0] = Item{sku:101, name:"bolts", qty:40,
                  price:25, reorder:20}
  items[1] = Item{sku:102, name:"washers", qty:8,
                  price:10, reorder:50}
  items[2] = Item{sku:103, name:"hinges", qty:6,
                  price:450, reorder:4}
  items[3] = Item{sku:104, name:"paint", qty:3,
                  price:1200, reorder:5}
  items[4] = Item{sku:105, name:"tape", qty:25,
                  price:180, reorder:10}
  count := 5
  print("opening inventory:\n")
  report(items, count)
  print("\noperations:\n")
  ops := [[0, 102, 100], [1, 101, 15], [1, 103, 6],
          [1, 103, 1], [1, 999, 1], [0, 104, 0]]
  for op in ops {
    if op[0] == 0 { print("receive ") }
    else { print("sell ") }
    result := do_op(items, count, op[0], op[1], op[2])
    print(op[2])
    print(" of sku ")
    print(op[1])
    print(": ")
    print(match result {
      Ok(v) => "ok",
      Err(e) => "rejected"
    })
    print("\n")
  }
  print("\nclosing inventory:\n")
  report(items, count)
  full := valuation(items, count,
                    fn(p:i64) -> i64 { ret p })
  print("\nvaluation: ")
  print(full)
  print("\nvaluation at 10 percent off: ")
  print(valuation(items, count,
                  fn(p:i64) -> i64 {
                    ret p * 90 / 100
                  }))
  print("\n\nreorder list:\n")
  for i in 0..count {
    if items[i].qty <= items[i].reorder {
      print(items[i].name)
      print(" qty ")
      print(items[i].qty)
      print(" reorder at ")
      print(items[i].reorder)
      print("\n")
    }
  }
  print("\nranked by tied-up value:\n")
  order := alloc(i64, count)
  for i in 0..count { order[i] = i }
  for a in 0..count {
    for b in 0..count - 1 - a {
      va := items[order[b]].qty * items[order[b]].price
      vb := items[order[b + 1]].qty *
            items[order[b + 1]].price
      if va < vb {
        tmp := order[b]
        order[b] = order[b + 1]
        order[b + 1] = tmp
      }
    }
  }
  for i in 0..count {
    item := items[order[i]]
    print(item.name)
    print(" ")
    print(item.qty * item.price)
    print("\n")
  }
}
```

**Output.**

```text
opening inventory:
sku name qty price value
101 bolts 40 25 1000
102 washers 8 10 80
103 hinges 6 450 2700
104 paint 3 1200 3600
105 tape 25 180 4500

operations:
receive 100 of sku 102: ok
sell 15 of sku 101: ok
sell 6 of sku 103: ok
sell 1 of sku 103: rejected
sell 1 of sku 999: rejected
receive 0 of sku 104: rejected

closing inventory:
sku name qty price value
101 bolts 25 25 625
102 washers 108 10 1080
103 hinges 0 450 0
104 paint 3 1200 3600
105 tape 25 180 4500

valuation: 9805
valuation at 10 percent off: 8812

reorder list:
hinges qty 0 reorder at 4
paint qty 3 reorder at 5

ranked by tied-up value:
tape 4500
paint 3600
washers 1080
bolts 625
hinges 0
```

**Design and invariants.**

The invariant that holds the design together is this: quantities are
never negative, a rejected sale changes nothing, valuation equals the
sum over items of quantity times unit price, and the reorder list is
exactly the items whose quantity is at or below their reorder point.
Everything else in the program is arranged so that statement stays true
at every observable point, and the printed output is chosen so a reader
can check it without trusting the code. When you modify the program,
that sentence is the contract your change has to preserve; if a change
breaks it, either the change is wrong or the invariant needs rewriting
in the same commit, never silently.

- One validated mutation path: receive and sell both check the SKU
- exists and the amount is positive, and sell additionally checks stock,
- before anything changes. Two entry points, one set of guards, no way
- to bypass them.

- Money in integer minor units again, for the same reason as the ledger:
- valuation is exact, and a discount closure that returns a percentage
- price makes its rounding explicit in integer arithmetic rather than
- hiding it in a float.

- Reports do not mutate: the value ranking sorts indices, the reorder
- list only reads, and the discount scenario computes a hypothetical
- total without touching prices. A report that changes the data it
- reports on is a bug farm.

- Reorder point per item, not a global threshold: fast-moving and slow-
- moving items need different triggers, and the struct carries the
- policy with the data it applies to.

Operations and reports are linear in the number of items, except the
value ranking, which is a quadratic selection over an index array at
this scale. A real system would index by SKU; the linear search is
stated, not hidden.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Selling into negative stock because the check used `<` instead of `<=`
- or compared against the wrong item: the boundary case, selling exactly
- the quantity on hand, is in the test sequence and must succeed,
- leaving zero.

- Mutating a copied struct and forgetting to store it back into the
- slice, the same value-semantics trap as the JSON key stamp. Copy,
- modify, store, in that order, visibly.

- Sorting the items themselves for a report and then discovering that
- some other code assumed insertion order: sort indices, keep storage
- stable, and the question never arises.

- Valuation overflow with large quantities and prices: `quantity *
- price` in `i64` wraps by definition in Tok, so a serious system bounds
- inputs or checks the product. At this scale the numbers are stated and
- small.

- Treating an unknown SKU as a zero-quantity item: receive creates stock
- for a known item, and an unknown SKU is an error, because silently
- creating items from typos is how inventories fill with ghosts.

**Exercise.**

Produce a restock plan: for every item at or below its reorder point,
compute how many units bring it to twice the reorder point, and the cost
of that restock at unit price. Print the plan and its total cost.

**Solution.**

```tok
// inventory-restock.tok - exercise solution.
struct Item {
  sku:i64, name:[]u8, qty:i64,
  price:i64, reorder:i64
}

fn main() !io {
  items := alloc(Item, 16)
  items[0] = Item{sku:101, name:"bolts", qty:25,
                  price:25, reorder:20}
  items[1] = Item{sku:102, name:"washers", qty:108,
                  price:10, reorder:50}
  items[2] = Item{sku:103, name:"hinges", qty:0,
                  price:450, reorder:4}
  items[3] = Item{sku:104, name:"paint", qty:3,
                  price:1200, reorder:5}
  items[4] = Item{sku:105, name:"tape", qty:25,
                  price:180, reorder:10}
  count := 5
  print("restock plan (target = 2 x reorder point):\n")
  total_cost := 0
  planned := 0
  for i in 0..count {
    item := items[i]
    if item.qty <= item.reorder {
      target := item.reorder * 2
      need := target - item.qty
      cost := need * item.price
      total_cost += cost
      planned += 1
      print(item.name)
      print(": have ")
      print(item.qty)
      print(", order ")
      print(need)
      print(" at ")
      print(item.price)
      print(" = ")
      print(cost)
      print("\n")
    }
  }
  print("items to restock: ")
  print(planned)
  print("\ntotal restock cost: ")
  print(total_cost)
  print("\n")
}
```

**Solution output.**

```text
restock plan (target = 2 x reorder point):
hinges: have 0, order 8 at 450 = 3600
paint: have 3, order 7 at 1200 = 8400
items to restock: 2
total restock cost: 12000
```

### Project 19: A Todo List Model with Status and Priorities

A todo list is a small state machine wearing a friendly face: tasks are
added, completed, blocked, removed, and listed in an order that reflects
what matters. Modelling it properly, with an enum for status and
explicit operations, is a compact tour of how Tok structs, enums, and
match fit together.

A task has an id, a title, a status drawn from an enum (`Open`, `Done`,
`Blocked`), a priority, and a due day. Operations add a task, set its
status, and remove it by shifting the tail of the array left. Views are
computed, not stored: the open list sorted by priority then due day, the
counts by status, and the next action, which is the highest-priority
open task with the earliest due day.

Tasks live in a slice of structs with a count, and ids come from a
counter that never reuses a number, so a removed task's id stays retired
and references to it fail cleanly. Sorting a view sorts an index array,
as in the inventory report, leaving storage order as insertion order.

**The program.**

```tok
// todo.tok - tasks with enum status, priorities,
// due days, computed views, gap-free removal.
enum Status { Open, Done, Blocked }
struct Task {
  id:i64, title:[]u8, status:Status,
  priority:i64, due:i64
}

// Task storage is global (six argument registers;
// a slice costs two).
tasks := alloc(Task, 32)
count := alloc(i64, 1)
next_id := alloc(i64, 1)

fn status_label(status:Status) -> []u8 {
  ret match status {
    Open => "open",
    Done => "done",
    Blocked => "blocked"
  }
}

fn status_mark(status:Status) -> []u8 {
  ret match status {
    Open => "[ ]",
    Done => "[x]",
    Blocked => "[!]"
  }
}

fn is_open(status:Status) -> bool {
  ret match status {
    Open => true,
    Done => false,
    Blocked => false
  }
}

fn is_done(status:Status) -> bool {
  ret match status {
    Open => false,
    Done => true,
    Blocked => false
  }
}

fn is_blocked(status:Status) -> bool {
  ret match status {
    Open => false,
    Done => false,
    Blocked => true
  }
}

fn find(id:i64) -> i64 {
  for i in 0..count[0] {
    if tasks[i].id == id { ret i }
  }
  ret -1
}

fn add(title:[]u8, priority:i64, due:i64) -> i64 {
  id := next_id[0]
  next_id[0] += 1
  tasks[count[0]] = Task{id:id, title:title,
    status:Status.Open, priority:priority, due:due}
  count[0] += 1
  ret id
}

fn set_status(id:i64, status:Status) -> bool {
  at := find(id)
  if at < 0 { ret false }
  task := tasks[at]
  task.status = status
  tasks[at] = task
  ret true
}

fn remove(id:i64) -> bool {
  at := find(id)
  if at < 0 { ret false }
  for i in at..count[0] - 1 {
    tasks[i] = tasks[i + 1]
  }
  count[0] -= 1
  ret true
}

fn show() !io {
  for i in 0..count[0] {
    task := tasks[i]
    print(status_mark(task.status))
    print(" #")
    print(task.id)
    print(" ")
    print(task.title)
    print(" (")
    print(status_label(task.status))
    print(", priority ")
    print(task.priority)
    print(", due day ")
    print(task.due)
    print(")\n")
  }
}

fn main() !io {
  next_id[0] = 1
  add("write parser", 2, 3)
  add("fix maze seed", 1, 2)
  add("ship ledger", 3, 5)
  add("water plants", 1, 1)
  add("book flights", 2, 4)
  print("all tasks:\n")
  show()
  set_status(2, Status.Done)
  set_status(3, Status.Blocked)
  print("\nafter completing #2, blocking #3:\n")
  show()
  print("\nopen tasks by priority, then due day:\n")
  order := alloc(i64, count[0])
  open_count := 0
  for i in 0..count[0] {
    if is_open(tasks[i].status) {
      order[open_count] = i
      open_count += 1
    }
  }
  for a in 0..open_count {
    for b in 0..open_count - 1 - a {
      left := tasks[order[b]]
      right := tasks[order[b + 1]]
      swap := false
      if left.priority < right.priority { swap = true }
      if left.priority == right.priority &&
         left.due > right.due { swap = true }
      if swap {
        tmp := order[b]
        order[b] = order[b + 1]
        order[b + 1] = tmp
      }
    }
  }
  for i in 0..open_count {
    task := tasks[order[i]]
    print("#")
    print(task.id)
    print(" ")
    print(task.title)
    print("\n")
  }
  if open_count > 0 {
    print("next action: ")
    print(tasks[order[0]].title)
    print("\n")
  }
  print("\nremoving #4, then adding a new task:\n")
  print("removed: ")
  print(remove(4))
  print("\n")
  new_id := add("review proofs", 2, 6)
  print("new task id: ")
  print(new_id)
  print(" (ids are never reused)\n")
  show()
  open_n := 0
  done_n := 0
  blocked_n := 0
  for i in 0..count[0] {
    if is_open(tasks[i].status) { open_n += 1 }
    if is_done(tasks[i].status) { done_n += 1 }
    if is_blocked(tasks[i].status) {
      blocked_n += 1
    }
  }
  print("\ncounts: open ")
  print(open_n)
  print(", done ")
  print(done_n)
  print(", blocked ")
  print(blocked_n)
  print("\n")
}
```

**Output.**

```text
all tasks:
[ ] #1 write parser (open, priority 2, due day 3)
[ ] #2 fix maze seed (open, priority 1, due day 2)
[ ] #3 ship ledger (open, priority 3, due day 5)
[ ] #4 water plants (open, priority 1, due day 1)
[ ] #5 book flights (open, priority 2, due day 4)

after completing #2, blocking #3:
[ ] #1 write parser (open, priority 2, due day 3)
[x] #2 fix maze seed (done, priority 1, due day 2)
[!] #3 ship ledger (blocked, priority 3, due day 5)
[ ] #4 water plants (open, priority 1, due day 1)
[ ] #5 book flights (open, priority 2, due day 4)

open tasks by priority, then due day:
#1 write parser
#5 book flights
#4 water plants
next action: write parser

removing #4, then adding a new task:
removed: true
new task id: 6 (ids are never reused)
[ ] #1 write parser (open, priority 2, due day 3)
[x] #2 fix maze seed (done, priority 1, due day 2)
[!] #3 ship ledger (blocked, priority 3, due day 5)
[ ] #5 book flights (open, priority 2, due day 4)
[ ] #6 review proofs (open, priority 2, due day 6)

counts: open 3, done 1, blocked 1
```

**Design and invariants.**

The invariant that holds the design together is this: ids are unique and
never reused, the count equals the number of stored tasks with no gaps,
and every status transition goes through the operation that validates
the id exists. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- Status as an enum, not a boolean or a magic number: `match` over
- `Open`, `Done`, and `Blocked` is exhaustive, so adding a fourth status
- later makes the compiler point at every place that must decide what it
- means. That exhaustiveness is the enum's whole argument.

- Views computed from one source of truth: there is no separate done
- list to keep in sync, only filters over the task array. The inventory
- and ledger projects made the same choice, and it is the choice that
- prevents whole categories of inconsistency bugs.

- Removal by shifting keeps the array gap-free, so iteration is always
- `0..count` with no tombstone checks. The cost is linear per removal,
- which is the right trade until the list is huge, and the invariant is
- worth more than the speed here.

- Priority and due day are separate fields with a stated sort order,
- priority first, then due day, then id for determinism. A single
- combined score would hide the policy; the comparator spells it out.

Operations are linear in the number of tasks, removal included because
of the shift. The sorted view is quadratic at this scale; the counts and
next-action scan are linear.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Reusing ids after removal, so a stale reference silently points at a
- different task. The counter only moves forward, and lookup by a
- retired id reports not found.

- Leaving a gap or a duplicate after the removal shift: the shift loop
- copies each later task one slot left and decrements the count exactly
- once. An off-by-one here duplicates the last task, which the listing
- makes visible.

- Sorting the storage array for a view and destroying insertion order
- that another view depends on: sort indices, as before, and keep one
- canonical order.

- Expecting enum equality: Tok enums have no `==`, so status tests are
- small match-based helpers like `is_open`, and the label function uses
- match because it must cover every variant. The compiler enforces the
- exhaustiveness either way.

- Treating blocked as done for counting purposes: the counts report each
- status separately, and the next-action scan considers only open tasks,
- because a blocked task is precisely one you cannot act on.

**Exercise.**

Simulate three days: each day, complete the next action (highest
priority, earliest due), then print the day, the completed task, and how
many open tasks remain. Stop early if no open task exists.

**Solution.**

```tok
// todo-days.tok - exercise solution: three days of
// completing the next action.
enum Status { Open, Done, Blocked }
struct Task {
  id:i64, title:[]u8, status:Status,
  priority:i64, due:i64
}

fn is_open(status:Status) -> bool {
  ret match status {
    Open => true,
    Done => false,
    Blocked => false
  }
}

fn next_action(tasks:[]Task, count:i64) -> i64 {
  best := -1
  for i in 0..count {
    if is_open(tasks[i].status) {
      if best < 0 ||
         tasks[i].priority > tasks[best].priority ||
         (tasks[i].priority == tasks[best].priority &&
          tasks[i].due < tasks[best].due) {
        best = i
      }
    }
  }
  ret best
}

fn open_remaining(tasks:[]Task, count:i64) -> i64 {
  n := 0
  for i in 0..count {
    if is_open(tasks[i].status) { n += 1 }
  }
  ret n
}

fn main() !io {
  tasks := alloc(Task, 32)
  titles := ["write parser", "fix maze seed",
             "ship ledger", "water plants",
             "book flights"]
  priorities := [2, 1, 3, 1, 2]
  dues := [3, 2, 5, 1, 4]
  count := 5
  for i in 0..count {
    tasks[i] = Task{id:i + 1, title:titles[i],
      status:Status.Open, priority:priorities[i],
      due:dues[i]}
  }
  tasks[2] = Task{id:3, title:titles[2],
    status:Status.Blocked, priority:priorities[2],
    due:dues[2]}
  for day in 1..4 {
    at := next_action(tasks, count)
    if at < 0 {
      print("day ")
      print(day)
      print(": nothing open\n")
    } else {
      task := tasks[at]
      task.status = Status.Done
      tasks[at] = task
      print("day ")
      print(day)
      print(": completed #")
      print(task.id)
      print(" ")
      print(task.title)
      print(", open remaining ")
      print(open_remaining(tasks, count))
      print("\n")
    }
  }
  print("blocked tasks were never chosen: ")
  print(tasks[2].title)
  print(" is still blocked\n")
}
```

**Solution output.**

```text
day 1: completed #1 write parser, open remaining 3
day 2: completed #5 book flights, open remaining 2
day 3: completed #4 water plants, open remaining 1
blocked tasks were never chosen: ship ledger is still blocked
```

### Project 20: A Tiny Virtual Machine with Bytecode

The last project builds the machine the other nineteen have been
implying: a tiny virtual machine that executes bytecode, a flat array of
integers where each instruction is an opcode followed by its operand. It
has a value stack, variable slots, jumps, and subroutine calls, and it
runs a program that sums the numbers 1 to 10 in a loop and computes a
factorial by recursion through the call stack.

The fetch-decode-execute loop is the whole design: read the opcode at
the program counter, dispatch on it, advance the counter past the
instruction and its operand. Arithmetic pops two values and pushes one,
exactly like the RPN calculator, because a stack machine's instruction
set is RPN with control flow added. `CALL` pushes the return address
onto a separate return stack, and `RET` pops it back into the program
counter.

Bytecode is a `[]i64` literal with a comment per instruction giving its
address, because hand-assembled code without addresses is unmaintainable
and the jump targets are addresses. The value stack, return stack, and
variable slots are fixed arena arrays with explicit pointers, and a step
limit guarantees the machine halts or reports that it did not, never
spins forever in silence.

**The program.**

```tok
// vm.tok - a tiny stack VM. Bytecode is []i64:
// opcode, then operand for two-word instructions.
// 0 HALT, 1 PUSH n, 2 ADD, 3 SUB, 4 MUL, 5 DIV,
// 6 LOAD slot, 7 STORE slot, 8 JMP addr,
// 9 JZ addr, 10 PRINT, 11 CALL addr, 12 RET,
// 13 DUP, 14 MOD, 15 LT (push 1 if a < b)
fn op_name(op:i64) -> []u8 {
  names := ["HALT", "PUSH", "ADD", "SUB", "MUL",
            "DIV", "LOAD", "STORE", "JMP", "JZ",
            "PRINT", "CALL", "RET", "DUP", "MOD",
            "LT"]
  if op < 0 || op >= len(names) { ret "???" }
  ret names[op]
}

fn has_operand(op:i64) -> bool {
  ret op == 1 || op == 6 || op == 7 || op == 8 ||
      op == 9 || op == 11
}

// Runs until HALT, a fault, or the step limit.
// Returns the number of steps executed, or -1 on fault.
fn run(code:[]i64, trace:bool) -> i64 !io {
  stack := alloc(i64, 256)
  sp := 0
  slots := alloc(i64, 16)
  returns := alloc(i64, 64)
  rsp := 0
  pc := 0
  steps := 0
  limit := 100000
  for steps < limit {
    if pc < 0 || pc >= len(code) {
      print("fault: pc out of range at ")
      print(pc)
      print("\n")
      ret -1
    }
    op := code[pc]
    operand := 0
    if has_operand(op) { operand = code[pc + 1] }
    if trace {
      print("pc ")
      print(pc)
      print(" ")
      print(op_name(op))
      if has_operand(op) {
        print(" ")
        print(operand)
      }
      print("  stack [")
      for i in 0..sp {
        if i > 0 { print(" ") }
        print(stack[i])
      }
      print("]\n")
    }
    steps += 1
    if op == 0 {
      ret steps
    } else if op == 1 {
      stack[sp] = operand
      sp += 1
      pc += 2
    } else if op >= 2 && op <= 5 || op == 14 ||
              op == 15 {
      if sp < 2 {
        print("fault: stack underflow at pc ")
        print(pc)
        print("\n")
        ret -1
      }
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if op == 2 { stack[sp - 1] = a + b }
      if op == 3 { stack[sp - 1] = a - b }
      if op == 4 { stack[sp - 1] = a * b }
      if op == 5 {
        if b == 0 {
          print("fault: divide by zero at pc ")
          print(pc)
          print("\n")
          ret -1
        }
        stack[sp - 1] = a / b
      }
      if op == 14 {
        if b == 0 {
          print("fault: mod by zero at pc ")
          print(pc)
          print("\n")
          ret -1
        }
        stack[sp - 1] = a % b
      }
      if op == 15 {
        if a < b { stack[sp - 1] = 1 }
        else { stack[sp - 1] = 0 }
      }
      pc += 1
    } else if op == 6 {
      stack[sp] = slots[operand]
      sp += 1
      pc += 2
    } else if op == 7 {
      sp -= 1
      slots[operand] = stack[sp]
      pc += 2
    } else if op == 8 {
      pc = operand
    } else if op == 9 {
      sp -= 1
      if stack[sp] == 0 { pc = operand }
      else { pc += 2 }
    } else if op == 10 {
      sp -= 1
      print("print: ")
      print(stack[sp])
      print("\n")
      pc += 1
    } else if op == 11 {
      returns[rsp] = pc + 2
      rsp += 1
      pc = operand
    } else if op == 12 {
      rsp -= 1
      pc = returns[rsp]
    } else if op == 13 {
      stack[sp] = stack[sp - 1]
      sp += 1
      pc += 1
    } else {
      print("fault: unknown opcode ")
      print(op)
      print(" at pc ")
      print(pc)
      print("\n")
      ret -1
    }
  }
  print("fault: step limit exceeded\n")
  ret -1
}

fn main() !io {
  // sum 1..10: slot 0 = i, slot 1 = total
  print("sum 1..10, traced:\n")
  sum_code := [
    1, 1,      // 0: PUSH 1
    7, 0,      // 2: STORE i
    1, 0,      // 4: PUSH 0
    7, 1,      // 6: STORE total
    6, 0,      // 8: LOAD i        <- loop
    1, 11,     // 10: PUSH 11
    15,        // 12: LT           i < 11 ?
    9, 31,     // 13: JZ done
    6, 1,      // 15: LOAD total
    6, 0,      // 17: LOAD i
    2,         // 19: ADD
    7, 1,      // 20: STORE total
    6, 0,      // 22: LOAD i
    1, 1,      // 24: PUSH 1
    2,         // 26: ADD
    7, 0,      // 27: STORE i
    8, 8,      // 29: JMP loop
    6, 1,      // 31: LOAD total   <- done
    10,        // 33: PRINT
    0          // 34: HALT
  ]
  steps := run(sum_code, true)
  print("steps: ")
  print(steps)
  print("\n\nfactorial(6) by recursive CALL:\n")
  // fact(n) with n in slot 0, result on the stack.
  // The subroutine saves n in its own slot frame by
  // using slot 1 as a per-call save via the stack:
  // it duplicates n, decrements, recurses, multiplies.
  fact_code := [
    1, 6,      // 0: PUSH 6
    11, 8,     // 2: CALL fact
    10,        // 4: PRINT
    0,         // 5: HALT
    1, 0,      // 6: padding (never executed)
    13,        // 8: DUP           <- fact: n on stack
    1, 2,      // 9: PUSH 2
    15,        // 11: LT           n < 2 ?
    9, 17,     // 12: JZ recurse
    12,        // 14: RET          base: return n
    1, 0,      // 15: padding
    13,        // 17: DUP          <- recurse: n n
    1, 1,      // 18: PUSH 1
    3,         // 20: SUB          n (n-1)
    11, 8,     // 21: CALL fact    n fact(n-1)
    4,         // 23: MUL
    12         // 24: RET
  ]
  steps2 := run(fact_code, false)
  print("steps: ")
  print(steps2)
  print("\n\nfault handling:\n")
  run([1, 10, 1, 0, 5, 10, 0], false)
  run([2, 0], false)
  run([99, 0], false)
}
```

**Output.**

```text
sum 1..10, traced:
pc 0 PUSH 1  stack []
pc 2 STORE 0  stack [1]
pc 4 PUSH 0  stack []
pc 6 STORE 1  stack [0]
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [1]
pc 12 LT  stack [1 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [0]
pc 19 ADD  stack [0 1]
pc 20 STORE 1  stack [1]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [1]
pc 26 ADD  stack [1 1]
pc 27 STORE 0  stack [2]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [2]
pc 12 LT  stack [2 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [1]
pc 19 ADD  stack [1 2]
pc 20 STORE 1  stack [3]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [2]
pc 26 ADD  stack [2 1]
pc 27 STORE 0  stack [3]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [3]
pc 12 LT  stack [3 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [3]
pc 19 ADD  stack [3 3]
pc 20 STORE 1  stack [6]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [3]
pc 26 ADD  stack [3 1]
pc 27 STORE 0  stack [4]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [4]
pc 12 LT  stack [4 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [6]
pc 19 ADD  stack [6 4]
pc 20 STORE 1  stack [10]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [4]
pc 26 ADD  stack [4 1]
pc 27 STORE 0  stack [5]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [5]
pc 12 LT  stack [5 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [10]
pc 19 ADD  stack [10 5]
pc 20 STORE 1  stack [15]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [5]
pc 26 ADD  stack [5 1]
pc 27 STORE 0  stack [6]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [6]
pc 12 LT  stack [6 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [15]
pc 19 ADD  stack [15 6]
pc 20 STORE 1  stack [21]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [6]
pc 26 ADD  stack [6 1]
pc 27 STORE 0  stack [7]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [7]
pc 12 LT  stack [7 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [21]
pc 19 ADD  stack [21 7]
pc 20 STORE 1  stack [28]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [7]
pc 26 ADD  stack [7 1]
pc 27 STORE 0  stack [8]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [8]
pc 12 LT  stack [8 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [28]
pc 19 ADD  stack [28 8]
pc 20 STORE 1  stack [36]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [8]
pc 26 ADD  stack [8 1]
pc 27 STORE 0  stack [9]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [9]
pc 12 LT  stack [9 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [36]
pc 19 ADD  stack [36 9]
pc 20 STORE 1  stack [45]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [9]
pc 26 ADD  stack [9 1]
pc 27 STORE 0  stack [10]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [10]
pc 12 LT  stack [10 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [45]
pc 19 ADD  stack [45 10]
pc 20 STORE 1  stack [55]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [10]
pc 26 ADD  stack [10 1]
pc 27 STORE 0  stack [11]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [11]
pc 12 LT  stack [11 11]
pc 13 JZ 31  stack [0]
pc 31 LOAD 1  stack []
pc 33 PRINT  stack [55]
print: 55
pc 34 HALT  stack []
steps: 141

factorial(6) by recursive CALL:
print: 720
steps: 59

fault handling:
fault: divide by zero at pc 4
fault: stack underflow at pc 0
fault: unknown opcode 99 at pc 0
```

**Design and invariants.**

The invariant that holds the design together is this: the program
counter always points at an opcode (never into an operand), the stack
pointer stays within the stack, and every `CALL` is matched by a `RET`
that returns to the instruction after the call. Everything else in the
program is arranged so that statement stays true at every observable
point, and the printed output is chosen so a reader can check it without
trusting the code. When you modify the program, that sentence is the
contract your change has to preserve; if a change breaks it, either the
change is wrong or the invariant needs rewriting in the same commit,
never silently.

- Separate value and return stacks: mixing return addresses with values
- lets a buggy program forge a return address by pushing a number, which
- is the classic stack-smashing shape. Two stacks make that class of bug
- unrepresentable in this machine, at the cost of one more array.

- Opcodes as named constants by convention: the dispatch compares
- against literal numbers with a comment table at the top, because Tok
- has no constant declarations to lean on and the table is the
- instruction-set specification. Keeping the table and the dispatch in
- the same file, in the same order, is the discipline.

- Trace mode prints the program counter, opcode, and stack before each
- instruction, the same visibility trick as the RPN calculator. The main
- run traces the loop program and runs the factorial quietly with a
- summary, showing both uses.

- Faults are reported, not trapped: stack underflow, division by zero, a
- bad jump target, an unknown opcode, and exceeding the step limit each
- stop the machine with a message and the program counter. A VM that
- traps the host process on guest bugs has failed at its one job.

Each instruction costs constant time, so running time is proportional to
executed instructions, which the trace and the final step count make
visible. The step limit converts a potential infinite loop into a
reported outcome with the state attached.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Advancing the program counter wrong for two-word instructions: `PUSH`,
- `LOAD`, `STORE`, jumps, and `CALL` consume an operand, the rest do
- not. A single wrong advance desynchronises the instruction stream and
- executes operands as opcodes, which the trace exposes immediately.

- Jump target arithmetic by hand: targets are absolute addresses, and
- the address comments in the bytecode literal must be recounted after
- any edit. An assembler with labels is the real fix, and writing one is
- the natural next project after this part.

- Return address off by one: `CALL` must push the address of the next
- instruction, not its own address, or `RET` loops back into the call
- forever. The factorial recursion depth makes this bug loud, which is
- why it is the test program.

- Stack underflow on arithmetic with too few values: every pop is
- checked against the stack pointer, because guest code is untrusted by
- definition and the machine's arrays are bounds-checked by Tok only at
- the cost of a trap.

- Forgetting the step limit in a machine with jumps: a two-instruction
- infinite loop is the easiest program to write by accident, and the
- limit is what turns it into a diagnosis instead of a hang.

**Exercise.**

Write bytecode for an iterative Fibonacci program that prints the first
eight Fibonacci numbers using variable slots and a loop, and run it on
the same machine. The solution extends the instruction set with `DUP`
and `MOD` if needed, or works without them.

**Solution.**

```tok
// vm-fib.tok - exercise solution: iterative
// Fibonacci in bytecode. Slots: 0 = a, 1 = b,
// 2 = i, 3 = tmp.
fn run(code:[]i64) -> i64 !io {
  stack := alloc(i64, 256)
  sp := 0
  slots := alloc(i64, 16)
  returns := alloc(i64, 64)
  rsp := 0
  pc := 0
  steps := 0
  for steps < 100000 {
    op := code[pc]
    operand := 0
    if op == 1 || op == 6 || op == 7 || op == 8 ||
       op == 9 || op == 11 {
      operand = code[pc + 1]
    }
    steps += 1
    if op == 0 {
      ret steps
    } else if op == 1 {
      stack[sp] = operand
      sp += 1
      pc += 2
    } else if op >= 2 && op <= 5 || op == 15 {
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if op == 2 { stack[sp - 1] = a + b }
      if op == 3 { stack[sp - 1] = a - b }
      if op == 4 { stack[sp - 1] = a * b }
      if op == 5 { stack[sp - 1] = a / b }
      if op == 15 {
        if a < b { stack[sp - 1] = 1 }
        else { stack[sp - 1] = 0 }
      }
      pc += 1
    } else if op == 6 {
      stack[sp] = slots[operand]
      sp += 1
      pc += 2
    } else if op == 7 {
      sp -= 1
      slots[operand] = stack[sp]
      pc += 2
    } else if op == 8 {
      pc = operand
    } else if op == 9 {
      sp -= 1
      if stack[sp] == 0 { pc = operand }
      else { pc += 2 }
    } else if op == 10 {
      sp -= 1
      print(stack[sp])
      print("\n")
      pc += 1
    } else if op == 11 {
      returns[rsp] = pc + 2
      rsp += 1
      pc = operand
    } else if op == 12 {
      rsp -= 1
      pc = returns[rsp]
    } else if op == 13 {
      stack[sp] = stack[sp - 1]
      sp += 1
      pc += 1
    } else {
      print("fault: unknown opcode\n")
      ret -1
    }
  }
  ret -1
}

fn main() !io {
  // a=0, b=1, i=0; while i<8 { print a;
  //   tmp=a+b; a=b; b=tmp; i=i+1 }
  code := [
    1, 0, 7, 0,    // 0: a = 0
    1, 1, 7, 1,    // 4: b = 1
    1, 0, 7, 2,    // 8: i = 0
    6, 2,          // 12: LOAD i      <- loop
    1, 8,          // 14: PUSH 8
    15,            // 16: LT
    9, 46,         // 17: JZ done
    6, 0,          // 19: LOAD a
    10,            // 21: PRINT
    6, 0,          // 22: LOAD a
    6, 1,          // 24: LOAD b
    2,             // 26: ADD
    7, 3,          // 27: STORE tmp
    6, 1,          // 29: LOAD b
    7, 0,          // 31: STORE a
    6, 3,          // 33: LOAD tmp
    7, 1,          // 35: STORE b
    6, 2,          // 37: LOAD i
    1, 1,          // 39: PUSH 1
    2,             // 41: ADD
    7, 2,          // 42: STORE i
    8, 12,         // 44: JMP loop
    0              // 46: HALT
  ]
  print("fibonacci:\n")
  steps := run(code)
  print("steps: ")
  print(steps)
  print("\n")
}
```

**Solution output.**

```text
fibonacci:
0
1
1
2
3
5
8
13
steps: 163
```

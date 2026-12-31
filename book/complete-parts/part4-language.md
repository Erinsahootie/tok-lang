## Part IV: The language in depth

Parts I to III gave you the whole language in outline: values,
functions, loops, slices, and printing. This part slows down. Each of
the twenty units below takes one idea that working Tok programs lean on
every day -- a struct, an error value, a closure, the arena, a promise
-- and works it properly: a complete program you can compile as it
stands, the exact output it prints, a discussion of why the program is
shaped the way it is, the pitfalls that bite in practice, and an
exercise with a worked solution. Read them in order if you can; later
units quietly reuse the tools of earlier ones, and the last two units,
on promises, assume you are comfortable with everything before them.

Every `tok` block in this part is a complete program with its own
`main`, and every one was compiled for x86-64 and run to capture the
output printed beneath it; the two promise units were additionally
compiled with `--prove`, so their clauses are not decoration but checked
mathematics. Compile any block the same way: save it as `prog.tok`, run
`python3 tokc.py prog.tok --target x86_64 --exe -o prog`, then run
`./prog.elf`. Where a unit is about a concept that a single file cannot
literally contain -- modules spread over files, data living in real
files on disk -- the runnable program is an honest single-file analogue
and the prose says exactly what changes when you step up to the real
thing. Nothing here depends on files already on your disk, on the
network, on the clock, or on chance: run any program twice and you get
the same bytes twice.

### Unit 1: Structs: naming a bundle of values

A struct is Tok's way of saying that several values travel together and
mean something together. A book has a title, a page count, and a price;
passing those as three loose arguments everywhere invites the classic
accident of swapping two `i64`s and having the compiler shrug, because
as far as it is concerned one integer is much like another. Declaring
`struct Book { title:[]u8, pages:i64, price:i64 }` gives the bundle a
name and gives each part a name, and from then on the compiler checks
that you build books out of the right pieces and read the pieces you
meant to read. That is the whole idea, and it is most of what people
mean by data modelling in a small language.

Two facts about Tok structs shape every program that uses them. First, a
struct is a value: assigning one to a new variable copies the fields, so
the copy can be changed without touching the original. The copy is
shallow -- a `[]u8` field copies the slice header (pointer and length),
not the bytes -- but the fields themselves are independent. Second,
there are no methods and no hidden state. Functions that operate on a
`Book` are plain functions taking a `Book`, which keeps the effect
marker honest: a function that prints a book says `!io` in its
signature, and a function that merely adds up pages does not. The
program below builds a small shelf, copies a book to show the copy is
independent, and answers questions about the shelf with pure functions.

```tok
// A shelf of books: struct values, copies, and a slice of structs.
struct Book { title:[]u8, pages:i64, price:i64 }  // price in cents

fn describe(b:Book) !io {
  print(b.title)
  print(": ")
  print(b.pages)
  print(" pages, ")
  print(b.price)
  print(" cents\n")
}

fn total_pages(shelf:[]Book) -> i64 {
  total := 0
  for b in shelf { total += b.pages }
  ret total
}

fn longest(shelf:[]Book) -> Book {
  best := shelf[0]
  for b in shelf {
    if b.pages > best.pages { best = b }
  }
  ret best
}

fn main() !io {
  shelf := alloc(Book, 3)
  shelf[0] = Book{title:"Tok in Practice", pages:212, price:2900}
  shelf[1] = Book{title:"Arenas for Fun", pages:148, price:1900}
  shelf[2] = Book{title:"The Long Compiler", pages:640, price:5400}
  for b in shelf { describe(b) }

  // A struct assignment copies the fields. Editing the copy
  // leaves the original alone.
  draft := shelf[0]
  draft.pages = 999
  draft.title = "Tok in Practice, 2nd ed"
  print("copy pages=")
  print(draft.pages)
  print(" original pages=")
  print(shelf[0].pages)
  print("\n")

  print("total pages=")
  print(total_pages(shelf))
  print(" longest=")
  print(longest(shelf).title)
  print("\n")
}
```

```text
Tok in Practice: 212 pages, 2900 cents
Arenas for Fun: 148 pages, 1900 cents
The Long Compiler: 640 pages, 5400 cents
copy pages=999 original pages=212
total pages=1000 longest=The Long Compiler
```

**Discussion.**

Notice how the shelf is built. `alloc(Book, 3)` asks the arena for three
`Book` values in a row and hands back a `[]Book` slice; each slot starts
zero-filled, and the program then overwrites each slot with a struct
literal. A struct literal names every field, in any order, and the
compiler rejects a literal that forgets one -- there is no notion of a
half-built book drifting around with a garbage page count. This all-
fields-or-nothing rule feels strict for about a day, and then it starts
catching exactly the bugs it exists to catch, especially when you add a
field to a struct months later and every construction site lights up
until it supplies the new field.

The copy demonstration is the heart of the unit. `draft := shelf[0]`
does not create a second name for the same book; it copies the three
fields into a new value. Setting `draft.pages` and `draft.title`
therefore cannot reach back into the shelf, and the output proves it:
the copy reports 999 pages while the shelf still reports 212. Compare
that with the slice field inside: had the program written through
`draft.title[0]`, it would have modified bytes shared with the original,
because copying a slice copies only the header. Value semantics for the
struct, shared storage for what its slice fields point at -- hold both
halves of that sentence at once and struct behaviour never surprises
you.

`longest` returns a whole `Book`, not an index or a pointer, and `main`
reads `.title` straight off the returned value. Returning structs by
value is ordinary Tok: small structs travel in registers, larger ones
through a hidden result pointer the compiler arranges, and either way
your source says the same thing. This is worth internalising because it
removes a whole category of design pressure found in C-like languages,
where returning a struct feels expensive and people reach for out-
parameters and pointers. In Tok, if a function computes a book, it
returns a book.

The functions also show the effect discipline doing quiet work.
`describe` carries `!io` because it prints; `total_pages` and `longest`
do not, and the compiler would reject a stray `print` inside them. When
you read a signature you know whether the function can touch the outside
world, and when you test the pure functions you know their answers
depend only on their arguments. Structs give data a shape; effects give
behaviour a shape; together they make a program's outline readable from
its signatures alone, which is exactly the property a token-lean
language for AI authors wants to preserve.

Finally, note what is absent: no constructor ceremony, no getters, no
privacy. Fields are read and written directly, `b.pages`, because in a
language with one way to do each thing, a field access is the way. If an
invariant must hold -- pages never negative, say -- you enforce it in
the functions that build and modify books, or, as Unit 19 shows, you
state it as a promise and let the compiler prove it. The struct itself
stays a plain, honest bundle.

**Pitfalls.**

- Forgetting a field in a struct literal is a compile error, not a zero.
  That is deliberate; write every field, even when the value is `0` or
  `""`, so a reader can see the choice was made.
- Copying a struct copies slice headers, not the underlying bytes. Two
  books can share one title buffer; writing through one title changes
  the other. Copy the bytes into a fresh `alloc(u8, n)` when you need
  true independence.
- `alloc(Book, 3)` zero-fills the slots, so an unfilled slot is a book
  with an empty title and zero pages, not a trap. If a shelf might have
  holes, track how many slots are live, as the growable buffer in Unit
  16 does.
- Field order in a literal may differ from declaration order, but keep
  them the same anyway. The next reader -- often you, or an AI spending
  tokens -- should not have to reorder fields mentally at every
  construction site.
- There is no struct equality shortcut to lean on for bundles containing
  slices; compare the fields that matter, explicitly, so the meaning of
  'same book' is written down rather than assumed.

**Exercise.**

Define a `Reading` struct with a sensor name (`[]u8`) and a temperature
in tenths of a degree (`i64`, so 215 means 21.5). Build a slice of four
readings, print each as `name=tenths`, then print the average tenths
(integer division is fine) and the name of the hottest sensor. Change a
copy of the first reading and show the slice is unaffected.

**Solution.**

```tok
// Exercise solution: sensor readings as struct values.
struct Reading { sensor:[]u8, tenths:i64 }

fn main() !io {
  rs := alloc(Reading, 4)
  rs[0] = Reading{sensor:"roof", tenths:215}
  rs[1] = Reading{sensor:"cellar", tenths:142}
  rs[2] = Reading{sensor:"attic", tenths:301}
  rs[3] = Reading{sensor:"porch", tenths:198}
  total := 0
  hot := rs[0]
  for r in rs {
    print(r.sensor)
    print("=")
    print(r.tenths)
    print("\n")
    total += r.tenths
    if r.tenths > hot.tenths { hot = r }
  }
  print("average=")
  print(total / len(rs))
  print(" hottest=")
  print(hot.sensor)
  print("\n")
  copy := rs[0]
  copy.tenths = -400
  print("copy=")
  print(copy.tenths)
  print(" stored=")
  print(rs[0].tenths)
  print("\n")
}
```

```text
roof=215
cellar=142
attic=301
porch=198
average=214 hottest=attic
copy=-400 stored=215
```

### Unit 2: Nested structs: structures inside structures

Real data nests. A window has a position and a size, and each of those
is itself a pair of numbers with a meaning of its own. Tok lets a struct
field be another struct, so `Window` can hold an `origin:Point` and a
`size:Size`, and field access chains naturally: `w.origin.x` is the x
coordinate of the window's origin. Nesting is not a special feature
layered on top of structs; it is the same value semantics applied
recursively. Copying a window copies its origin and size along with it,
and editing the copy's nested fields leaves the original window exactly
where it was.

The design question nesting raises is where to draw the boundaries. A
`Point` that appears in windows, sprites, and mouse events deserves to
be its own struct with its own helper functions, written once. A pair of
numbers that only ever means 'this window's size' might still deserve a
`Size` type, because `area(size)` reads better than `area(w, h)` and
cannot be called with the arguments swapped. The program below builds a
small desktop of nested windows, moves one by returning a moved copy,
and tests whether a point falls inside a window -- the three operations
every windowing system, including the ones in this project's own
history, ends up writing.

```tok
// Windows made of points and sizes: nesting and chained access.
struct Point { x:i64, y:i64 }
struct Size { w:i64, h:i64 }
struct Window { title:[]u8, origin:Point, size:Size }

fn area(w:Window) -> i64 { ret w.size.w * w.size.h }

fn moved(w:Window, dx:i64, dy:i64) -> Window {
  out := w
  out.origin.x += dx
  out.origin.y += dy
  ret out
}

fn contains(w:Window, p:Point) -> bool {
  ret p.x >= w.origin.x && p.x < w.origin.x + w.size.w &&
      p.y >= w.origin.y && p.y < w.origin.y + w.size.h
}

fn show(w:Window) !io {
  print(w.title)
  print(" at (")
  print(w.origin.x)
  print(",")
  print(w.origin.y)
  print(") ")
  print(w.size.w)
  print("x")
  print(w.size.h)
  print(" area=")
  print(area(w))
  print("\n")
}

fn main() !io {
  editor := Window{title:"editor",
                   origin:Point{x:10, y:20},
                   size:Size{w:800, h:600}}
  term := Window{title:"terminal",
                 origin:Point{x:820, y:20},
                 size:Size{w:640, h:600}}
  show(editor)
  show(term)

  dragged := moved(editor, 5, -5)
  print("after drag: ")
  show(dragged)
  print("original still: ")
  show(editor)

  click := Point{x:100, y:100}
  print("click in editor=")
  print(contains(editor, click))
  print(" click in terminal=")
  print(contains(term, click))
  print("\n")
  edge := Point{x:810, y:20}
  print("right edge in editor=")
  print(contains(editor, edge))
  print("\n")
}
```

```text
editor at (10,20) 800x600 area=480000
terminal at (820,20) 640x600 area=384000
after drag: editor at (15,15) 800x600 area=480000
original still: editor at (10,20) 800x600 area=480000
click in editor=true click in terminal=false
right edge in editor=false
```

**Discussion.**

Chained access like `out.origin.x += dx` deserves a moment of attention,
because in some languages it is a trap: if `origin` were returned by
value from a getter, the `+=` would modify a temporary and vanish. In
Tok there are no getters; `out.origin` names a place inside the `out`
value, and `out.origin.x` names a place inside that, so the compound
assignment updates the nested field in place. The same holds through
slices: `shelf[0].pages += 1` edits the stored book, while `b :=
shelf[0]` followed by `b.pages += 1` edits only the copy. Knowing
whether you hold a place or a copy is the whole skill, and Tok makes it
visible in the syntax.

`moved` shows the functional style nesting encourages: take a window,
copy it, adjust the copy's origin, return the copy. The caller decides
whether to keep the result, and the original is untouched either way,
which the output demonstrates by showing the editor back at (10,20)
after the drag. This copy-and-return pattern is cheap for small structs
and, more importantly, it is easy to reason about -- there is exactly
one place where the new value is built. When a struct grows large or a
hot loop copies it millions of times, you can switch to mutating through
a slice slot; until then, prefer the version you can prove correct by
reading it.

`contains` encodes a convention worth stating out loud: the left and top
edges are inside, the right and bottom edges are outside. A window at
x=10 with width 800 covers columns 10 through 809, so the point at x=810
is not inside, as the last line of output confirms. Half-open intervals
like this are the same convention as `for i in 0..n` and slice indexing,
and using one convention everywhere means adjacent windows tile without
overlap or gaps: the terminal starts at 820, the editor ends at 810, and
the ten columns between them belong to neither, which is a gap you chose
rather than an overlap you got by accident.

Layout is worth a sentence too. Tok structs use C layout: fields in
declaration order, each aligned to its natural alignment, padding where
needed. A `Point` is sixteen bytes, a `Size` is sixteen, and a `Window`
is a slice header plus two nested structs. You rarely need the numbers,
but when you pass structs toward C through `addr`, or wonder why a slice
of a million windows costs the memory it does, the answer is the obvious
one: the fields, in order, with no hidden header, vtable, or reference
count. Nesting adds no indirection; `w.origin.x` is an offset from `w`,
not a pointer chase.

When should you nest, and when should you flatten? Nest when the inner
bundle has its own name in the problem -- a point, a size, an address, a
date -- or when the same bundle appears in several outer structs.
Flatten when the inner fields are meaningless apart, because every level
of nesting adds a dot to every access, and dots are tokens too. The test
is reading the access aloud: 'the window's origin's x' is a phrase a
human would say, so the nesting earns its keep.

**Pitfalls.**

- `b := shelf[0]; b.pages += 1` edits a copy. To edit the stored
  element, assign through the slot: `shelf[0].pages += 1`. This is the
  single most common struct surprise; the syntax tells you which you are
  doing.
- Half-open edges: `x < origin.x + size.w`, not `<=`. The inclusive
  version makes neighbouring windows overlap by one column and double-
  counts clicks.
- Deep nesting (`a.b.c.d.e`) usually means a boundary was drawn in the
  wrong place. Extract a helper that takes the inner struct, or flatten.
- A nested struct field is copied with the outer struct, but a slice
  field inside the nested struct still shares its bytes. Value semantics
  recurse through structs, not through slices.
- Struct literals must supply nested fields as whole values:
  `origin:Point{x:10, y:20}`, not `origin.x:10`. Build the inner value,
  then place it.

**Exercise.**

Model an order: an `Address` struct (city, postcode as `i64`), a
`Customer` struct (name, address), and an `Order` struct (customer,
items count, total cents). Print a summary line for one order, then
produce a copy shipped to a different city and show the original
customer's city is unchanged.

**Solution.**

```tok
// Exercise solution: customer and address nested in an order.
struct Address { city:[]u8, postcode:i64 }
struct Customer { name:[]u8, home:Address }
struct Order { buyer:Customer, items:i64, total:i64 }

fn show(o:Order) !io {
  print(o.buyer.name)
  print(" of ")
  print(o.buyer.home.city)
  print(" ")
  print(o.buyer.home.postcode)
  print(": ")
  print(o.items)
  print(" items, ")
  print(o.total)
  print(" cents\n")
}

fn main() !io {
  order := Order{
    buyer:Customer{name:"Ada",
                   home:Address{city:"Leeds", postcode:12345}},
    items:3, total:4599}
  show(order)
  rerouted := order
  rerouted.buyer.home.city = "York"
  rerouted.buyer.home.postcode = 23456
  print("rerouted: ")
  show(rerouted)
  print("original: ")
  show(order)
}
```

```text
Ada of Leeds 12345: 3 items, 4599 cents
rerouted: Ada of York 23456: 3 items, 4599 cents
original: Ada of Leeds 12345: 3 items, 4599 cents
```

### Unit 3: Enums and match: one of several shapes

Some values are not bundles but choices. A shape is a circle with a
radius, or a rectangle with a size, or nothing at all; a token is a
number, a plus sign, or the end of input. An enum declares exactly those
alternatives, each optionally carrying a payload, and `match` is how you
take an enum value apart. The pairing is the point: because the compiler
knows the full list of variants, a `match` must handle every one of
them, so adding a new variant later turns every incomplete `match` into
a compile error pointing at the places that need a decision. That
exhaustiveness check is one of the highest-value features in the
language, and it costs no runtime anything.

Variants are constructed as `Shape.Circle(3)` and matched as `Circle(r)
=> r * r`, with the payload bound to a fresh name in that arm. A `match`
is an expression, so it can be returned, assigned, or printed directly,
and every arm must produce the same type. The program below measures and
names a mixed bag of shapes, including the empty shape that exists
precisely so 'no shape here' is a value you handle rather than a null
you forget.

```tok
// Shapes as an enum: variants with payloads, exhaustive match.
struct Size { w:i64, h:i64 }
enum Shape { Circle(i64), Rect(Size), Triangle(i64), Empty }

fn area(s:Shape) -> i64 {
  // Circle area is r*r (pi dropped: this is about match, and
  // integer areas keep the output exact). Triangle: base*base/2.
  ret match s {
    Circle(r) => r * r,
    Rect(z) => z.w * z.h,
    Triangle(b) => b * b / 2,
    Empty => 0
  }
}

fn name(s:Shape) -> []u8 {
  ret match s {
    Circle(r) => "circle",
    Rect(z) => "rect",
    Triangle(b) => "triangle",
    Empty => "empty"
  }
}

fn main() !io {
  shapes := alloc(Shape, 5)
  shapes[0] = Shape.Circle(3)
  shapes[1] = Shape.Rect(Size{w:4, h:5})
  shapes[2] = Shape.Triangle(6)
  shapes[3] = Shape.Empty
  shapes[4] = Shape.Circle(10)
  total := 0
  empties := 0
  for s in shapes {
    print(name(s))
    print(" area=")
    print(area(s))
    print("\n")
    total += area(s)
    empties += match s {
      Empty => 1,
      Circle(r) => 0,
      Rect(z) => 0,
      Triangle(b) => 0
    }
  }
  print("total=")
  print(total)
  print(" empties=")
  print(empties)
  print("\n")
}
```

```text
circle area=9
rect area=20
triangle area=18
empty area=0
circle area=100
total=147 empties=1
```

**Discussion.**

Read `area` slowly, because it contains the whole enum story in eight
lines. The scrutinee `s` is examined once; exactly one arm runs; the
payload of the matching variant is bound (`r`, `z`, `b`) for that arm
only; and the arm's expression becomes the value of the whole `match`,
which the function returns. There is no fall-through, no default arm
quietly swallowing cases you forgot, and no way to read a payload that
is not there -- `r` simply does not exist in the `Rect` arm. Compare the
C pattern this replaces: a tag field, a union, and a `switch` where
reading the wrong union member compiles fine and corrupts quietly. Tok's
enum is that pattern with the compiler standing guard.

Exhaustiveness is the feature to lean on as programs grow. Suppose next
month shapes gain a `Square(i64)` variant. The moment you add it to the
enum declaration, `area`, `name`, and the counting match in `main` all
stop compiling, each error naming the missing variant. You then make
three small, informed decisions instead of hunting through the codebase
hoping you found every `if tag == ...` chain. This is why experienced
Tok programmers model choices as enums early, even when two variants
would do today: the enum is a list of decisions the compiler will re-ask
you about whenever the list changes.

The `Empty` variant deserves its own paragraph, because it replaces a
family of bad habits: sentinel values like radius -1, null pointers, and
separate boolean flags that can disagree with the data. `Empty` is a
shape you can store in the slice, pass to `area`, and count, and every
consumer must say what it means for them. The counting match in `main`
shows the idiom for 'only one variant matters here': return 1 for that
variant and 0 for the rest, listing the rest explicitly. It is a few
more tokens than a wildcard would be, and in exchange, adding a variant
forces you to decide whether the new shape counts as empty too. Usually
it should not, and the compiler just saved you from silently deciding
that it does.

Payloads can be any type, including structs, as `Rect(Size)` shows, and
including slices and other enums. What a payload cannot be, directly, is
the enum itself -- a `Tree` variant carrying a `Tree` would be
infinitely large, and Tok has no pointer type to break the cycle with.
The Tok answer is the subject of the next unit: store the nodes in a
slice and let variants carry indices into it. That pattern turns out to
have advantages beyond necessity, but it starts here, with the honest
fact that an enum value has a fixed size: a tag plus room for its
largest payload.

Finally, note that `name` matches on the same value and ignores the
payloads it binds. Binding a name you do not use is fine and keeps the
arm shaped like the variant it handles, which reads well. When a payload
is genuinely irrelevant in every arm, that is a hint the variant may not
need to carry it -- data that nobody reads is weight, in tokens and in
thought.

**Pitfalls.**

- Omitting a variant from a `match` is a compile error. Do not fight it
  by merging variants; add the arm and make the decision the compiler is
  asking for.
- All arms of a `match` expression must agree on type. Returning `r * r`
  in one arm and `"big"` in another is rejected, which is what makes
  `match` safe to use as a value.
- Construct with the qualified name, `Shape.Circle(3)`, but match with
  the bare variant, `Circle(r)`. Mixing the two spellings up is the most
  common first-day enum error.
- A payload binding exists only inside its arm. Referring to `r` after
  the `match` is an unknown-name error, by design.
- Do not encode 'missing' as a magic payload like `Circle(-1)`. Add an
  `Empty`-style variant so every consumer handles the case explicitly.

**Exercise.**

Define a `Token` enum with variants `Num(i64)`, `Plus`, `Times`, and
`End`. Put the tokens for `3 + 4 * 5` in a slice, then walk it with a
tiny evaluator that keeps a running value and a pending operation,
printing the final result. (Left-to-right evaluation, no precedence: the
answer is 35.)

**Solution.**

```tok
// Exercise solution: a token enum and a left-to-right evaluator.
enum Token { Num(i64), Plus, Times, End }

fn main() !io {
  toks := alloc(Token, 6)
  toks[0] = Token.Num(3)
  toks[1] = Token.Plus
  toks[2] = Token.Num(4)
  toks[3] = Token.Times
  toks[4] = Token.Num(5)
  toks[5] = Token.End
  value := 0
  pending := 0  // 0 = set, 1 = add, 2 = multiply
  for t in toks {
    match t {
      Num(n) => {
        if pending == 1 { value += n }
        else if pending == 2 { value *= n }
        else { value = n }
        pending = 0
      },
      Plus => { pending = 1 },
      Times => { pending = 2 },
      End => { print("result=") }
    }
  }
  print(value)
  print("\n")
}
```

```text
result=35
```

### Unit 4: Recursive data via indices: trees without pointers

Tok has no pointer type you can name, so the classic linked structures
of C -- a node pointing at the next node -- need a different spelling.
The Tok spelling is indices: keep every node in one slice, and let a
node's 'left child' be the integer position of that child in the slice,
with -1 meaning 'no child'. A tree becomes a `[]Node` plus the index of
its root, a linked list becomes a `[]Cell` plus the index of its head,
and recursion walks indices instead of addresses. This is not a
workaround to apologise for. Index-based structures are how compilers,
emulators, and game engines actually store graphs, because a slice of
nodes is cache-friendly, easy to serialise, and impossible to dangle.

The program below builds a small binary tree by hand -- root 8, children
3 and 10, and a few leaves -- then computes its sum, its depth, and an
in-order listing by recursion over indices. Watch how little machinery
there is: no allocation per node, no freeing, and the whole tree can be
printed, copied, or written to a file as one flat slice whenever you
like.

```tok
// A binary tree stored flat: nodes in a slice, children as
// indices, -1 for "no child". Recursion walks indices.
struct Node { value:i64, left:i64, right:i64 }

fn sum(nodes:[]Node, at:i64) -> i64 {
  if at == -1 { ret 0 }
  ret nodes[at].value + sum(nodes, nodes[at].left) +
      sum(nodes, nodes[at].right)
}

fn depth(nodes:[]Node, at:i64) -> i64 {
  if at == -1 { ret 0 }
  l := depth(nodes, nodes[at].left)
  r := depth(nodes, nodes[at].right)
  if l > r { ret l + 1 }
  ret r + 1
}

fn inorder(nodes:[]Node, at:i64) !io {
  if at == -1 { ret }
  inorder(nodes, nodes[at].left)
  print(nodes[at].value)
  print(" ")
  inorder(nodes, nodes[at].right)
}

fn insert(nodes:[]Node, used:i64, at:i64, v:i64) -> i64 {
  // Insert v under node `at`; returns the new used count.
  // The caller guarantees spare capacity in the slice.
  if v < nodes[at].value {
    if nodes[at].left == -1 {
      nodes[used] = Node{value:v, left:-1, right:-1}
      nodes[at].left = used
      ret used + 1
    }
    ret insert(nodes, used, nodes[at].left, v)
  }
  if nodes[at].right == -1 {
    nodes[used] = Node{value:v, left:-1, right:-1}
    nodes[at].right = used
    ret used + 1
  }
  ret insert(nodes, used, nodes[at].right, v)
}

fn main() !io {
  nodes := alloc(Node, 16)
  nodes[0] = Node{value:8, left:-1, right:-1}
  used := 1
  for v in [3, 10, 1, 6, 14, 4, 7, 13] {
    used = insert(nodes, used, 0, v)
  }
  print("nodes=")
  print(used)
  print(" sum=")
  print(sum(nodes, 0))
  print(" depth=")
  print(depth(nodes, 0))
  print("\ninorder: ")
  inorder(nodes, 0)
  print("\n")
}
```

```text
nodes=9 sum=66 depth=4
inorder: 1 3 4 6 7 8 10 13 14 
```

**Discussion.**

The first thing to see is that the tree is built by insertion, not wired
up by hand. `insert` walks down from the root comparing values, and when
it finds an empty child slot it claims the next free position in the
slice (`used`), writes the new node there, and records that position in
the parent. The slice was allocated with spare capacity -- sixteen slots
for nine nodes -- and `used` tracks how many are live, exactly the
discipline the growable buffer in Unit 16 formalises. Because the in-
order walk prints the values sorted, you can see the search-tree
property holding: every value in a left subtree is smaller than its
parent, every value in a right subtree larger.

Recursion over indices reads almost identically to recursion over
pointers, with `nodes[at]` wherever C would write `node->`. The base
case is `at == -1` instead of a null check, and it is worth pausing on
how much safer the failure modes are. A corrupt index -- say 999 in a
sixteen-slot slice -- traps with a bounds error naming the index,
instead of dereferencing whatever memory happens to live at a wild
address. A cycle in the indices recurses until the stack traps, which is
a loud failure rather than silent corruption. You give up nothing in
expressiveness and you gain the property that every reference is
checkable.

The flat representation pays rent in ways that surprise people coming
from pointer languages. Copying the tree is copying a slice header and,
if you want independence, one bulk copy of the node array -- no deep-
copy traversal, no visited set. Saving the tree is writing the slice.
Comparing two trees built the same way is comparing slices element by
element. And when the tree is really a graph -- shared children, cross
edges, the control-flow graph of a compiler -- indices handle it without
any change of representation, where pointer structures need ownership
rules to say who frees a shared node. In Tok the arena owns everything
and frees nothing individually, so sharing is simply not a problem that
exists.

There is a performance angle too, and it is the reason real systems code
uses this pattern even in languages with pointers. Nodes allocated in
insertion order sit near each other in memory, so a traversal touches
cache lines that likely contain neighbouring nodes, instead of chasing
pointers to heap blocks scattered by a general allocator. The index
itself is eight bytes, the same as a pointer, so nothing is lost on
size. When you read that Tok's own compiler and the tok-ui scene graph
store their structures this way, this unit is why.

One discipline makes index structures pleasant instead of error-prone:
never let a raw index travel without its slice. Every function here
takes `nodes` and `at` together, in that order, every time. If you find
yourself passing bare indices between subsystems that hold different
slices, wrap the pair in a struct -- `struct Tree { nodes:[]Node,
root:i64, used:i64 }` -- so the pairing is enforced by the type. The
exercise uses the same pattern for a linked list, where the 'next' index
plays the role the child indices play here.

**Pitfalls.**

- -1 is a convention, not a type. Every function that follows an index
  must check for -1 first; forgetting the check traps on `nodes[-1]`,
  loudly, which is the good outcome.
- Capacity is your problem: `insert` assumes a free slot exists. Check
  `used < len(nodes)` before inserting, or grow the slice as in Unit 16.
- Indices are only meaningful for the slice they came from. An index
  into one tree used on another tree is a logic bug the compiler cannot
  see; keep slice and index together, ideally in a struct.
- Recursion depth equals tree depth. A degenerate tree built from sorted
  input is a linked list, and a million-deep recursion will trap on
  stack. Insert in a balanced order, or walk iteratively with your own
  stack slice.
- Mutating `nodes[at].left` writes through the slice and is visible to
  every holder of the header. That sharing is the point here, but
  remember it when you copy a node out with `n := nodes[at]` -- that
  copy is detached.

**Exercise.**

Build a linked list with indices: a `Cell` struct with `value` and
`next` fields, cells holding 10, 20, 30, 40 in a slice, head index 0,
last `next` equal to -1. Print the list head-to-tail, then print it in
reverse by recursion, then print the sum computed recursively.

**Solution.**

```tok
// Exercise solution: a linked list as indices into a slice.
struct Cell { value:i64, next:i64 }

fn show(cells:[]Cell, at:i64) !io {
  if at == -1 { ret }
  print(cells[at].value)
  print(" ")
  show(cells, cells[at].next)
}

fn show_rev(cells:[]Cell, at:i64) !io {
  if at == -1 { ret }
  show_rev(cells, cells[at].next)
  print(cells[at].value)
  print(" ")
}

fn total(cells:[]Cell, at:i64) -> i64 {
  if at == -1 { ret 0 }
  ret cells[at].value + total(cells, cells[at].next)
}

fn main() !io {
  cells := alloc(Cell, 4)
  cells[0] = Cell{value:10, next:1}
  cells[1] = Cell{value:20, next:2}
  cells[2] = Cell{value:30, next:3}
  cells[3] = Cell{value:40, next:-1}
  print("forward: ")
  show(cells, 0)
  print("\nreverse: ")
  show_rev(cells, 0)
  print("\nsum=")
  print(total(cells, 0))
  print("\n")
}
```

```text
forward: 10 20 30 40 
reverse: 40 30 20 10 
sum=100
```

### Unit 5: Error values: !T, ok, and err

Division by zero traps in Tok, and rightly: it is a bug, and bugs should
be loud. But 'the user typed a zero' is not a bug in your program, it is
an expected outcome your program must handle, and trapping is the wrong
response. For expected failure Tok has error values. A function
returning `!i64` returns either an `i64` wrapped as success or an `i64`
error code wrapped as failure -- one type, two cases, and the caller
cannot get at the number without first saying what happens in the
failure case. There are no exceptions, no unwinding, and no invisible
control flow: failure is a value, it travels through ordinary returns,
and it shows in the signature where a reader can see it.

You build the two cases with `ok(v)` and `err(code)`, which take their
meaning from the `!T` return type they appear in, and you take the value
apart with `match`, whose `Ok(v)` and `Err(e)` arms are exhaustive just
like enum arms. The program below wraps division and integer square root
in `!i64` functions with named error codes, then handles success and
failure at every call site. The next unit shows the `?` operator that
keeps chains of such calls readable; this unit is about the value
itself.

```tok
// Expected failure as a value: !i64 is Ok(i64) or Err(code).
err_div_zero := 1
err_negative := 2
err_too_big := 3

fn safe_div(a:i64, b:i64) -> !i64 {
  if b == 0 { ret err(err_div_zero) }
  ret ok(a / b)
}

fn isqrt(n:i64) -> !i64 {
  if n < 0 { ret err(err_negative) }
  if n > 1000000 { ret err(err_too_big) }
  r := 0
  for (r + 1) * (r + 1) <= n { r += 1 }
  ret ok(r)
}

fn report(label:[]u8, r:!i64) !io {
  print(label)
  print(match r {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  report("84/2 = ", safe_div(84, 2))
  report("84/0 = ", safe_div(84, 0))
  report("isqrt(144) = ", isqrt(144))
  report("isqrt(-9) = ", isqrt(-9))
  report("isqrt(2000000) = ", isqrt(2000000))
  // A caller that wants a fallback says so in the Err arm.
  v := match safe_div(10, 0) { Ok(x) => x, Err(e) => -1 }
  print("fallback=")
  print(v)
  print("\n")
}
```

```text
84/2 = 42
84/0 = -1
isqrt(144) = 12
isqrt(-9) = -2
isqrt(2000000) = -3
fallback=-1
```

**Discussion.**

Look at what the type buys you. `safe_div` cannot return a bare integer
that might secretly mean failure, and its callers cannot use the result
as an integer until a `match` has separated the cases. The negative
numbers in the output are `report`'s choice -- it prints `0 - e` so
failures are visible in this demo -- not a convention the language
imposes. In a real program the `Err` arm would print a message,
substitute a default, ask the user again, or pass the error upward,
which is the subject of the next unit. What it cannot do is forget: an
unhandled `!i64` used as an `i64` is a type error, and a `match` missing
the `Err` arm is an exhaustiveness error. The compiler is doing the
remembering that C programmers do with discipline and `errno` checks.

Error codes are plain `i64`s, and the program names them with globals so
call sites read as `err(err_div_zero)` instead of `err(1)`. That is the
whole error taxonomy mechanism: codes you define, documented where you
define them. It is deliberately small. A richer design -- an enum of
error kinds with payloads -- can be built by returning `!MyEnum`-shaped
results through your own struct, but most programs find that a handful
of named codes, chosen so that each one suggests a different response,
is exactly the right granularity. If two failures would be handled
identically everywhere, they are one code, however different their
causes.

Notice that `isqrt` validates before it computes, returning early with
`err` on each bad input, so the loop below the checks can assume `0 <= n
<= 1000000`. This guard-clause shape is the natural way to write `!T`
functions: reject the impossible first, then write the happy path
straight down the page without nesting. The upper bound is doing real
work too -- it keeps `(r + 1) * (r + 1)` far from overflow, and stating
it as a checked error rather than a silent assumption means a caller who
passes a huge input learns about it as a value, not as a wrapped-around
wrong answer.

Where do traps fit, then? Tok draws the line by asking who is at fault.
Indexing past the end of a slice, dividing by a zero you did not check,
exhausting the arena: these are defects in the program, they trap, and
the trap message tells you where. A zero divisor arriving from input, a
missing file, a malformed number: these are facts about the world, they
return `err`, and the program decides what they mean. Keeping the two
channels separate is what makes both useful. If everything trapped,
programs would crash on bad input; if everything returned errors, real
bugs would be swallowed by fallback arms. The signature tells you which
channel a function uses: `!T` for world-failure, plain `T` for compute-
or-trap.

One more detail: `ok` and `err` are context-typed. `ret ok(a / b)` works
because the return type `!i64` tells the compiler what `ok` is wrapping;
the same expression in a context with no expected `!T` type would be
rejected rather than guessed at. That is the token-economy bargain again
-- you write the type once, in the signature, and the construction sites
stay short without becoming ambiguous.

**Pitfalls.**

- There is no `[]!T`: a slice of error values is rejected. Store the
  payloads and a parallel slice of codes (Unit 15), or handle each
  result as it arrives.
- Do not use a magic success value like -1 instead of `err`. The day -1
  becomes a legitimate answer, every caller breaks silently; `!T` cannot
  be misread that way.
- Name your codes and keep the list short. `err(7)` at a call site tells
  the next reader nothing; `err(err_too_big)` tells them the response
  expected.
- `ok`/`err` need a `!T` context. `x := ok(5)` with no expected type is
  an error; annotate through a function return or a typed field instead.
- An `Err` arm that ignores the code and returns a plausible-looking
  number is a bug farm. If a fallback is right, comment why; if it is
  not, propagate the error (next unit).

**Exercise.**

Write `lookup(xs:[]i64, target:i64) -> !i64` returning `ok(index)` of
the first occurrence or `err(404)` when absent. In `main`, look up two
present values and one absent value in `[5, 9, 13, 21]`, printing each
result with a `match`.

**Solution.**

```tok
// Exercise solution: search that can fail, as !i64.
fn lookup(xs:[]i64, target:i64) -> !i64 {
  for i in 0..len(xs) {
    if xs[i] == target { ret ok(i) }
  }
  ret err(404)
}

fn show(xs:[]i64, target:i64) !io {
  print("find ")
  print(target)
  print(": ")
  print(match lookup(xs, target) {
    Ok(i) => i,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  xs := [5, 9, 13, 21]
  show(xs, 9)
  show(xs, 21)
  show(xs, 7)
}
```

```text
find 9: 1
find 21: 3
find 7: -404
```

### Unit 6: Propagating errors with ?

Error values are honest, but honesty can get verbose: a computation with
five fallible steps, each wrapped in a `match` that mostly says 'pass
the failure up', buries the actual logic under plumbing. The `?`
operator is Tok's answer. Writing `x := step()?` inside a function that
itself returns `!T` means: if `step()` succeeded, bind the payload to
`x` and continue; if it failed, return that error from the enclosing
function immediately. One character replaces the match, and -- this is
the important part -- it replaces it visibly. A reader scanning the
function sees every point where failure can exit, marked with `?`, which
is more than exception-based languages ever tell you.

The program below prices an order through three fallible steps -- parse
a quantity, check stock, apply a discount code -- and uses a counter
global to prove that when an early step fails, the later steps never
run. That short-circuit is the semantics of `?`, and seeing it counted
makes it concrete: failure exits at the exact `?` that produced it.

```tok
// ? propagates Err out of the enclosing !T function at once.
steps_run := 0

fn parse_qty(text:[]u8) -> !i64 {
  steps_run += 1
  if len(text) == 0 { ret err(1) }        // empty quantity
  n := 0
  for c in text {
    if c < '0' || c > '9' { ret err(2) }  // not a number
    n = n * 10 + i64(c - '0')
  }
  ret ok(n)
}

fn check_stock(qty:i64) -> !i64 {
  steps_run += 1
  if qty > 50 { ret err(3) }              // not enough stock
  ret ok(qty)
}

fn price(qty:i64, code:i64) -> !i64 {
  steps_run += 1
  total := qty * 250                      // 250 cents each
  if code == 7 { ret ok(total * 9 / 10) } // 10% off
  if code == 0 { ret ok(total) }
  ret err(4)                              // unknown code
}

fn order(text:[]u8, code:i64) -> !i64 {
  qty := parse_qty(text)?
  checked := check_stock(qty)?
  ret price(checked, code)
}

fn attempt(text:[]u8, code:i64) !io {
  steps_run = 0
  print("order ")
  print(text)
  print(" code ")
  print(code)
  print(" -> ")
  print(match order(text, code) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print(" (steps run: ")
  print(steps_run)
  print(")\n")
}

fn main() !io {
  attempt("12", 7)
  attempt("12x", 7)
  attempt("99", 0)
  attempt("4", 5)
  attempt("", 0)
}
```

```text
order 12 code 7 -> 2700 (steps run: 3)
order 12x code 7 -> -2 (steps run: 1)
order 99 code 0 -> -3 (steps run: 2)
order 4 code 5 -> -4 (steps run: 3)
order  code 0 -> -1 (steps run: 1)
```

**Discussion.**

Read `order` as the specification of the pipeline: parse, then check,
then price, each step's success feeding the next. The two `?`s are the
only error handling in the function, and they are exactly enough,
because `order`'s policy is 'any failure is my failure, with the same
code'. That policy is the common case in layered programs -- the
interesting handling happens at the boundary, in `attempt`, where a
human-facing decision is made. Everything between the boundary and the
leaf functions just propagates, and `?` makes propagation one character
instead of five lines. In token terms this is a large saving across a
codebase; in reading terms it means the happy path is the only path
drawn on the page, with exits marked.

The step counter turns semantics into evidence. The successful order
runs all three steps. The malformed quantity `12x` fails in step one and
the counter stops at 1: `check_stock` and `price` never execute, so
their side effects -- here just the counter, in a real program perhaps a
stock reservation -- never happen. The over-stock order runs two steps,
the bad discount code runs three and fails at the last. When you design
a pipeline around `?`, order the steps so that cheap validation happens
before expensive or irreversible work, because `?` guarantees the later
steps are skipped on failure but cannot undo the earlier ones. Parse,
validate, then commit: the counter is how you prove your ordering does
what you think.

Note where `?` is allowed: inside a function whose return type is a
`!T`. `attempt` returns nothing and prints, so it must `match` -- the
boundary function converts the error value into output. `main` likewise
cannot `?` its way out; something, somewhere, must handle the failure
case in full. This is a feature. In exception languages the handler can
be arbitrarily far away and the intermediate functions give no sign that
failure passes through them. In Tok the `!T` in every signature along
the chain and the `?` at every propagation point draw the failure route
on the map.

Error codes pass through `?` unchanged, which is why the codes in this
program are distinct per step: the boundary can tell a parse failure (1,
2) from a stock failure (3) from a pricing failure (4) without any
wrapping machinery. If a layer needs to translate codes -- say, mapping
all parse failures to one 'bad input' code for its own callers -- it
drops back to an explicit `match` for that step and re-`err`s with its
own code. Use `?` for pass-through, `match` for translation or recovery,
and the choice is visible at each step.

A last subtlety: `ret price(checked, code)` at the end of `order` needs
no `?`, because `price` already returns the `!i64` that `order`
promises; the value, success or failure, is simply handed on. Reaching
for `?` there would unwrap and rewrap for nothing. The idiom to remember
is: `?` when you need the payload to continue, plain `ret` when the
callee's result is your result.

**Pitfalls.**

- `?` only compiles inside a `!T`-returning function. In `main` or a
  `!io` printer you must `match`; that boundary handling is mandatory,
  not ceremony.
- Propagation is immediate: code after the failing `?` in that function
  does not run. Put cleanup or logging before the `?`, or handle that
  step with `match` instead.
- Do not `?` away distinctions your caller needs. If two failures
  deserve different responses at the boundary, they need different codes
  all the way up.
- Steps before the failure have already run, side effects included.
  Order pipelines validate-first, commit-last; `?` skips the future, it
  does not roll back the past.
- `x := f()?` binds the payload type, not the `!T`. Writing `x + 1`
  after it is correct; matching on `x` again means you unwrapped twice.

**Exercise.**

Write a three-step pipeline with `?`: `fee(amount)` fails with `err(1)`
if amount is negative, else returns a 2% fee (amount * 2 / 100);
`net(amount)` fails with `err(2)` if amount is zero, else returns amount
minus `fee(amount)?`; `payout(amount)` returns `net(amount)? + 500` (a
bonus). Print payouts for 10000, 0, and -50, with errors shown negated.

**Solution.**

```tok
// Exercise solution: a fee pipeline joined by ?.
fn fee(amount:i64) -> !i64 {
  if amount < 0 { ret err(1) }
  ret ok(amount * 2 / 100)
}

fn net(amount:i64) -> !i64 {
  if amount == 0 { ret err(2) }
  f := fee(amount)?
  ret ok(amount - f)
}

fn payout(amount:i64) -> !i64 {
  n := net(amount)?
  ret ok(n + 500)
}

fn show(amount:i64) !io {
  print("payout(")
  print(amount)
  print(") = ")
  print(match payout(amount) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  show(10000)
  show(0)
  show(-50)
}
```

```text
payout(10000) = 10300
payout(0) = -2
payout(-50) = -1
```

### Unit 7: Closures: functions that remember

A closure is a function value plus the variables it captured from where
it was written. Tok spells one inline -- `fn(x:i64) -> i64 { ret x + k
}` -- and any variable from the enclosing scope that the body mentions,
like `k`, is captured. Captures are copied by value into a small
environment the compiler allocates in the arena, and inside the closure
they are read-only: a closure can look at its captured `k` but cannot
assign to it. That restriction is what keeps Tok's memory story simple.
There is no garbage collector to keep a shared mutable cell alive and no
borrow checker to police one, so shared mutable state goes through the
tools that already exist for it: a captured slice, whose header is
copied but whose elements are shared, or a global.

The program below makes adder and multiplier closures from a factory
function, shows that a capture is a snapshot taken when the closure is
created, and builds two independent counters out of captured one-element
slices. Between them those three demonstrations cover nearly everything
closures are used for in practice: configuring behaviour, freezing a
parameter, and carrying private state.

```tok
// Closures capture by value; shared state rides in a slice.
fn make_adder(k:i64) -> fn(i64) -> i64 {
  ret fn(x:i64) -> i64 { ret x + k }
}

fn make_counter(start:i64) -> fn(i64) -> i64 {
  cell := alloc(i64, 1)
  cell[0] = start
  ret fn(step:i64) -> i64 {
    cell[0] += step
    ret cell[0]
  }
}

fn main() !io {
  add3 := make_adder(3)
  add100 := make_adder(100)
  print("add3(10)=")
  print(add3(10))
  print(" add100(10)=")
  print(add100(10))
  print("\n")

  // Capture is a snapshot: changing k afterwards does not
  // reach inside the closure that already copied it.
  k := 5
  addk := fn(x:i64) -> i64 { ret x + k }
  k = 1000
  print("snapshot addk(1)=")
  print(addk(1))
  print(" while k=")
  print(k)
  print("\n")

  // Two counters, two captured cells: fully independent.
  a := make_counter(0)
  b := make_counter(100)
  print("a: ")
  print(a(1)); print(" ")
  print(a(1)); print(" ")
  print(a(5)); print("\n")
  print("b: ")
  print(b(1)); print(" ")
  print(b(1)); print("\n")
  print("a again: ")
  print(a(0))
  print("\n")
}
```

```text
add3(10)=13 add100(10)=110
snapshot addk(1)=6 while k=1000
a: 1 2 7
b: 101 102
a again: 7
```

**Discussion.**

`make_adder` is the factory pattern in miniature. Each call captures a
different `k` into a different environment, so `add3` and `add100` are
the same code with different memories -- which is literally how they are
represented: a function value is a fat pointer, a code pointer plus an
environment pointer, sixteen bytes like a slice header. When you call
`add3(10)`, the runtime passes the environment along invisibly and the
body reads its `k` from there. Nothing about this needs a class, a
vtable, or an allocation you manage; the arena holds the environment for
the rest of the program's life, which for most Tok programs is exactly
the right lifetime.

The snapshot demonstration settles the question every closure system
must answer: does the closure see the variable, or the value it had? Tok
captures the value. `addk` copied `k` when `k` was 5, and setting `k` to
1000 afterwards changes the local variable, not the copy inside the
closure, so `addk(1)` is 6. This is the predictable choice in a language
without a collector: the environment is a plain struct of copied fields,
and there is no aliasing between it and the stack frame that created it.
When you genuinely want the closure to observe later changes, capture a
slice and read its elements, making the sharing explicit in the code --
which is what the counter does.

The counter is the idiom to memorise. A one-element `alloc(i64, 1)`
slice is a mutable cell; capturing it copies the header, so every call
to the closure reaches the same element, and `cell[0] += step` persists
between calls. Two calls to `make_counter` allocate two cells, so the
counters are independent, as the interleaved output shows. This is
private state without objects: nobody outside the closure holds the
cell, so nobody else can reset the count. The same trick carries
accumulators into callbacks, hit-counters into event handlers, and 'have
I seen this before' flags into filters, all through the one mechanism.

Effects work for closures exactly as for named functions, and they are
part of the type. A `fn(i64) -> i64` value is pure; a `fn(i64) !io`
value may print, and the two are not interchangeable in either
direction. That strictness is what lets a pure higher-order function
like `map` in the next unit promise it will not print, whatever callback
it is handed. When you write a closure inline where a function type is
expected -- as an argument, say -- you may use the shorthand `fn(x) {
ret x * x }` and let the expected type supply the parameter and return
types; the next unit uses that spelling throughout.

Two limits are worth knowing before they surprise you. A closure cannot
call itself by name -- there is no name to call -- so recursive
behaviour needs a named function, possibly taking the closure as a
parameter. And function values have no equality: you cannot ask whether
two closures are the same, because with environments in play the
question has no useful answer. If identity matters, carry an `i64` tag
alongside the closure, as the dispatch table in Unit 9 does.

**Pitfalls.**

- Captured variables are read-only inside the closure. `k += 1` in the
  body is rejected; capture a one-element slice when the closure must
  remember changes.
- Capture is a snapshot of the value at creation time. If the closure
  seems to ignore your later assignment, it is working as designed;
  share a slice to observe updates.
- Each factory call makes a fresh environment. Two counters from
  `make_counter` never share a cell unless you deliberately pass the
  same slice into both.
- Effects are invariant: a pure `fn(i64) -> i64` slot will not accept a
  printing closure, and vice versa. Match the `!io` in the type to the
  body.
- A closure that captures nothing costs no allocation; one that captures
  allocates its environment in the arena and never frees it. Creating
  closures in a hot loop therefore grows the arena -- use mark/reset
  (Unit 14) around such loops.

**Exercise.**

Write `make_discount(percent:i64) -> fn(i64) -> i64` returning a closure
that takes a price in cents and returns it reduced by that percent
(price * (100 - percent) / 100). Make 10% and 25% discounts, apply both
to 2000, and also build a closure capturing a slice that counts how many
times it has been called, printing the count after three calls.

**Solution.**

```tok
// Exercise solution: discount factory plus a call counter.
fn make_discount(percent:i64) -> fn(i64) -> i64 {
  ret fn(price:i64) -> i64 { ret price * (100 - percent) / 100 }
}

fn main() !io {
  ten := make_discount(10)
  quarter := make_discount(25)
  print("2000 at 10% off = ")
  print(ten(2000))
  print("\n2000 at 25% off = ")
  print(quarter(2000))
  print("\n")
  calls := alloc(i64, 1)
  ping := fn(x:i64) -> i64 {
    calls[0] += 1
    ret x
  }
  ping(1)
  ping(2)
  ping(3)
  print("ping called ")
  print(calls[0])
  print(" times\n")
}
```

```text
2000 at 10% off = 1800
2000 at 25% off = 1500
ping called 3 times
```

### Unit 8: Higher-order functions: map, filter, fold

A higher-order function is a function that takes another function as an
argument, and three of them -- `map`, `filter`, and `fold` -- cover a
remarkable share of all the loops ever written. `map` transforms every
element, `filter` keeps the elements a predicate accepts, and `fold`
combines elements into a single value with an accumulator. Tok has no
generics, so these are written for a concrete element type (`[]i64`
here) and copied or adapted when another type needs them; in exchange,
every line is plain, the callback type is visible in the signature, and
there is no type-parameter machinery between you and the assembly.

The program builds the three combinators once and then solves a small
problem by composing them: from a list of readings, keep the positive
ones, square them, and add them up, alongside a product fold and a count
built from `fold` with a closure that captures its threshold. Notice the
shorthand closure spelling at the call sites -- `fn(x) { ret x * x }` --
where the expected `fn(i64) -> i64` type supplies the annotations.

```tok
// map / filter / fold over []i64, composed in a pipeline.
fn map(xs:[]i64, f:fn(i64) -> i64) -> []i64 {
  out := alloc(i64, len(xs))
  for i in 0..len(xs) { out[i] = f(xs[i]) }
  ret out
}

fn filter(xs:[]i64, keep:fn(i64) -> bool) -> []i64 {
  out := alloc(i64, len(xs))
  n := 0
  for x in xs {
    if keep(x) {
      out[n] = x
      n += 1
    }
  }
  ret sub(out, 0, n)
}

fn fold(xs:[]i64, start:i64, step:fn(i64, i64) -> i64) -> i64 {
  acc := start
  for x in xs { acc = step(acc, x) }
  ret acc
}

fn show(label:[]u8, xs:[]i64) !io {
  print(label)
  for x in xs {
    print(x)
    print(" ")
  }
  print("\n")
}

fn main() !io {
  readings := [3, -1, 4, 0, -2, 5]
  show("readings: ", readings)
  positive := filter(readings, fn(x) { ret x > 0 })
  show("positive: ", positive)
  squared := map(positive, fn(x) { ret x * x })
  show("squared:  ", squared)
  total := fold(squared, 0, fn(acc, x) { ret acc + x })
  print("sum of squares=")
  print(total)
  print("\n")
  product := fold(positive, 1, fn(acc, x) { ret acc * x })
  print("product=")
  print(product)
  print("\n")
  // A capturing closure as the fold step: count over a limit.
  limit := 3
  over := fold(readings, 0, fn(acc, x) {
    if x > limit { ret acc + 1 }
    ret acc
  })
  print("readings over ")
  print(limit)
  print("=")
  print(over)
  print("\n")
}
```

```text
readings: 3 -1 4 0 -2 5 
positive: 3 4 5 
squared:  9 16 25 
sum of squares=50
product=60
readings over 3=2
```

**Discussion.**

Each combinator is five lines, and each allocates its result in the
arena and returns it, leaving the input untouched. `map` knows the
output length in advance, so it allocates exactly. `filter` cannot know,
so it allocates the worst case -- room for every element -- fills a
prefix, and returns `sub(out, 0, n)`, a slice header over the filled
prefix. The unused tail stays in the arena, harmless, and the returned
slice has exactly the right length. That allocate-worst-case-then-trim
pattern recurs throughout Tok programs; it trades a little arena space
for never needing a growable buffer in the common case, and Unit 16
shows the growable version for when the worst case is not known at all.

The pipeline in `main` reads as a sentence: filter, then map, then fold.
Each stage is a value you can print, which the program does, and that
printability is the practical debugging story for pipelines -- when the
answer is wrong, print the intermediate slices and the wrong stage
identifies itself. Compare the fused single loop that does all three
jobs at once: fewer allocations, one pass, and considerably harder to
verify by eye. Tok's arena makes the staged version cheap enough for
most work; fuse by hand when a profile, not a hunch, says the
allocations matter.

`fold` is the general one. Sum, product, count, maximum, and
concatenation-into-a-buffer are all folds with different start values
and steps, and the counting example shows the step closure capturing
`limit` from the enclosing scope, so the threshold is configuration, not
a parameter threaded through `fold`. When you catch yourself writing a
loop whose only job is to combine elements into one value, a fold with a
two-line step is usually clearer, and the start value sitting in the
call forces you to answer the empty-input question explicitly: sum of
nothing is 0, product of nothing is 1, count of nothing is 0. Loops hide
that decision in an initialiser three lines away; `fold` puts it in the
call.

Because there are no generics, a `map` over `[]f64` or `[]Book` is a
second function with the types changed. This sounds like a limitation
and in a large codebase it is a real cost, but it has a compensating
virtue for a token-lean language: the function you are reading is the
whole story, monomorphised by hand, with no inference to reconstruct. In
practice Tok programs write the combinators they need for the types they
have, often specialising the step as well -- a `sum_squares` that never
materialises the squared slice. Treat `map`/`filter`/`fold` as patterns
to instantiate, not as a library to import.

Effects keep the combinators honest. The callback types here are pure,
so `map` itself is pure and can be called from anywhere, including
inside a proved function in later units. A `map` whose callback prints
would be declared with `fn(i64) -> i64 !io`-style callback types and
would itself carry `!io`, and the two versions would not be
interchangeable. That strictness occasionally means writing a second
combinator for the effectful case; it also means a pure pipeline can
never sprout a print statement three callbacks deep without every
signature on the way changing to admit it.

**Pitfalls.**

- `filter` returns a `sub` of an over-allocated buffer. The length is
  right; just do not expect `len` of the result to reveal the capacity,
  and do not write past the returned length into the tail.
- Pipeline stages allocate. In a tight inner loop over large slices,
  fuse the stages into one loop, or mark/reset the arena around the
  pipeline (Unit 14) so the intermediates are reclaimed.
- The shorthand `fn(x) { ... }` only works where a function type is
  expected. Stored in a variable with no annotation, a closure needs its
  full signature spelled out.
- `fold`'s step receives `(acc, x)` in that order. Swapping them
  compiles fine for addition and silently breaks subtraction; name the
  parameters `acc` and `x` every time.
- No generics means no `map` for a new element type until you write it.
  Copy the five lines and change the types; do not contort data into
  `[]i64` just to reuse a combinator.

**Exercise.**

Using your own `map`, `filter`, and `fold` (copy them from the unit),
take temperatures `[18, 22, 15, 30, 12, 25]`, keep those at least 20,
convert each to Fahrenheit tenths with `c * 18 + 320` (so 20 becomes
680, meaning 68.0), and print the converted slice and its sum.

**Solution.**

```tok
// Exercise solution: filter, map, fold over temperatures.
fn map(xs:[]i64, f:fn(i64) -> i64) -> []i64 {
  out := alloc(i64, len(xs))
  for i in 0..len(xs) { out[i] = f(xs[i]) }
  ret out
}

fn filter(xs:[]i64, keep:fn(i64) -> bool) -> []i64 {
  out := alloc(i64, len(xs))
  n := 0
  for x in xs {
    if keep(x) { out[n] = x; n += 1 }
  }
  ret sub(out, 0, n)
}

fn fold(xs:[]i64, start:i64, step:fn(i64, i64) -> i64) -> i64 {
  acc := start
  for x in xs { acc = step(acc, x) }
  ret acc
}

fn main() !io {
  temps := [18, 22, 15, 30, 12, 25]
  warm := filter(temps, fn(c) { ret c >= 20 })
  fahr := map(warm, fn(c) { ret c * 18 + 320 })
  print("fahrenheit tenths: ")
  for f in fahr { print(f); print(" ") }
  print("\nsum=")
  print(fold(fahr, 0, fn(acc, x) { ret acc + x }))
  print("\n")
}
```

```text
fahrenheit tenths: 716 860 770 
sum=2346
```

### Unit 9: Dispatch tables: choosing behaviour by name or code

Sooner or later a program must choose what to do based on data: a
command typed by a user, an opcode in a bytecode stream, a pricing rule
stored in a record. The naive spelling is a chain of `if`/`else if`
comparisons that grows with every new case and must be edited in the
middle. The dispatch table spelling stores the choices as data instead:
a slice of structs, each pairing a name (or code) with a function value,
and a small lookup loop that finds the entry and calls it. Adding a
command becomes adding a row, and the table itself can be printed,
counted, or built from configuration.

This unit builds a tiny calculator whose operations are closures
capturing their operand, registered in a table by name. It is the same
shape as a plugin registry, a menu system, or the handler table in a
user-interface toolkit -- a button struct with an `on_click` function
field is a dispatch table with one row -- so the pattern is worth
learning at this small scale before you meet it at large scale.

```tok
// A dispatch table: name + function value, looked up by name.
struct Command { name:[]u8, run:fn(i64) -> i64 }

fn make_table(operand:i64) -> []Command {
  table := alloc(Command, 4)
  table[0] = Command{name:"add",
    run:fn(x:i64) -> i64 { ret x + operand }}
  table[1] = Command{name:"sub",
    run:fn(x:i64) -> i64 { ret x - operand }}
  table[2] = Command{name:"mul",
    run:fn(x:i64) -> i64 { ret x * operand }}
  table[3] = Command{name:"max",
    run:fn(x:i64) -> i64 {
      if x > operand { ret x }
      ret operand
    }}
  ret table
}

fn dispatch(table:[]Command, name:[]u8, x:i64) -> !i64 {
  for cmd in table {
    if cmd.name == name { ret ok(cmd.run(x)) }
  }
  ret err(404)
}

fn attempt(table:[]Command, name:[]u8, x:i64) !io {
  print(name)
  print("(")
  print(x)
  print(") = ")
  print(match dispatch(table, name, x) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  by_five := make_table(5)
  attempt(by_five, "add", 10)
  attempt(by_five, "sub", 10)
  attempt(by_five, "mul", 10)
  attempt(by_five, "max", 3)
  attempt(by_five, "div", 10)
  // A second table with a different captured operand is a
  // different calculator, built by the same code.
  by_hundred := make_table(100)
  attempt(by_hundred, "add", 1)
  print("commands registered: ")
  print(len(by_five))
  print("\n")
}
```

```text
add(10) = 15
sub(10) = 5
mul(10) = 50
max(3) = 5
div(10) = -404
add(1) = 101
commands registered: 4
```

**Discussion.**

The table is data, and that is the whole trick. `make_table` builds four
`Command` values, each a name slice and a closure, and because the
closures capture `operand`, the table is parameterised: `make_table(5)`
and `make_table(100)` are two calculators from one definition. An
`if`-chain version would need the operand threaded through every branch
or stored in a global; here it lives in the environments of the rows.
When you find a function with a long chain of comparisons against string
literals, each branch doing a small variation of the same job, you have
found a dispatch table trying to get out.

Lookup returns `!i64`, reusing Unit 5: an unknown command is expected
failure -- users mistype -- so it is `err(404)`, handled at the boundary
in `attempt`, not a trap. Notice that `dispatch` itself is pure. It
calls function values, but they are pure `fn(i64) -> i64` values, so the
whole lookup-and-call is computation without effects, and only the
printing wrapper carries `!io`. If the commands needed to print -- a
menu of actions, say -- the row type would be `fn(i64) !io` and
`dispatch` would carry `!io` too, with the compiler enforcing the change
everywhere it matters.

Name comparison uses `==` on `[]u8`, which compares contents, so a
command name built at runtime matches the literal in the table. The
lookup is a linear scan, which is the right choice at this size: four
rows, scanned in order, first match wins. That 'first match wins' rule
is also how you override a command -- register the replacement earlier
in the table -- and it is worth stating in a comment wherever a table is
built from multiple sources. For hundreds of commands the scan is still
usually fine; reach for sorting plus binary search, or a hash table you
build from parallel arrays (Unit 15), only when a profile shows lookup
dominating.

There is a design choice hiding in the row struct: name and behaviour
are paired, but nothing stops two rows sharing a name, and nothing
checks at compile time that every name you dispatch to exists. That is
the trade dispatch tables make against enums and `match`: flexibility at
runtime, including tables built from files or plugins, in exchange for
giving up exhaustiveness checking. Use an enum when the set of cases is
fixed by the program and every consumer must handle all of them; use a
table when the set is data -- user commands, registered handlers, rules
from a config file -- and a missing entry is a runtime fact to report,
not a compile error to prevent.

The `max` row shows a closure with a body of several statements, which
is a reminder that table entries are full functions, not just arithmetic
shorthands. Keep rows small anyway. A row that grows to fifty lines
wants to be a named top-level function registered by name --
`run:do_max` where `do_max` is a plain `fn` -- so it can be read,
tested, and reused outside the table. The table should read as a
registry, one line per capability, not as the place where the
capabilities are implemented.

**Pitfalls.**

- First match wins in a linear scan. If you register a name twice, the
  second row is dead; decide whether that is an override mechanism or a
  bug, and comment it.
- An unknown name is `err`, not a trap and not a silent no-op. Callers
  must decide what a mistyped command means; `dispatch` should not
  decide for them.
- Closures in rows capture by value at table-building time. Rebuilding
  the table is how you change the operand; mutating a local afterwards
  does nothing to the rows.
- Function values cannot be compared for equality, so 'is this the add
  command?' must be asked of the name or a code field, never of the
  function value itself.
- If every row is known at compile time and every caller must handle
  every case, an enum plus `match` (Unit 3) gives you exhaustiveness
  checking that a table cannot. Choose deliberately.

**Exercise.**

Build a pricing dispatch table keyed by integer code instead of name:
rows for code 1 (standard: price unchanged), code 2 (member: 10% off),
and code 3 (clearance: half price), each a `fn(i64) -> i64` taking a
price in cents. Dispatch codes 1, 2, 3, and 9 on a price of 4000,
printing results with unknown codes shown as -404.

**Solution.**

```tok
// Exercise solution: dispatch by integer code.
struct Rule { code:i64, apply:fn(i64) -> i64 }

fn price(rules:[]Rule, code:i64, cents:i64) -> !i64 {
  for r in rules {
    if r.code == code { ret ok(r.apply(cents)) }
  }
  ret err(404)
}

fn show(rules:[]Rule, code:i64, cents:i64) !io {
  print("code ")
  print(code)
  print(": ")
  print(match price(rules, code, cents) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  rules := alloc(Rule, 3)
  rules[0] = Rule{code:1, apply:fn(p:i64) -> i64 { ret p }}
  rules[1] = Rule{code:2,
    apply:fn(p:i64) -> i64 { ret p * 9 / 10 }}
  rules[2] = Rule{code:3, apply:fn(p:i64) -> i64 { ret p / 2 }}
  show(rules, 1, 4000)
  show(rules, 2, 4000)
  show(rules, 3, 4000)
  show(rules, 9, 4000)
}
```

```text
code 1: 4000
code 2: 3600
code 3: 2000
code 9: -404
```

### Unit 10: Floats: f64 basics without surprises

Tok's floating-point type is `f64`, the IEEE-754 double: about fifteen
decimal digits of precision, hardware arithmetic on every target, and
completely defined behaviour, including the odd corners. Division by
zero produces infinity rather than trapping, `0.0 / 0.0` produces NaN,
and comparisons with NaN are false, all exactly as the IEEE standard
specifies. There are no implicit conversions: an `i64` becomes an `f64`
only through `f64(x)`, and an `f64` becomes an `i64` only through
`i64(x)`, which truncates toward zero. Integer literals are the one
convenience -- in a place expecting `f64`, `2` means `2.0` -- because
writing `2.0` everywhere would spend tokens without buying clarity.

The program below walks the basics in order: literal forms, arithmetic,
the famous `0.1 + 0.2` that is not quite `0.3`, conversions in both
directions including the negative truncation case, infinity and NaN, and
printing. Printing deserves attention: `print` on an `f64` uses a fixed
six-decimal form with trailing zeros trimmed, switching to scientific
notation for very large or small magnitudes, so the output below is
exact and reproducible on every target.

```tok
// f64 basics: literals, arithmetic, conversion, inf and nan.
fn circle_area(r:f64) -> f64 {
  ret 3.141592653589793 * r * r
}

fn main() !io {
  print("1.5 + 2.25 = ")
  print(1.5 + 2.25)
  print("\narea(2) = ")
  print(circle_area(2))
  print("\n0.1 + 0.2 = ")
  print(0.1 + 0.2)
  print("\n10.0 / 3.0 = ")
  print(10.0 / 3.0)
  print("\ni64(9.99) = ")
  print(i64(9.99))
  print("\ni64(-9.99) = ")
  print(i64(-9.99))
  print("\nf64(7) / 2 = ")
  print(f64(7) / 2)
  print("\n7 / 2 as integers = ")
  print(7 / 2)
  print("\n1.0 / 0.0 = ")
  print(1.0 / 0.0)
  print("\n0.0 / 0.0 = ")
  print(0.0 / 0.0)
  print("\nnan == nan is ")
  print(0.0 / 0.0 == 0.0 / 0.0)
  print("\n1.5e20 = ")
  print(1.5e20)
  print("\n-0.0 = ")
  print(-0.0)
  xs := [1.5, 2.5, 3.0, 4.0]
  total := 0.0
  for x in xs { total += x }
  print("\nsum = ")
  print(total)
  print(" average = ")
  print(total / f64(len(xs)))
  print("\n")
}
```

```text
1.5 + 2.25 = 3.75
area(2) = 12.566371
0.1 + 0.2 = 0.3
10.0 / 3.0 = 3.333333
i64(9.99) = 9
i64(-9.99) = -9
f64(7) / 2 = 3.5
7 / 2 as integers = 3
1.0 / 0.0 = inf
0.0 / 0.0 = nan
nan == nan is false
1.5e20 = 1.5e20
-0.0 = -0.0
sum = 11.0 average = 2.75
```

**Discussion.**

The `0.1 + 0.2` line is the one to internalise. Neither 0.1 nor 0.2 has
an exact binary representation, so their sum is the nearest double to
the true sum of the two approximations, which prints as 0.3 at six
decimals here but is not exactly the double closest to 0.3. The
practical rule follows immediately: never compare computed floats for
exact equality unless the computation is exact by construction (small
integers, halves, quarters). Compare with a tolerance -- `fabs(a - b) <
0.000001` -- chosen for the scale of the problem. Money, incidentally,
is not a float problem: keep cents in `i64`, as the earlier units did,
and let floats handle measurement, geometry, and physics, where a
tolerance is natural.

Conversions are explicit and their rounding is specified. `i64(9.99)` is
9 and `i64(-9.99)` is -9: truncation toward zero, discarding the
fraction, not rounding to nearest and not flooring. If you want
rounding, the builtins in the next unit (`floor`, `ceil`, `round`,
`trunc`) give you each flavour by name, still returning `f64`, and you
convert afterwards. `f64(7) / 2` shows the other direction: the explicit
conversion makes the division a float division, the literal `2` adapts
to `2.0`, and the answer is 3.5 where integer `7 / 2` is 3. The type of
every expression is determined by its operands, never by what you hoped,
and the compiler rejects mixing `i64` and `f64` operands rather than
silently converting one of them.

Infinity and NaN are values, not traps, and they propagate: arithmetic
on infinity gives infinity or NaN according to the IEEE rules, and every
comparison involving NaN is false, including `nan == nan`. That last
fact is the standard NaN test in disguise -- `x != x` is true exactly
when `x` is NaN -- and it is also a bug source, because a NaN that slips
into a maximum-finding loop makes every comparison false and quietly
freezes the result. Decide at the boundary whether NaN is acceptable
input; if it is not, check for it where data enters, not after it has
poisoned an accumulator.

Printing is fixed and trimmed: six digits after the decimal point at
most, trailing zeros removed, so `3.5` prints as `3.5`, an exact
integer-valued double like the sum prints as `11.0` (keeping the `.0` so
you can see it was a float), and `1.5e20` prints in scientific notation.
This is a deliberately boring format. It is not a round-trip
representation -- printing and re-parsing may change the last bits --
and it is not configurable, because format strings are exactly the token
sink Tok exists to avoid. When you need a specific number of decimals
for a report, scale, round, and print the integer and fraction parts
yourself; the exercise hints at the shape of that work.

A word on performance, since floats are where it usually matters: `f64`
arithmetic compiles to hardware instructions on x86-64 and RISC-V alike,
with no library calls for `+`, `-`, `*`, `/`, or comparison. A loop over
a `[]f64` slice is the same shape as a loop over `[]i64`. The expensive
operations are the transcendental functions of the next unit, and even
those are single library calls. What Tok will not do is reassociate your
float arithmetic behind your back: `a + b + c` is `(a + b) + c`, in that
order, on every target, so results are reproducible bit for bit.

**Pitfalls.**

- Never test computed floats with `==` unless the values are exact by
  construction. Use a tolerance scaled to the problem.
- `i64(x)` truncates toward zero, so `i64(-9.99)` is -9, not -10. Use
  `floor` first if you want the mathematical floor.
- Mixed `i64`/`f64` arithmetic is a compile error. Convert explicitly
  with `f64(...)` so the reader sees where the type changes.
- NaN comparisons are all false, including equality with itself. A NaN
  in data silently defeats `>`-based maximum loops; check at the
  boundary.
- Printed floats show at most six decimals, trimmed. Do not parse
  printed output back and expect bit-exact values.

**Exercise.**

Convert temperatures: write `to_fahrenheit(c:f64) -> f64` using `c * 9.0
/ 5.0 + 32.0`, print conversions for 0, 20, 37, and 100 degrees Celsius,
then print the average of `[10.0, 12.5, 9.5, 14.0]` and that average
converted to Fahrenheit.

**Solution.**

```tok
// Exercise solution: Celsius to Fahrenheit with f64.
fn to_fahrenheit(c:f64) -> f64 {
  ret c * 9.0 / 5.0 + 32.0
}

fn show(c:f64) !io {
  print(c)
  print(" C = ")
  print(to_fahrenheit(c))
  print(" F\n")
}

fn main() !io {
  show(0.0)
  show(20.0)
  show(37.0)
  show(100.0)
  xs := [10.0, 12.5, 9.5, 14.0]
  total := 0.0
  for x in xs { total += x }
  avg := total / f64(len(xs))
  print("average ")
  print(avg)
  print(" C = ")
  print(to_fahrenheit(avg))
  print(" F\n")
}
```

```text
0.0 C = 32.0 F
20.0 C = 68.0 F
37.0 C = 98.6 F
100.0 C = 212.0 F
average 11.5 C = 52.7 F
```

### Unit 11: Float math builtins: sqrt to hypot

Beyond the four arithmetic operations, Tok provides the standard
mathematical functions as builtins in two stages. Stage one -- `sqrt`,
`fabs`, `floor`, `ceil`, `round`, `trunc`, `fmin`, `fmax` -- compiles to
hardware instructions on every target, bare-metal RISC-V included. Stage
two -- `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `exp`,
`log`, `log2`, `log10`, `pow`, `hypot` -- calls the platform math
library, so it needs a target with a C library; asking for `sin` on
bare-metal RISC-V or wasm is a compile error that names the target, not
a silent approximation. All of them are pure functions of `f64`
arguments returning `f64`, and any of the names can be shadowed by your
own function if you need different behaviour.

The program exercises both stages: rounding modes side by side so their
differences are visible, `fmin`/`fmax` clamping, a hypotenuse computed
two ways, and the exponential/logarithm pair undoing each other. Watch
the rounding of 2.5 in particular -- `round` is round-half-to-even, the
IEEE mode, so 2.5 rounds to 2 and 3.5 rounds to 4.

```tok
// Math builtins: hardware stage 1, libm stage 2 (x86-64 here).
fn main() !io {
  print("sqrt(2) = ")
  print(sqrt(2.0))
  print("\nsqrt(144) = ")
  print(sqrt(144.0))
  print("\nfabs(-3.5) = ")
  print(fabs(-3.5))
  print("\nfloor(-1.5) = ")
  print(floor(-1.5))
  print(" ceil(-1.5) = ")
  print(ceil(-1.5))
  print(" trunc(-1.5) = ")
  print(trunc(-1.5))
  print("\nround(2.5) = ")
  print(round(2.5))
  print(" round(3.5) = ")
  print(round(3.5))
  print(" round(-2.5) = ")
  print(round(-2.5))
  print("\nfmin(1,2) = ")
  print(fmin(1.0, 2.0))
  print(" fmax(1,2) = ")
  print(fmax(1.0, 2.0))
  print("\nclamp 15 into [0,10] = ")
  print(fmin(fmax(15.0, 0.0), 10.0))
  print("\nhypot(3,4) = ")
  print(hypot(3.0, 4.0))
  print("\nsin(0) = ")
  print(sin(0.0))
  print(" cos(0) = ")
  print(cos(0.0))
  print("\nexp(1) = ")
  print(exp(1.0))
  print(" log(exp(1)) = ")
  print(log(exp(1.0)))
  print("\npow(2,10) = ")
  print(pow(2.0, 10.0))
  print(" log2(1024) = ")
  print(log2(1024.0))
  print("\natan2(1,1) = ")
  print(atan2(1.0, 1.0))
  print(" (pi/4)\n")
}
```

```text
sqrt(2) = 1.414214
sqrt(144) = 12.0
fabs(-3.5) = 3.5
floor(-1.5) = -2.0 ceil(-1.5) = -1.0 trunc(-1.5) = -1.0
round(2.5) = 2.0 round(3.5) = 4.0 round(-2.5) = -2.0
fmin(1,2) = 1.0 fmax(1,2) = 2.0
clamp 15 into [0,10] = 10.0
hypot(3,4) = 5.0
sin(0) = 0.0 cos(0) = 1.0
exp(1) = 2.718282 log(exp(1)) = 1.0
pow(2,10) = 1024.0 log2(1024) = 10.0
atan2(1,1) = 0.785398 (pi/4)
```

**Discussion.**

The rounding row repays attention because the four functions differ only
at the edges, which is exactly where bugs live. For -1.5, `floor` goes
to -2 (toward negative infinity), `ceil` to -1 (toward positive
infinity), and `trunc` to -1 (toward zero, the same direction as
`i64(x)` conversion). `round` goes to the nearest integer, with exact
halves going to the even neighbour: 2.5 to 2, 3.5 to 4, -2.5 to -2.
Half-to-even sounds exotic until you sum a million rounded values and
discover that half-up has been biasing your total upward; the IEEE
choice is the unbiased one, and Tok uses the hardware instruction that
implements it. If your domain demands half-up -- some financial rules do
-- write it explicitly as `floor(x + 0.5)` for positive `x` and comment
why.

`fmin` and `fmax` compose into a clamp in one expression, `fmin(fmax(x,
lo), hi)`, the float analogue of the integer clamp that Unit 19 proves
correct. Two IEEE details: `fmin`/`fmax` propagate NaN (if either
argument is NaN the result is NaN, so a NaN input cannot be clamped into
a plausible-looking bound), and negative zero sorts below positive zero.
Both choices favour loud failure over quiet wrongness, which is the
house style you have seen in traps and error values alike.

`hypot(3, 4)` returning exactly 5 is a small delight with a serious
point: the naive `sqrt(x*x + y*y)` overflows to infinity for large `x`
and `y` whose squares exceed the `f64` range even when the hypotenuse
itself is representable. `hypot` scales internally to avoid that. The
general lesson is to prefer the purpose-built builtin over the textbook
formula whenever one exists -- `pow` over repeated multiplication for
fractional exponents, `log2` over `log(x)/log(2)` when exactness at
powers of two matters, as `log2(1024)` returning exactly 10
demonstrates.

The stage split matters when you choose targets. A program using only
stage-one builtins compiles for bare-metal RISC-V and runs in an
emulator with no library at all; the moment it calls `sin`, it needs a
libc target such as x86-64 Linux, and the compiler tells you so at
compile time rather than emitting a call to nowhere. Design accordingly:
numerical kernels meant to be portable should isolate their
transcendental calls, or approximate them with polynomials built from
stage-one operations, which is a fine exercise in itself. Everything in
this book compiles for x86-64, where both stages are available, and the
next unit's integration code deliberately uses `sin` to make the point
visible.

Because the builtin names are shadowable, `fn sqrt(x:f64) -> f64` of
your own would replace the builtin in your program. That is occasionally
useful for instrumentation and almost always a bad idea for the math
functions themselves; if you shadow one, rename yours instead, so the
next reader's assumption that `sqrt` means square root stays true. The
compiler's generosity here exists for the `sum`/`each` promise
vocabulary and for C interop, not as an invitation to redefine
mathematics.

**Pitfalls.**

- `round` is half-to-even: `round(2.5)` is 2. If a specification says
  half-up, implement `floor(x + 0.5)` explicitly and say why.
- Stage-two builtins (`sin`, `exp`, `pow`, ...) need a libc target. On
  bare-metal RISC-V or wasm they are compile errors naming the target.
- `sqrt` of a negative is NaN, `log` of a negative is NaN, `log(0)` is
  negative infinity. None of these trap; check domains at the boundary
  if NaN would poison later work.
- Prefer `hypot(x, y)` to `sqrt(x*x + y*y)`; the naive form overflows
  for large arguments whose hypotenuse is perfectly representable.
- Do not shadow math builtin names with your own functions unless you
  truly mean to replace them everywhere in the file.

**Exercise.**

Compute the distance between points (1.5, 2.5) and (4.5, 6.5) using
`hypot`, the length of a vector (2, 3, 6) using `sqrt`, and print
`floor`, `ceil`, and `round` of 7.5 and of -7.5. Also print
`log10(1000)` and `pow(9.0, 0.5)`.

**Solution.**

```tok
// Exercise solution: distances and rounding edges.
fn main() !io {
  dx := 4.5 - 1.5
  dy := 6.5 - 2.5
  print("distance = ")
  print(hypot(dx, dy))
  print("\nvector length = ")
  print(sqrt(2.0 * 2.0 + 3.0 * 3.0 + 6.0 * 6.0))
  print("\n7.5: floor=")
  print(floor(7.5))
  print(" ceil=")
  print(ceil(7.5))
  print(" round=")
  print(round(7.5))
  print("\n-7.5: floor=")
  print(floor(-7.5))
  print(" ceil=")
  print(ceil(-7.5))
  print(" round=")
  print(round(-7.5))
  print("\nlog10(1000) = ")
  print(log10(1000.0))
  print("\npow(9, 0.5) = ")
  print(pow(9.0, 0.5))
  print("\n")
}
```

```text
distance = 5.0
vector length = 7.0
7.5: floor=7.0 ceil=8.0 round=8.0
-7.5: floor=-8.0 ceil=-7.0 round=-8.0
log10(1000) = 3.0
pow(9, 0.5) = 3.0
```

### Unit 12: Numeric integration: approximating an area

Integration is where float arithmetic, higher-order functions, and
honest error analysis meet. The integral of a function over an interval
is the area under its curve; numerically, you slice the interval into
`n` strips and approximate each strip's area from sampled heights. The
trapezoid rule averages the heights at a strip's two ends. Simpson's
rule fits a parabola through three points and is dramatically more
accurate for smooth functions. Both are a loop, an accumulator, and a
function value -- which means the integrand can be passed in as a
closure, and the same integrator works for any curve you hand it.

The program integrates `x*x` from 0 to 1, whose exact answer is 1/3, and
`sin(x)` from 0 to pi, whose exact answer is 2, at several strip counts,
printing the error each time. Watching the error shrink -- and watching
Simpson's rule reach near machine precision at strip counts where the
trapezoid rule is still visibly off -- teaches more about numerical
method than any formula. Deterministic output, no randomness: the same
numbers every run, on every target.

```tok
// Trapezoid and Simpson integration with a closure integrand.
fn trapezoid(f:fn(f64) -> f64, a:f64, b:f64, n:i64) -> f64 {
  h := (b - a) / f64(n)
  total := (f(a) + f(b)) / 2.0
  for i in 1..n {
    total += f(a + f64(i) * h)
  }
  ret total * h
}

fn simpson(f:fn(f64) -> f64, a:f64, b:f64, n:i64) -> f64 {
  // n must be even: strips are consumed in pairs.
  h := (b - a) / f64(n)
  total := f(a) + f(b)
  for i in 1..n {
    weight := 2.0
    if i % 2 == 1 { weight = 4.0 }
    total += weight * f(a + f64(i) * h)
  }
  ret total * h / 3.0
}

fn report(label:[]u8, got:f64, exact:f64) !io {
  print(label)
  print(got)
  print(" error=")
  print(fabs(got - exact))
  print("\n")
}

fn main() !io {
  square := fn(x:f64) -> f64 { ret x * x }
  print("integral of x*x on [0,1], exact 0.333333\n")
  for n in [4, 8, 16, 64] {
    print("trapezoid n=")
    print(n)
    print(" ")
    report("", trapezoid(square, 0.0, 1.0, n), 1.0 / 3.0)
  }
  for n in [4, 8, 16] {
    print("simpson   n=")
    print(n)
    print(" ")
    report("", simpson(square, 0.0, 1.0, n), 1.0 / 3.0)
  }
  pi := 3.141592653589793
  print("integral of sin on [0,pi], exact 2\n")
  for n in [4, 8, 16, 64] {
    print("trapezoid n=")
    print(n)
    print(" ")
    report("", trapezoid(fn(x) { ret sin(x) }, 0.0, pi, n), 2.0)
  }
  for n in [4, 8, 16] {
    print("simpson   n=")
    print(n)
    print(" ")
    report("", simpson(fn(x) { ret sin(x) }, 0.0, pi, n), 2.0)
  }
}
```

```text
integral of x*x on [0,1], exact 0.333333
trapezoid n=4 0.34375 error=0.010417
trapezoid n=8 0.335938 error=0.002604
trapezoid n=16 0.333984 error=0.000651
trapezoid n=64 0.333374 error=4.06901e-5
simpson   n=4 0.333333 error=0.0
simpson   n=8 0.333333 error=0.0
simpson   n=16 0.333333 error=0.0
integral of sin on [0,pi], exact 2
trapezoid n=4 1.896119 error=0.103881
trapezoid n=8 1.974232 error=0.025768
trapezoid n=16 1.99357 error=0.00643
trapezoid n=64 1.999598 error=0.000402
simpson   n=4 2.00456 error=0.00456
simpson   n=8 2.000269 error=0.000269
simpson   n=16 2.000017 error=1.659105e-5
```

**Discussion.**

The integrand is a parameter of type `fn(f64) -> f64`, passed once as a
named closure variable (`square`) and once as an inline shorthand
(`fn(x) { ret sin(x) }`). That one decision makes both integrators fully
general: any curve, including one capturing parameters -- a Gaussian
with a captured width, a shifted sine -- integrates through the same
code. This is the higher-order pattern of Unit 8 applied to mathematics,
and it is why function values matter beyond user-interface callbacks.
The alternative, a separate integrator per integrand with the formula
inlined, duplicates the loop and invites the copies to drift.

Read the errors as the real output. For `x*x`, Simpson's rule is exact
up to rounding at every `n`, because Simpson integrates polynomials up
to degree three exactly and `x*x` is degree two; the printed error is at
the level of the six-decimal print format. The trapezoid error quarters
each time `n` doubles -- second-order convergence, error proportional to
`1/(n*n)` -- so going from 4 to 64 strips buys a factor of about 256.
For `sin`, Simpson's error collapses far faster, fourth-order, reaching
print precision by `n` = 16 while the trapezoid rule at `n` = 64 is
still off in the fourth decimal. Method choice beats brute force: a
better rule at small `n` outperforms a crude rule at large `n`, in
accuracy and in time.

Both integrators accumulate a sum of many terms, which raises the float
question from Unit 10: adding many small numbers to a growing total
loses low bits. Here the terms are comparable in size and `n` is small,
so naive accumulation is fine; for millions of strips, sum smallest-
first or use Kahan compensated summation, keeping a correction term for
the bits each addition discards. The deeper point is that numerical code
has two errors to manage -- the method's approximation error, which the
printed `error=` column measures, and rounding error, which grows with
`n` even as the method error shrinks. There is an optimal `n` beyond
which more strips make the answer worse, and finding it is part of the
craft.

Simpson's rule carries a precondition the type system cannot state: `n`
must be even, because strips are consumed in pairs with weights 4, 2, 4,
2. The comment says so, and the call sites honour it. If this integrator
were a library function, the honest Tok spelling would return `!f64` and
`err` on odd `n`, turning a comment into a check -- Unit 5's machinery
applied to a numerical contract. Notice how the units compose: error
values, closures, and floats are not separate topics but one vocabulary,
and a well-shaped program uses each where it belongs.

A last observation about determinism. Every number printed here is
reproducible bit for bit on any target, because Tok evaluates float
expressions in the order written and the library `sin` is the only
platform-dependent ingredient, accurate to the last bit or two.
Numerical code you cannot reproduce is numerical code you cannot debug;
when an integral changes between runs, you want the cause to be your
edit, not the compiler's mood. Tok's refusal to reassociate float
arithmetic is what buys that property.

**Pitfalls.**

- Simpson's rule needs an even strip count. Passing odd `n` silently
  produces a wrong weighting; guard it, or return `!f64` and `err`.
- More strips is not always better: rounding error grows with `n` while
  method error shrinks. Check convergence by doubling `n` and watching
  the change, not by trusting one large run.
- Compare integrals with a tolerance, never `==`. The exact answers 1/3
  and 2 are themselves approximated by the `f64` values you compare
  against.
- Endpoint handling is where trapezoid code goes wrong: interior points
  get weight 1, endpoints weight 1/2, and the whole sum is scaled by `h`
  once at the end.
- An integrand with a singularity inside the interval (like `1/x` across
  0) defeats both rules and may produce inf or nan. Split the interval
  or change variables; do not just raise `n`.

**Exercise.**

Integrate `1 / (1 + x*x)` from 0 to 1 with Simpson's rule at `n` = 4, 8,
and 16. The exact value is pi/4 = 0.785398...; print each approximation
and its error. (Write your own `simpson` or copy the unit's.)

**Solution.**

```tok
// Exercise solution: Simpson on 1/(1+x*x), exact pi/4.
fn simpson(f:fn(f64) -> f64, a:f64, b:f64, n:i64) -> f64 {
  h := (b - a) / f64(n)
  total := f(a) + f(b)
  for i in 1..n {
    weight := 2.0
    if i % 2 == 1 { weight = 4.0 }
    total += weight * f(a + f64(i) * h)
  }
  ret total * h / 3.0
}

fn main() !io {
  exact := 3.141592653589793 / 4.0
  for n in [4, 8, 16] {
    got := simpson(fn(x) { ret 1.0 / (1.0 + x * x) },
                   0.0, 1.0, n)
    print("n=")
    print(n)
    print(" approx=")
    print(got)
    print(" error=")
    print(fabs(got - exact))
    print("\n")
  }
}
```

```text
n=4 approx=0.785392 error=6.006535e-6
n=8 approx=0.785398 error=3.778277e-8
n=16 approx=0.785398 error=5.912427e-10
```

### Unit 13: The arena: alloc and slice storage

Every slice you have used so far -- every `alloc`, every array literal,
every closure environment -- lives in one place: the arena, a large
region of memory (64 MiB by default) that Tok hands out by bumping a
pointer. `alloc(T, n)` reserves room for `n` values of type `T`, zero-
filled from fresh arena pages, sixteen-byte aligned, and returns a slice
header pointing at them. There is no `free`, no garbage collector, and
no reference counting. Allocation is a pointer addition and a bounds
check against the arena's end; exhaustion traps with a clear message
rather than returning a null you might forget to test.

This sounds austere and is in fact liberating. Because nothing is ever
freed individually, no slice can dangle through someone else's `free`,
no ownership graph needs policing, and the lifetime question that
dominates systems programming -- 'who owns this, and when does it die?'
-- has one answer: the arena owns it, and it dies when the program does,
or when you reset the arena in the pattern of the next unit. Compilers,
emulators, and request handlers all allocate in phases exactly like
this, which is why Tok makes the phase arena the only allocator.

```tok
// alloc: zero-filled arena slices of any element type.
struct Cell { value:i64, marked:bool }

fn main() !io {
  // Fresh arena memory is zero-filled.
  xs := alloc(i64, 5)
  print("fresh xs: ")
  for x in xs { print(x); print(" ") }
  print("\n")
  for i in 0..len(xs) { xs[i] = (i + 1) * (i + 1) }
  print("squares:  ")
  for x in xs { print(x); print(" ") }
  print("\n")

  // A slice of structs, zero-filled then populated.
  cells := alloc(Cell, 3)
  print("fresh cell: value=")
  print(cells[0].value)
  print(" marked=")
  print(cells[0].marked)
  print("\n")
  cells[1] = Cell{value:42, marked:true}
  print("cells[1].value=")
  print(cells[1].value)
  print("\n")

  // Bytes: build a string in the arena and print it.
  word := alloc(u8, 5)
  word[0] = 't'; word[1] = 'o'; word[2] = 'k'
  word[3] = '!'; word[4] = '\n'
  print(word)

  // Ragged rows: a slice of slices, each row its own alloc.
  rows := alloc([]i64, 3)
  rows[0] = [1, 2, 3]
  rows[1] = [4, 5]
  rows[2] = [6, 7, 8, 9]
  total := 0
  for row in rows {
    print("row len=")
    print(len(row))
    print(": ")
    for v in row { print(v); print(" "); total += v }
    print("\n")
  }
  print("ragged total=")
  print(total)
  print("\n")

  // sub shares storage: writing through it edits the parent.
  view := sub(xs, 1, 4)
  view[0] = 99
  print("xs after view[0]=99: ")
  for x in xs { print(x); print(" ") }
  print("\n")
}
```

```text
fresh xs: 0 0 0 0 0 
squares:  1 4 9 16 25 
fresh cell: value=0 marked=false
cells[1].value=42
tok!
row len=3: 1 2 3 
row len=2: 4 5 
row len=4: 6 7 8 9 
ragged total=45
xs after view[0]=99: 1 99 9 16 25 
```

**Discussion.**

Zero-filling is the first property to lean on. `alloc(i64, 5)` gives
five zeros, `alloc(Cell, 3)` gives cells with `value` 0 and `marked`
false, and a slice field inside a fresh struct is an empty slice. You
never read uninitialised memory in Tok, because there is no way to
obtain any: fresh arena pages are zero, and the one exception -- reused
space after an arena reset, next unit -- is a documented, deliberate
trade. Code that relies on zero-filled allocation is shorter and safer:
counting arrays, visited flags, and sparse tables all start correct
without an initialisation loop.

The ragged-rows section shows slices of slices, `[][]i64`, where each
row is an independent allocation with its own length. `alloc([]i64, 3)`
makes three empty slice headers; assigning a literal to each gives rows
of lengths 3, 2, and 4. This is the representation for string tables
(`[][]u8`), token lists, and any genuinely ragged data. For rectangular
data prefer one flat allocation with index arithmetic, `grid[y * width +
x]`, which is one allocation, one cache-friendly block, and no per-row
headers; the exercise builds exactly that. Choosing between ragged and
flat is choosing between flexibility and locality, and Tok makes both
spellings short enough that the choice can be made on merits.

`sub` deserves its warning label. `sub(xs, 1, 4)` does not copy elements
1 to 3; it returns a new header pointing into the same storage, so
`view[0] = 99` rewrites `xs[1]`, as the last lines prove. Sharing is the
point -- `sub` is how `filter` trimmed its result in Unit 8 without
copying -- but it means a slice is a window, not a snapshot. When you
need a snapshot, allocate and copy element by element, or with a loop
over indices. The same sharing applies to struct copies with slice
fields (Unit 1) and to closure captures of slices (Unit 7): headers
copy, storage shares, everywhere, uniformly. One rule, no exceptions to
memorise.

Arena sizing is a compile-time choice: `--arena-mib N` sets the
reservation from 1 to 4096 MiB, defaulting to 64. The arena is BSS, so a
bigger arena does not make the executable file bigger; it reserves
address space that costs real memory only as pages are touched. Programs
that allocate without bound -- a compiler compiling a large file, a
browser holding a page -- raise the arena; small utilities shrink it.
Exhaustion, when it comes, is a trap naming the arena, which is a far
better failure than a null return propagating into a crash three
functions later.

String literals are the one slice-like thing not in the arena: they live
in read-only data, and writing through a literal's bytes is a bug the
hardware will likely fault on. The `word` buffer in the program shows
the writable alternative -- `alloc(u8, n)`, fill the bytes, print the
slice. Building strings byte by byte in an arena buffer is the standard
Tok pattern for generated text, and Unit 16's growable buffer is its
production form. Note also that `print` on a `[]u8` writes the bytes as
text, while `print` on a single `u8` writes its numeric value; the type
decides, as always.

**Pitfalls.**

- `alloc` zero-fills from fresh pages, but space reused after
  `arena_reset` is not re-zeroed (next unit). Do not build logic that
  assumes zeros in recycled scratch.
- `sub` shares storage. Writing through a sub-slice edits the parent;
  copy explicitly when you need independence.
- String literals are read-only. To build or modify text, allocate a
  `[]u8` buffer and write bytes into it.
- Arena exhaustion traps. Long-running loops that allocate per iteration
  must reset (next unit) or preallocate; there is no collector to save
  you.
- `alloc(T, 0)` is legal and gives an empty slice. Indexing it traps,
  exactly as indexing any empty slice should.

**Exercise.**

Build a 3x4 grid as one flat `alloc(i64, 12)`, fill it so cell (row,
col) holds `row * 10 + col`, print it row by row, then print the sum of
the middle row and the value at (2, 3) using flat index arithmetic.

**Solution.**

```tok
// Exercise solution: a flat grid with index arithmetic.
fn main() !io {
  width := 4
  height := 3
  grid := alloc(i64, width * height)
  for r in 0..height {
    for c in 0..width {
      grid[r * width + c] = r * 10 + c
    }
  }
  for r in 0..height {
    for c in 0..width {
      print(grid[r * width + c])
      print(" ")
    }
    print("\n")
  }
  row_sum := 0
  for c in 0..width { row_sum += grid[1 * width + c] }
  print("middle row sum=")
  print(row_sum)
  print(" grid[2,3]=")
  print(grid[2 * width + 3])
  print("\n")
}
```

```text
0 1 2 3 
10 11 12 13 
20 21 22 23 
middle row sum=46 grid[2,3]=23
```

### Unit 14: Arena mark and reset: reclaiming scratch

An arena that only grows is fine for a program that runs once and exits.
A program that loops -- handling requests, drawing frames, processing
files -- would eventually exhaust it, allocating scratch space each
iteration and never reclaiming any. The mark/reset pair is the answer.
`arena_mark()` returns an `i64` recording how much of the arena is in
use; `arena_reset(mark)` rewinds the bump pointer to that point, making
everything allocated since available for reuse. The pattern is always
the same: take a mark, allocate freely for one unit of work, copy out
anything that must survive, reset, repeat. Reclamation is O(1) -- one
pointer assignment -- no matter how much scratch the iteration used.

The program below processes five rounds of scratch work, printing the
arena usage before and after each reset to show the pointer returning to
the same place every round, then demonstrates the one sharp edge: reused
space is not re-zeroed, so a recycled buffer contains whatever the
previous tenant left in it. Both halves matter. The first is why long-
running Tok programs do not leak; the second is the discipline that
keeps the pattern safe.

```tok
// Mark/reset: per-round scratch that never accumulates.
fn scratch_round(round:i64) -> i64 {
  // Allocate a work buffer, use it, return a summary value.
  // The caller resets the arena, reclaiming the buffer.
  buf := alloc(i64, 100)
  total := 0
  for i in 0..len(buf) {
    buf[i] = round * 1000 + i
    total += buf[i]
  }
  ret total
}

fn main() !io {
  base := arena_mark()
  print("arena at start: ")
  print(base)
  print("\n")
  for round in 1..6 {
    mark := arena_mark()
    total := scratch_round(round)
    used := arena_mark() - mark
    arena_reset(mark)
    print("round ")
    print(round)
    print(" total=")
    print(total)
    print(" scratch bytes=")
    print(used)
    print(" arena after reset=")
    print(arena_mark())
    print("\n")
  }

  // Reused space is NOT re-zeroed: the old tenant's bytes
  // are still there. Initialise recycled buffers yourself.
  mark := arena_mark()
  first := alloc(i64, 4)
  first[0] = 99
  arena_reset(mark)
  second := alloc(i64, 4)
  print("recycled second[0] = ")
  print(second[0])
  print(" (leftover, not zero)\n")
  second[0] = 0
  print("after explicit init: ")
  print(second[0])
  print("\n")
}
```

```text
arena at start: 0
round 1 total=104950 scratch bytes=800 arena after reset=0
round 2 total=204950 scratch bytes=800 arena after reset=0
round 3 total=304950 scratch bytes=800 arena after reset=0
round 4 total=404950 scratch bytes=800 arena after reset=0
round 5 total=504950 scratch bytes=800 arena after reset=0
recycled second[0] = 99 (leftover, not zero)
after explicit init: 0
```

**Discussion.**

The numbers tell the story. Each round allocates a hundred `i64`s -- 800
bytes of scratch -- and after `arena_reset` the arena usage is back to
the same mark it started the round with, round after round. Without the
reset, five rounds would leave 4000 bytes behind; a million rounds would
leave 800 megabytes and a trap. With it, the millionth round costs
exactly what the first cost. This is the memory discipline of Tok's own
native IDE, whose first version allocated in its redraw path without
resetting and trapped on a real desktop; the fix was precisely this
pattern, mark around the frame's scratch, reset after painting. When a
Tok program is long-running, look for the mark/reset pair; when it is
missing, you have found the leak.

The contract has one sharp edge, demonstrated at the end: reset space
keeps its old contents. `second[0]` reads 99, the value `first` left
behind, because the bump pointer rewound and the next allocation landed
on the same bytes. The zero-fill guarantee of Unit 13 applies to fresh
arena pages only. So recycled buffers must be initialised by their new
owner, every element that will be read. In practice this is rarely a
burden -- scratch buffers are usually written before they are read, as
`scratch_round` writes every element -- but a counting array that relied
on fresh zeros will silently count from last round's totals if it is
allocated in recycled space. Initialise explicitly and the distinction
disappears.

The deeper discipline is about what may survive a reset. Anything
allocated after the mark -- slices, closure environments, struct fields
pointing into scratch -- dangles after `arena_reset`, and Tok does not
check this for you; using a dangling slice reads whatever the next
tenant wrote. The pattern that keeps you safe is visible in the
program's shape: `scratch_round` returns an `i64` summary, a value, not
a slice into its buffer. Copy results out into storage allocated before
the mark, or return values, and let everything else die with the reset.
If a function allocates scratch internally and returns a slice, document
whose arena region the result lives in; that sentence is the lifetime
annotation Tok asks for, in prose, where a human will read it.

Marks nest naturally. A function can take its own mark, do scratch work,
and reset to it, inside a caller that does the same, provided resets
happen in reverse order of marks -- the stack discipline again.
Resetting to a mark that is negative or beyond current use traps with
`trap: bad arena mark`, so a stale or fabricated mark fails loudly
instead of rewinding into live data. What the trap cannot catch is
resetting to a valid mark whose allocations someone still holds; that is
the dangling case above, and it is on you. Keep marks close to their
resets, in the same function, and the pairing stays obvious.

When is mark/reset the wrong tool? When lifetimes genuinely interleave
-- a cache that grows while requests come and go, a scene graph built
incrementally -- a single bump arena with resets cannot express 'free
this middle piece'. Tok's answer is to allocate long-lived data first
(before any mark you reset to), keep scratch in the resettable region,
and, for truly dynamic structures, manage a free list inside a slice
yourself, as index-based structures (Unit 4) make easy. The arena is a
phase allocator; design your program in phases and it is never in your
way.

**Pitfalls.**

- Slices allocated after the mark dangle after reset. Return values or
  copy results into pre-mark storage; never return scratch slices across
  a reset.
- Recycled space is not re-zeroed. Initialise every element you will
  read, especially counting arrays that fresh allocation would have
  zeroed.
- Reset in reverse order of marks. Resetting past an inner mark while
  inner scratch is still in use corrupts that work silently.
- A bad mark traps, but a valid mark reset at the wrong time does not.
  Keep mark and reset in the same function so the pairing is visible.
- Allocating in a loop without reset is a leak with a trap at the end.
  If a loop allocates, it should reset, preallocate, or have a
  documented bound.

**Exercise.**

Simulate five requests: for request `r` from 1 to 5, take a mark,
allocate a 50-element `i64` buffer, fill it with `r`, sum it, print the
sum and the arena usage relative to the mark, then reset. After the
loop, print the arena mark and confirm it equals the mark taken before
the loop.

**Solution.**

```tok
// Exercise solution: per-request scratch with mark/reset.
fn main() !io {
  before := arena_mark()
  for r in 1..6 {
    mark := arena_mark()
    buf := alloc(i64, 50)
    total := 0
    for i in 0..len(buf) {
      buf[i] = r
      total += buf[i]
    }
    print("request ")
    print(r)
    print(" sum=")
    print(total)
    print(" scratch=")
    print(arena_mark() - mark)
    print(" bytes\n")
    arena_reset(mark)
  }
  print("arena before=")
  print(before)
  print(" after=")
  print(arena_mark())
  print("\n")
}
```

```text
request 1 sum=50 scratch=400 bytes
request 2 sum=100 scratch=400 bytes
request 3 sum=150 scratch=400 bytes
request 4 sum=200 scratch=400 bytes
request 5 sum=250 scratch=400 bytes
arena before=0 after=0
```

### Unit 15: Parallel arrays: structure of arrays

Unit 1 stored books as a slice of structs: each book's fields together,
one element per book. The transpose of that layout -- one slice per
field, element `i` of every slice describing the same entity -- is
called parallel arrays, or structure-of-arrays. It sounds like a step
backwards, toward the loose variables structs rescued you from, and
sometimes it is. But when a computation touches one field of many
entities -- sum every score, update every x position -- parallel arrays
keep exactly the data being touched dense in memory, with no unrelated
fields interleaved, and they make sorting by one field a matter of
permuting a single index array while the data stays put.

The program ranks players by score. Names, scores, and games live in
three slices; an index slice is bubble-sorted by looking through it at
the scores, so the ranking is a permutation and the underlying data
never moves. That index-permutation trick is the workhorse of this
layout, and you will meet it again in compilers (sorting symbols),
emulators (sorting events), and anywhere several orderings of the same
data must coexist.

```tok
// Parallel arrays: one slice per field, sorted via indices.
fn main() !io {
  names := alloc([]u8, 5)
  scores := alloc(i64, 5)
  games := alloc(i64, 5)
  names[0] = "ada";  scores[0] = 87; games[0] = 10
  names[1] = "bo";   scores[1] = 92; games[1] = 11
  names[2] = "cy";   scores[2] = 78; games[2] = 9
  names[3] = "di";   scores[3] = 92; games[3] = 12
  names[4] = "ed";   scores[4] = 85; games[4] = 10

  // Rank by score, best first, by sorting an index array.
  // The data slices never move; only the permutation does.
  order := alloc(i64, 5)
  for i in 0..5 { order[i] = i }
  for i in 0..5 {
    for j in 0..4 {
      if scores[order[j]] < scores[order[j + 1]] {
        tmp := order[j]
        order[j] = order[j + 1]
        order[j + 1] = tmp
      }
    }
  }
  print("ranking:\n")
  for k in 0..5 {
    i := order[k]
    print(k + 1)
    print(". ")
    print(names[i])
    print(" score=")
    print(scores[i])
    print(" games=")
    print(games[i])
    print(" avg=")
    print(scores[i] / games[i])
    print("\n")
  }

  // Field-at-a-time computation touches one dense slice.
  total := 0
  for s in scores { total += s }
  print("total score=")
  print(total)
  print(" mean=")
  print(total / len(scores))
  print("\n")
}
```

```text
ranking:
1. bo score=92 games=11 avg=8
2. di score=92 games=12 avg=7
3. ada score=87 games=10 avg=8
4. ed score=85 games=10 avg=8
5. cy score=78 games=9 avg=8
total score=434 mean=86
```

**Discussion.**

The sort is the heart of the unit, so read it carefully. `order` starts
as the identity permutation 0,1,2,3,4. The bubble sort compares
`scores[order[j]]` with `scores[order[j+1]]` -- scores looked up through
the permutation -- and swaps permutation entries, never scores. At the
end, `order` lists player indices from best to worst, and printing walks
the permutation, gathering each player's fields from the three slices.
The original order of the data is untouched, so a second ranking -- by
games played, say -- is a second permutation, and both can exist at
once. With a slice of structs, sorting moves whole structs and destroys
the original order unless you copy; here orderings are cheap, composable
data.

Ties reveal a subtlety: `bo` and `di` both score 92, and `bo` ranks
first because the bubble sort only swaps on strictly-less, so equal
elements keep their original relative order. That is a stable sort, and
stability is often what you want -- earlier-registered players win ties
-- but it must be a decision, not an accident. If ties should break by
games played, the comparison becomes a two-key test through the
permutation, still without moving data. Write the tie rule in a comment
wherever ranking matters; leaderboards have been argued over for less.

When is this layout actually faster? When the hot loop touches one field
of many entities. Summing `scores` streams one dense slice of `i64`s;
the equivalent over `[]Player` strides through memory touching one field
per struct, dragging names and games through the cache unused. Tok's
optimiser vectorises simple slice loops, and a dense `[]i64` is the
shape it vectorises best. Conversely, when code touches all fields of
one entity at a time -- printing a player, simulating one particle fully
-- the struct layout keeps that entity in one cache line and wins. The
rule is to match layout to access pattern: field-at-a-time wants
parallel arrays, entity-at-a-time wants structs, and many programs use
structs for clarity until a profile argues otherwise.

The cost of parallel arrays is discipline. Nothing in the type system
keeps `names`, `scores`, and `games` the same length or keeps index `i`
meaning the same player in all three; that invariant lives in your head
and your comments. The standard mitigation is to bundle the slices in a
struct -- `struct Players { names:[][]u8, scores:[]i64, games:[]i64,
n:i64 }` -- so they travel together, are allocated together, and grow
together (Unit 16's pattern applied per field). Bundled that way,
parallel arrays stop being loose variables and become a deliberate data
layout with a name.

There is also a middle path worth knowing: keep the slice of structs as
the source of truth, and extract a parallel array for one hot
computation, discarding it after. Extraction is one pass, the
computation runs dense, and clarity survives. Data layout is not a
marriage; it is a per-computation choice, and the arena makes temporary
layouts cheap, especially with mark/reset reclaiming them.

**Pitfalls.**

- Parallel slices must stay the same length and index-aligned. Bundle
  them in a struct and allocate/grow them together; never resize one
  alone.
- Sorting indices leaves data unmoved, which is the point -- but a stale
  permutation after data changes ranks the new data by old positions.
  Rebuild permutations after mutation.
- Tie behaviour depends on the comparison: strictly-less swapping is
  stable. Decide the tie rule and comment it.
- Indexing through a permutation, `scores[order[j]]`, is two bounds-
  checked loads. Correct first; the optimiser handles the common shapes.
- Do not reach for parallel arrays by default. Structs are clearer;
  switch layouts when the access pattern or a profile says so.

**Exercise.**

Simulate particles with parallel arrays: `xs`, `ys`, `vxs`, `vys` for
three particles starting at (0,0), (10,5), (20,0) with velocities (1,2),
(-1,1), (0,-3). Advance three steps (position += velocity), printing all
positions after each step.

**Solution.**

```tok
// Exercise solution: particles as parallel arrays.
fn main() !io {
  xs := [0, 10, 20]
  ys := [0, 5, 0]
  vxs := [1, -1, 0]
  vys := [2, 1, -3]
  for step in 1..4 {
    for i in 0..3 {
      xs[i] += vxs[i]
      ys[i] += vys[i]
    }
    print("step ")
    print(step)
    print(": ")
    for i in 0..3 {
      print("(")
      print(xs[i])
      print(",")
      print(ys[i])
      print(") ")
    }
    print("\n")
  }
}
```

```text
step 1: (1,2) (9,6) (20,-3) 
step 2: (2,4) (8,7) (20,-6) 
step 3: (3,6) (7,8) (20,-9) 
```

### Unit 16: A growable buffer: capacity, length, doubling

Slices have a fixed length, but programs accumulate: lines read, tokens
lexed, results collected, bytes built. The growable buffer is the
standard bridge -- a struct holding a backing slice (the capacity), a
count of live elements (the length), and a push operation that doubles
the backing store when it fills. Doubling is the crucial choice: it
makes the average cost per push constant, because the expensive copy of
`n` elements is paid for by the `n` cheap pushes that follow it. Growing
by a fixed increment, by contrast, copies quadratically and turns a
million pushes into a billion element copies.

Tok has no generics, so the buffer is written for `i64` here and adapted
per element type; the exercise adapts it to bytes for building text.
Because structs are values, `push` takes a `Buf` and returns the
possibly-reallocated `Buf`, and callers write `b = push(b, v)`. That
spelling makes the reallocation visible at every call site -- nobody can
hold a stale header and wonder why their buffer stopped growing -- which
is the value-semantics style you have seen throughout this part.

```tok
// A growable i64 buffer: length vs capacity, doubling growth.
struct Buf { data:[]i64, n:i64 }

fn new_buf() -> Buf {
  ret Buf{data:alloc(i64, 4), n:0}
}

fn push(b:Buf, v:i64) -> Buf {
  if b.n == len(b.data) {
    bigger := alloc(i64, len(b.data) * 2)
    for i in 0..b.n { bigger[i] = b.data[i] }
    b.data = bigger
  }
  b.data[b.n] = v
  b.n += 1
  ret b
}

fn pop(b:Buf) -> Buf {
  if b.n > 0 { b.n -= 1 }
  ret b
}

fn buf_sum(b:Buf) -> i64 {
  total := 0
  for i in 0..b.n { total += b.data[i] }
  ret total
}

fn show(b:Buf) !io {
  print("len=")
  print(b.n)
  print(" cap=")
  print(len(b.data))
  print(" contents: ")
  for i in 0..b.n { print(b.data[i]); print(" ") }
  print("\n")
}

fn main() !io {
  b := new_buf()
  show(b)
  for v in [10, 20, 30, 40, 50] {
    b = push(b, v)
    print("pushed ")
    print(v)
    print(" -> len=")
    print(b.n)
    print(" cap=")
    print(len(b.data))
    print("\n")
  }
  for v in [60, 70, 80, 90] { b = push(b, v) }
  show(b)
  print("sum=")
  print(buf_sum(b))
  print("\n")
  b = pop(b)
  b = pop(b)
  show(b)
  // The live elements as a slice, for functions taking []i64.
  live := sub(b.data, 0, b.n)
  print("live slice len=")
  print(len(live))
  print(" first=")
  print(live[0])
  print(" last=")
  print(live[len(live) - 1])
  print("\n")
}
```

```text
len=0 cap=4 contents: 
pushed 10 -> len=1 cap=4
pushed 20 -> len=2 cap=4
pushed 30 -> len=3 cap=4
pushed 40 -> len=4 cap=4
pushed 50 -> len=5 cap=8
len=9 cap=16 contents: 10 20 30 40 50 60 70 80 90 
sum=450
len=7 cap=16 contents: 10 20 30 40 50 60 70 
live slice len=7 first=10 last=70
```

**Discussion.**

Length and capacity are different numbers and the program prints both so
the distinction stays concrete. Length (`n`) is how many elements are
live; capacity (`len(data)`) is how many the backing store can hold
before growing. Pushing the fifth element into a capacity-4 buffer
triggers the first growth to 8, and the ninth push grows to 16. Between
growths, push is a store and an increment. The old backing stores are
abandoned in the arena -- not freed, because nothing is -- which is why
a buffer that grows to a million elements has consumed about two million
elements of arena in total across its abandoned incarnations. For a
long-lived buffer in a looping program, that argues for allocating a
generous initial capacity or resetting around phases, the usual arena
arithmetic.

The amortised argument for doubling is worth being able to reproduce:
growths happen at 4, 8, 16, 32, ... elements, copying 4 + 8 + 16 + ...
elements in total, a geometric series bounded by twice the final size.
So `n` pushes copy fewer than `2n` elements overall, an average of two
copies per push, constant. Grow-by-one-hundred, by contrast, copies
roughly `n*n/200` elements -- quadratic -- and the difference is not
academic: it is the difference between a lexer that handles a megabyte
of source instantly and one that visibly stalls. When you write a
buffer, double. When you read someone else's, check that they did.

`pop` only decrements `n`; the popped value remains in the backing store
beyond the live region, overwritten by the next push. That is correct
and sufficient -- the live region is defined by `n`, and everything
reads through it. The `live` slice at the end, `sub(b.data, 0, b.n)`, is
how a buffer hands its contents to functions expecting `[]i64`: a header
over exactly the live prefix, sharing storage. Remember it shares:
pushing after taking `live` may reallocate, leaving `live` pointing at
the abandoned store with the old contents -- not corrupt, but stale.
Take the slice when you are done pushing, or copy it if it must outlive
further pushes.

Returning the buffer from `push` is the Tok idiom, and it prevents a
classic bug. In pointer-based languages, growth invalidates pointers
into the old store, and every holder must be updated; forgetting one is
a use-after-free. Here, the only header that matters is the one `push`
returns, and the call site `b = push(b, v)` is where it updates. A
caller who writes `push(b, v)` without assigning gets a buffer that
never grows in their hands -- the pushed element lands in a copy -- and
the mistake is visible in the source as a discarded return value. Value
semantics turns a memory-safety bug into a logic bug you can see.

Variants are mechanical: a byte buffer for building text (the exercise),
a struct-element buffer for collecting records, a buffer of slices for
collecting lines. Each is the same fifteen lines with the element type
changed, which is the no-generics tax paid honestly. What does not
change is the shape: backing slice, live count, doubling push, live-
prefix slice for consumers. Learn the shape once and you can write it
for any element type in your sleep, which is the point of working it
here in full.

**Pitfalls.**

- Always assign the result: `b = push(b, v)`. Discarding it pushes into
  a copy and your buffer never changes.
- Grow by doubling, not by a fixed increment. Fixed growth is quadratic
  copying and will stall on large inputs.
- A `sub` of the backing store goes stale after a growing push. Take
  live slices after pushing finishes, or copy the elements.
- Abandoned backing stores stay in the arena. Size the initial capacity
  generously for buffers that will grow large, or reset around phases.
- `pop` on an empty buffer here is a no-op by design; if underflow
  should be an error in your program, return `!Buf` or check `n` at the
  call site.

**Exercise.**

Adapt the buffer to bytes: a `Text` struct with `data:[]u8` and `n:i64`,
a `push_byte` that doubles, and a `push_text` that appends a whole
`[]u8`. Build the string `tok!` by pushing `"to"`, then `'k'`, then
`"!\n"`, print it via its live slice, and print length and capacity.

**Solution.**

```tok
// Exercise solution: a growable byte buffer for text.
struct Text { data:[]u8, n:i64 }

fn push_byte(t:Text, c:u8) -> Text {
  if t.n == len(t.data) {
    bigger := alloc(u8, len(t.data) * 2)
    for i in 0..t.n { bigger[i] = t.data[i] }
    t.data = bigger
  }
  t.data[t.n] = c
  t.n += 1
  ret t
}

fn push_text(t:Text, s:[]u8) -> Text {
  for c in s { t = push_byte(t, c) }
  ret t
}

fn main() !io {
  t := Text{data:alloc(u8, 2), n:0}
  t = push_text(t, "to")
  t = push_byte(t, 'k')
  t = push_text(t, "!\n")
  print(sub(t.data, 0, t.n))
  print("len=")
  print(t.n)
  print(" cap=")
  print(len(t.data))
  print("\n")
}
```

```text
tok!
len=5 cap=8
```

### Unit 17: Modules: splitting a program with use

One file is the right size for a small program and the wrong size for a
compiler. Tok's module system is deliberately the smallest thing that
works: a leading `use "math.tok"` line includes another file's
declarations into the same namespace, paths are relative to the
importing file, each file is included once however many times it is
used, and include cycles are an error. There are no namespaces to
qualify, no export lists, and no separate compilation -- the compiler
reads the whole program as one merged source, which keeps cross-file
calls exactly as fast and exactly as checkable as same-file calls.

Because every program in this book must compile as a single file, the
runnable program below is the single-file analogue: the same helpers a
multi-file program would split across `math.tok` and `text.tok`,
gathered in one file with comments marking the seams. The discussion
then shows precisely what changes when you cut along those seams --
which is almost nothing, and that near-nothing is the design.

```tok
// Single-file analogue of a three-file program. In the real
// layout, the first section is math.tok, the second is
// text.tok (which itself uses math.tok), and main.tok begins
// with two lines:  use "math.tok"   and   use "text.tok".
// The merged program the compiler sees is this file.

// ---- math.tok: pure numeric helpers ----
fn square(n:i64) -> i64 { ret n * n }
fn cube(n:i64) -> i64 { ret n * square(n) }
fn clamp_i64(x:i64, lo:i64, hi:i64) -> i64 {
  if x < lo { ret lo }
  if x > hi { ret hi }
  ret x
}

// ---- text.tok: reporting helpers (uses math.tok) ----
fn banner(n:i64) !io {
  print("square=")
  print(square(n))
  print(" cube=")
  print(cube(n))
  print("\n")
}

fn bar(label:[]u8, value:i64, width:i64) !io {
  print(label)
  print(" ")
  filled := clamp_i64(value, 0, width)
  for i in 0..width {
    if i < filled { print("#") } else { print(".") }
  }
  print(" ")
  print(value)
  print("\n")
}

// ---- main.tok: the program itself ----
fn main() !io {
  banner(4)
  print(square(9))
  print("\n")
  bar("cpu", 7, 10)
  bar("mem", 13, 10)
  bar("net", 3, 10)
}
```

```text
square=16 cube=64
81
cpu #######... 7
mem ########## 13
net ###....... 3
```

**Discussion.**

Here is the cut, precisely. Save the first section as `math.tok`. Save
the second as `text.tok` with `use "math.tok"` as its first line,
because `banner` and `bar` call `square`, `cube`, and `clamp_i64`. Save
the third as `main.tok` beginning with `use "math.tok"` and `use
"text.tok"`. Compile `main.tok` and the output is byte-identical to the
single file above. The diamond -- `main` uses `math` directly and again
through `text` -- is handled by include-once: `math.tok` enters the
program a single time, so its functions are defined once. A cycle,
`a.tok` using `b.tok` using `a.tok`, is rejected with an error rather
than merged in some arbitrary order; if two files truly need each
other's declarations, they are one module wearing two names, and Tok
makes you admit it.

One namespace means names must be unique across the whole program. There
is no `math.square` versus `text.square`; there is `square`, once. In a
small language this is a feature -- every name means one thing
everywhere, and searching the codebase for a definition has exactly one
hit -- but it puts a duty on naming: prefix helpers with their module's
concern when a collision is plausible, as `clamp_i64` here hints at a
family. The compiler is your ally: a duplicate definition is an error
naming both sites, so collisions are caught at build time, not
discovered as one file silently shadowing another.

Order within the merged program does not matter for functions: `banner`
calls `square` whether `math.tok` was included before or after
`text.tok`, because declarations are gathered before bodies are checked.
Globals are the exception to keep in mind: top-level `name := expr`
initialisers run in source order before `main`, so a global in one file
that reads a global from another file depends on include order. Keep
cross-file global dependencies rare and obvious, or initialise inside
`main` where the order is written in one place.

What modules do not give you is also worth stating. There is no privacy:
every function in an included file is callable from everywhere, so a
module's interface is a convention documented in its header comment, not
a compiler-enforced boundary. There is no versioning, no package
registry, and no separate compilation to speed rebuilds -- the whole
program is one compilation, which for Tok-sized programs is fast enough
that the simplicity wins. And there is no dynamic loading; the set of
files is fixed when you compile. Programs that need plugin-style
extension use dispatch tables (Unit 9) inside one binary instead.

The practical guidance is simple. Keep a program in one file until
scrolling hurts or two people need to edit different parts; then cut
along the seams that already exist in your comments, one concern per
file, with `use` lines at the top and a header comment saying what the
file is for. Tok's own compiler, the tok-tools, and the example in
`examples/modules/` all follow this shape. The merged-namespace design
means refactoring across files is moving text, not rewiring imports --
the cheapest possible reorganisation, which is exactly what a token-lean
language should offer.

**Pitfalls.**

- `use` lines must lead the file, before other declarations, and paths
  are relative to the importing file, not to where you run the compiler.
- Include cycles are errors. If two files need each other, merge them or
  extract the shared part into a third file both can use.
- One namespace: duplicate function or global names across files are
  compile errors. Prefix helpers when a collision is plausible.
- Global initialisers run in merged source order. Cross-file global
  dependencies make include order load-bearing; initialise in `main`
  instead.
- There is no privacy or export list. A module's public interface is its
  header comment and your discipline; name internal helpers accordingly.

**Exercise.**

Restructure the unit's program in your head into files, then write the
single-file analogue of a different split: a `stats` section with
`mean(xs:[]i64) -> i64` and `max_of(xs:[]i64) -> i64`, a `report`
section whose `summarise(label:[]u8, xs:[]i64) !io` prints both, and a
`main` that summarises `[4, 8, 15, 16, 23, 42]`. Mark the seams with
comments naming the files and their `use` lines.

**Solution.**

```tok
// Exercise solution: stats.tok + report.tok + main.tok,
// merged. report.tok would begin: use "stats.tok"
// main.tok would begin: use "stats.tok" / use "report.tok"

// ---- stats.tok ----
fn mean(xs:[]i64) -> i64 {
  total := 0
  for x in xs { total += x }
  ret total / len(xs)
}

fn max_of(xs:[]i64) -> i64 {
  best := xs[0]
  for x in xs {
    if x > best { best = x }
  }
  ret best
}

// ---- report.tok (uses stats.tok) ----
fn summarise(label:[]u8, xs:[]i64) !io {
  print(label)
  print(": n=")
  print(len(xs))
  print(" mean=")
  print(mean(xs))
  print(" max=")
  print(max_of(xs))
  print("\n")
}

// ---- main.tok ----
fn main() !io {
  summarise("readings", [4, 8, 15, 16, 23, 42])
}
```

```text
readings: n=6 mean=18 max=42
```

### Unit 18: Files: readfile, writefile, and an in-memory analogue

Real programs persist. Tok's file interface is four builtins, all
requiring `!io`: `readfile(path)` returns the file's bytes as a `[]u8`,
or an empty slice on any failure; `writefile(path, data)` writes bytes
and returns `bool` success; and the error-value forms `tryreadfile(path)
-> ![]u8` and `trywritefile(path, data) -> !i64` report failure as
`err(code)` for programs that propagate with `?`. An empty file counts
as failure for the `try` forms, matching `readfile`'s empty-slice
convention, so 'no bytes' has one meaning everywhere. On bare-metal
targets with no filesystem, the defined behaviour is failure -- empty
slice, `false`, `err` -- never a crash.

Every program in this book must run identically anywhere, with no
dependence on files already on your disk, so the runnable program below
is an in-memory analogue: a tiny filesystem struct with `mem_write` and
`mem_read` shaped exactly like the real builtins, including `![]u8`
failure for a missing name. Learn the shapes here; the discussion maps
each one to the real builtin, and swapping the analogue for the disk is
a two-line change once your program is allowed to touch it.

```tok
// In-memory analogue of the file builtins: same shapes,
// no disk. mem_read mirrors tryreadfile (-> ![]u8),
// mem_write mirrors writefile (-> bool).
struct MemFs {
  names:[][]u8,
  datas:[][]u8,
  n:i64
}

fn new_fs() -> MemFs {
  ret MemFs{names:alloc([]u8, 8), datas:alloc([]u8, 8), n:0}
}

fn mem_write(fs:MemFs, name:[]u8, data:[]u8) -> MemFs {
  for i in 0..fs.n {
    if fs.names[i] == name {
      fs.datas[i] = data
      ret fs
    }
  }
  fs.names[fs.n] = name
  fs.datas[fs.n] = data
  fs.n += 1
  ret fs
}

fn mem_read(fs:MemFs, name:[]u8) -> ![]u8 {
  for i in 0..fs.n {
    if fs.names[i] == name { ret ok(fs.datas[i]) }
  }
  ret err(404)
}

fn count_lines(data:[]u8) -> i64 {
  lines := 0
  for c in data {
    if c == '\n' { lines += 1 }
  }
  ret lines
}

fn load_and_count(fs:MemFs, name:[]u8) -> !i64 {
  data := mem_read(fs, name)?
  ret ok(count_lines(data))
}

fn main() !io {
  fs := new_fs()
  fs = mem_write(fs, "notes.txt", "one\ntwo\nthree\n")
  fs = mem_write(fs, "empty.txt", "")
  fs = mem_write(fs, "notes.txt", "one\ntwo\n")
  print("files stored: ")
  print(fs.n)
  print("\n")
  print("notes.txt lines: ")
  print(match load_and_count(fs, "notes.txt") {
    Ok(n) => n,
    Err(e) => 0 - e
  })
  print("\nmissing.txt lines: ")
  print(match load_and_count(fs, "missing.txt") {
    Ok(n) => n,
    Err(e) => 0 - e
  })
  print("\nempty.txt bytes: ")
  print(match mem_read(fs, "empty.txt") {
    Ok(d) => len(d),
    Err(e) => 0 - e
  })
  print("\n")
}
```

```text
files stored: 2
notes.txt lines: 2
missing.txt lines: -404
empty.txt bytes: 0
```

**Discussion.**

The mapping to the real builtins is direct. Where the analogue writes
`mem_write(fs, name, data)` and threads the updated filesystem through
the return value, a disk program writes `ok := writefile("notes.txt",
data)` and checks the boolean; where the analogue reads with
`mem_read(fs, name)?` inside a `!i64` function, a disk program writes
`data := tryreadfile("notes.txt")?` in exactly the same position. The
`?` propagation, the `match` at the boundary, and the error-code
discipline are identical, which is why the analogue teaches the real
thing. The older defined-failure forms remain for quick programs: `data
:= readfile(path)` with `len(data) == 0` signalling failure, and
`writefile` returning `false`. Prefer the `try` forms in anything
layered, because they compose with `?` and cannot be silently ignored.

Two conventions deserve emphasis. First, an empty file is failure for
`tryreadfile`, just as `readfile` returns an empty slice for both
missing and empty files. That conflation is deliberate -- most programs
that read a whole file treat 'nothing there' uniformly -- but notice the
analogue differs: `mem_read` happily returns the empty stored file, and
the program prints its zero length. If your program must distinguish
empty from missing on disk, that distinction is not available from these
builtins; design so it does not matter, for instance by treating an
empty config as a missing config and using defaults either way. Second,
`writefile` replaces the whole file, as `mem_write` replaces the stored
data; there is no append builtin, so appending means read, extend in a
buffer (Unit 16), write back.

Memory is the other half of file work. `readfile` allocates the file's
bytes in the arena, so reading files in a loop without reclaiming grows
the arena by a file per iteration. The mark/reset pattern of Unit 14 is
the standard shape: mark, read, process, copy out the summary, reset. A
compiler reading source files, or a tool scanning a directory, lives or
dies by this discipline. Conversely, data you keep -- a loaded table, a
parsed document -- should be allocated before any mark you reset to, or
copied there, so a later reset cannot pull it from under you.

Paths are `[]u8` byte strings, interpreted by the operating system as
usual, relative to the process's working directory. There is no path
type, no directory listing builtin, and no metadata query in the core
language; programs that need those reach them through `extern fn` C
interop or are handed paths as command-line arguments (`nargs()` and
`arg(n)`, also `!io`). That minimalism is consistent with the rest of
Tok: the builtins cover the whole-file read/write that most tools need,
and everything richer is a library decision, made explicitly, in the
open.

A final word on testing. The analogue pattern used here -- a struct
standing in for the filesystem, with the same function shapes -- is how
you test file-processing logic without touching a disk: build a `MemFs`
with known contents, run the logic, assert on values. Because the shapes
match the builtins, the tested logic transfers unchanged. Deterministic
tests with no filesystem state are faster, parallel-safe, and immune to
the leftover-file bugs that plague disk-based test suites; this book's
no-dependence-on-your-disk rule is the same instinct, applied to
teaching.

**Pitfalls.**

- `readfile` returns an empty slice on failure and for an empty file;
  `tryreadfile` returns `err` for both. Do not design logic that must
  tell missing from empty using these builtins.
- File reads allocate in the arena. Reading in a loop needs mark/reset
  (Unit 14) or the arena grows by a file per iteration.
- `writefile` replaces the whole file; there is no append. Read, extend
  in a growable buffer, and write back.
- Check the `bool` from `writefile` or use `trywritefile` with `?`. An
  unchecked failed write is data loss with no message.
- Paths are relative to the working directory, not to the source file
  (unlike `use` paths, which are relative to the importing file).

**Exercise.**

Extend the analogue: write a `mem_append(fs, name, extra)` that reads
the existing data (or treats missing as empty), concatenates in a fresh
arena buffer, and writes it back, returning the updated `MemFs`. Append
`"world\n"` to a file containing `"hello "`, append `"first\n"` to a
brand-new file, and print both files' contents.

**Solution.**

```tok
// Exercise solution: append via read, concat, write back.
struct MemFs { names:[][]u8, datas:[][]u8, n:i64 }

fn mem_write(fs:MemFs, name:[]u8, data:[]u8) -> MemFs {
  for i in 0..fs.n {
    if fs.names[i] == name { fs.datas[i] = data; ret fs }
  }
  fs.names[fs.n] = name
  fs.datas[fs.n] = data
  fs.n += 1
  ret fs
}

fn mem_read(fs:MemFs, name:[]u8) -> ![]u8 {
  for i in 0..fs.n {
    if fs.names[i] == name { ret ok(fs.datas[i]) }
  }
  ret err(404)
}

fn concat(a:[]u8, b:[]u8) -> []u8 {
  out := alloc(u8, len(a) + len(b))
  for i in 0..len(a) { out[i] = a[i] }
  for i in 0..len(b) { out[len(a) + i] = b[i] }
  ret out
}

fn mem_append(fs:MemFs, name:[]u8, extra:[]u8) -> MemFs {
  old := match mem_read(fs, name) {
    Ok(d) => d,
    Err(e) => ""
  }
  ret mem_write(fs, name, concat(old, extra))
}

fn show(fs:MemFs, name:[]u8) !io {
  print(name)
  print(": ")
  print(match mem_read(fs, name) {
    Ok(d) => d,
    Err(e) => "<missing>\n"
  })
}

fn main() !io {
  fs := MemFs{names:alloc([]u8, 8), datas:alloc([]u8, 8), n:0}
  fs = mem_write(fs, "greet.txt", "hello ")
  fs = mem_append(fs, "greet.txt", "world\n")
  fs = mem_append(fs, "new.txt", "first\n")
  show(fs, "greet.txt")
  show(fs, "new.txt")
}
```

```text
greet.txt: hello world
new.txt: first
```

### Unit 19: Promises I: clamp and the ledger

Everything so far has been checked by running: tests, examples, printed
output. Promises are Tok's step beyond running. A `promise` clause
states what a caller must guarantee, an `ensures` clause states what the
function guarantees back, and compiling with `--prove` makes the
compiler prove -- mathematically, for every input satisfying the
promise, before any code runs -- that the body keeps its word. The proof
is compile-time only, with zero runtime cost: proved code compiles to
exactly the code it compiles to without the clauses. This is math
proofing for security in the small: the properties that must never fail,
stated in one line each, checked by a computer instead of by hope.

The program proves the two canonical examples. `clamp` can never return
outside its bounds, whatever it is handed. A ledger transfer conserves
total supply and never drives a balance negative, with the conservation
law also stated as a struct invariant that every function returning a
`Ledger` must re-establish. Compile it with `python3 tokc.py prog.tok
--target x86_64 --exe --prove -o prog` and the proof runs before code
generation; break a clause -- claim `clamp` returns at most `cap - 1`,
say -- and the build fails with a counterexample.

```tok
// Promises: proved with --prove before the code runs.
//   python3 tokc.py prog.tok --target x86_64 --exe --prove
fn clamp(x:i64, cap:i64) -> i64
  promise cap >= 0 && cap <= 1000000
  ensures ret <= cap && ret >= 0
{
  if x < 0 { ret 0 }
  if x > cap { ret cap }
  ret x
}

struct Ledger { supply:i64, a:i64, b:i64,
  invariant supply == a + b && a >= 0 && b >= 0 }

fn transfer(p:Ledger, amt:i64) -> Ledger
  promise amt >= 0 && amt <= p.a
  ensures ret.supply == p.supply &&
          ret.a == p.a - amt && ret.b == p.b + amt
{
  q := p
  q.a -= amt
  q.b += amt
  ret q
}

fn main() !io {
  print("clamp(150, 100) = ")
  print(clamp(150, 100))
  print("\nclamp(-5, 100) = ")
  print(clamp(-5, 100))
  print("\nclamp(42, 100) = ")
  print(clamp(42, 100))
  print("\n")
  led := Ledger{supply:100, a:70, b:30}
  led = transfer(led, 20)
  print("after moving 20: a=")
  print(led.a)
  print(" b=")
  print(led.b)
  print(" supply=")
  print(led.supply)
  print("\n")
  led = transfer(led, 50)
  print("after moving 50: a=")
  print(led.a)
  print(" b=")
  print(led.b)
  print(" supply=")
  print(led.supply)
  print("\n")
}
```

```text
clamp(150, 100) = 100
clamp(-5, 100) = 0
clamp(42, 100) = 42
after moving 20: a=50 b=50 supply=100
after moving 50: a=0 b=100 supply=100
```

**Discussion.**

Read `clamp`'s clauses as a contract with two sides. The caller promises
`cap` is a sane bound; in exchange the function ensures the result lies
in `[0, cap]`. Note what the promise does not constrain: `x` itself,
which may be any `i64` at all, negative, huge, whatever a user typed.
The proof covers all of those inputs, not the three the program happens
to print. That universality is the difference between a proof and a test
suite: tests sample the input space, the checker reasons about all of
it, including the overflow corner -- the checker also proves no
intermediate wraps, so the mathematical argument and the machine
arithmetic agree. If the promise were too weak to rule out overflow, the
proof would fail and say so, rather than proving a fiction.

The ledger shows why this matters for security. The invariant `supply ==
a + b && a >= 0 && b >= 0` is the conservation law of the whole system:
money is neither minted nor destroyed, and no balance goes negative.
Under `--prove`, that invariant is assumed for struct arguments and
proved for struct returns on every path -- even in functions with no
clauses of their own -- so a `transfer` variant that quietly created
money, `q.b += amt + 1`, would not compile. `transfer`'s own `ensures`
is stronger still, pinning each field's new value. This is the Rattle-
style demo that motivated promises: a token ledger where the supply rule
is not a comment, not a test, but a theorem the build enforces.

Shape rules keep promises honest and tractable. Proved functions are
pure -- no `!io`, because effects are not yet part of the proof story --
with `i64`, `[]i64`, struct-of-`i64`/`[]i64`, or `!T` parameters and
returns; `ensures` is required whenever `promise` or `decreases`
appears; clauses are ordinary boolean expressions over parameters,
fields, and `ret`. Clauses are always shape-validated, even without
`--prove`, so malformed promises never rot silently in the source, but
the proof itself runs only when you ask for it. That split lets you
develop with clauses present and pay the proving cost in the builds that
matter, while the emitted assembly is identical either way, modulo
source comments.

Be clear-eyed about what a proof does not do. It proves the promise you
wrote, nothing else: not that the promise captures what you actually
wanted, not that keys are managed well, not that the economics make
sense. `promise true ensures true` proves instantly and means nothing.
The discipline is writing promises worth proving -- conservation,
bounds, non-negativity, monotonicity -- and the checker's job is to make
them stick against every future edit, including edits by an AI author
who cannot be trusted to re-derive the invariant by eye. That pairing,
AI writes it and math checks it, is the selling point, and it is why
promises sit alongside token-saving as a headline feature of the
language.

When a proof fails, the compiler says which side goal could not be
proved and, for plain `i64` functions, hunts a counterexample: concrete
inputs that break the clause. Treat that output as a failing test with
the smallest possible reproduction. Either the body is wrong, the
promise is too weak (the caller must guarantee more), or the ensures is
too strong (you claimed more than the body delivers) -- and
distinguishing those three is exactly the design conversation the
contract exists to force.

**Pitfalls.**

- Without `--prove` no proof runs; clauses are only shape-validated. Put
  `--prove` in the build you ship, not just in your editor.
- Proved functions must be pure. An `!io` function cannot carry
  promises; split the pure decision from the printing, as this unit does
  with `main`.
- A weak promise proves little. If `clamp` promised `cap <= 1000000` but
  ensured nothing about the lower bound, negative results would be
  unrepresentable only by luck.
- Overflow is part of the proof: unbounded arithmetic that might wrap
  will fail to prove. Bound your inputs in the promise, as `cap <=
  1000000` does.
- The proof covers the clauses you wrote, not your intentions. State
  conservation and non-negativity explicitly; the checker will not
  invent them for you.

**Exercise.**

Write proved `withdraw(bal:i64, amt:i64) -> i64` promising `amt >= 0 &&
amt <= bal && bal <= 1000000000` and ensuring the result is `bal - amt`
and non-negative, plus proved `deposit` promising the sum stays within
the same bound and ensuring the result is `bal + amt` and at least
`bal`. In `main`, start from 500, withdraw 120, deposit 45, and print
each balance. Compile with `--prove`.

**Solution.**

```tok
// Exercise solution: proved withdraw and deposit.
// Compile with --prove to check the clauses.
fn withdraw(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal && bal <= 1000000000
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}

fn deposit(bal:i64, amt:i64) -> i64
  promise amt >= 0 && bal >= 0 && bal + amt <= 1000000000
  ensures ret == bal + amt && ret >= bal
{
  ret bal + amt
}

fn main() !io {
  bal := 500
  print("start=")
  print(bal)
  print("\n")
  bal = withdraw(bal, 120)
  print("after withdraw 120: ")
  print(bal)
  print("\n")
  bal = deposit(bal, 45)
  print("after deposit 45: ")
  print(bal)
  print("\n")
}
```

```text
start=500
after withdraw 120: 380
after deposit 45: 425
```

### Unit 20: Promises II: loop invariants and decreases

A loop is where proofs go to be interesting. To prove a property of code
that iterates, the checker needs to know what is true every time around
-- the loop invariant -- and, for loops whose termination is not obvious
from their shape, a measure that strictly decreases, proving the loop
cannot run forever. Tok spells both in the loop header: `for cond
invariant F decreases E { ... }`. The checker proves the invariant holds
on entry (initiation), that one iteration preserves it (preservation),
and combines it with the exit condition to prove what follows (exit).
With `decreases`, it also proves the measure is non-negative and
strictly smaller each iteration, which is total correctness: the loop
not only ends with the right answer, it ends.

The program proves two things. `count_to` counts with a condition loop,
an invariant bounding the counter, and a decreases measure, ensuring it
returns exactly `n`. `sum_down` recurses, with a `decreases n` clause
proving termination and an `ensures` bounding the sum. Compile with
`--prove`, as in the previous unit; then try weakening an invariant and
watch the proof refuse, which is the fastest way to learn what
invariants are for.

```tok
// Loop invariant + decreases, and recursive decreases.
// Compile with --prove: both are checked before codegen.
fn count_to(n:i64) -> i64
  promise n >= 0 && n <= 1000000
  ensures ret == n
{
  i := 0
  for i < n invariant i >= 0 && i <= n decreases n - i {
    i += 1
  }
  ret i
}

fn sum_down(n:i64) -> i64
  promise n >= 0 && n <= 100
  ensures ret >= 0 && ret <= n * 100
  decreases n
{
  if n == 0 { ret 0 }
  ret n + sum_down(n - 1)
}

fn sum_range(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0 && ret <= n * 1000
{
  total := 0
  for i in 0..n invariant total >= 0 && total <= i * 1000 {
    total += i
  }
  ret total
}

fn main() !io {
  print("count_to(42) = ")
  print(count_to(42))
  print("\ncount_to(0) = ")
  print(count_to(0))
  print("\nsum_down(10) = ")
  print(sum_down(10))
  print("\nsum_down(100) = ")
  print(sum_down(100))
  print("\nsum_range(10) = ")
  print(sum_range(10))
  print("\nsum_range(100) = ")
  print(sum_range(100))
  print("\n")
}
```

```text
count_to(42) = 42
count_to(0) = 0
sum_down(10) = 55
sum_down(100) = 5050
sum_range(10) = 45
sum_range(100) = 4950
```

**Discussion.**

`count_to` is the smallest complete example of the method. The invariant
`i >= 0 && i <= n` must hold when the loop is first reached (`i` is 0,
`n` is non-negative by promise: initiation), must be preserved by an
iteration (if `i < n` and `i <= n`, then after `i += 1` still `i <= n`:
preservation), and at exit, invariant plus the negated condition `i >=
n` gives `i == n`, which is exactly the `ensures`. Notice the invariant
is weaker than the final claim -- it says `i` is somewhere in range, not
where -- because it must be true at every loop head, including the
first. Finding the statement that is true initially, preserved by the
body, and strong enough at exit is the whole art of loop proof, and the
checker verifies each leg separately, naming the one that fails.

Termination is the `decreases n - i` clause. The measure must be non-
negative at every loop head -- the invariant gives `i <= n`, so `n - i
>= 0` -- and strictly smaller after each iteration, which `i += 1`
guarantees. A non-negative integer that strictly decreases cannot
decrease forever, so the loop ends: total correctness. Without the
clause, a condition loop is proved only partially -- if it ends, the
answer is right -- because the checker will not guess why it ends. Range
loops and slice loops, like `sum_range`'s `for i in 0..n`, terminate by
construction and reject `decreases` as meaningless; their invariant
still needs stating, and `sum_range`'s invariant bounds the running
total by `i * 1000`, strong enough at exit to give the `ensures` bound.

`sum_down` moves the same ideas to recursion. The `decreases n` clause
on the function promises the measure is non-negative on entry (the
promise gives `n >= 0`) and strictly smaller at the recursive call (`n -
1 < n` on the path where `n != 0`, hence `n >= 1`). The `ensures` bound
`ret <= n * 100` is chosen to be inductive: assuming the recursive call
returns at most `(n - 1) * 100`, adding `n` -- itself at most 100 by
promise -- stays within `n * 100`. A tighter true bound like `n * (n +
1) / 2` is nonlinear and outside the checker's linear-plus-bounded-
products subset; the looser linear bound proves, and for overflow safety
-- the real goal -- loose and proved beats tight and hoped. Choosing
provable bounds is a skill: state the weakest ensures that still
protects the caller.

Overflow runs through all three proofs. `count_to` increments `i` up to
at most a million; `sum_down` adds numbers bounded by its ensures;
`sum_range` accumulates under its invariant bound. In each case the
promise bounds the input so the checker can prove no intermediate wraps,
which is what makes the mathematical argument valid on machine integers.
Remove the `n <= 100` bound from `sum_down` and the proof fails -- not
because the program is wrong for the inputs you tried, but because for
enormous `n` the sum genuinely overflows and the ensures genuinely
breaks. The checker is right, and its refusal points at the missing
bound in your contract.

Know the honest limits. Promises cover pure functions over `i64`, slices
of `i64`, structs of those, and `!T` results; there are no `f64`
promises and no `!io` promises. Nonlinear terms prove only in the
bounded, sign-known subset; truly unbounded products are rejected, not
approximated. Loops without invariants inside proved functions are
rejected rather than guessed at. Within those bounds the checker is
sound -- if it says proved, no input satisfying the promise breaks the
ensures -- and outside them it says so plainly. That combination, strong
guarantees inside a stated fence, is the design; work inside the fence
for the code that must not fail, and let ordinary testing cover the
rest.

**Pitfalls.**

- A condition loop without `decreases` is partial correctness only:
  right answer if it terminates, no proof that it does. Add the measure
  when termination matters.
- The invariant must hold at the first loop head, not just eventually.
  An invariant that becomes true after one iteration fails initiation;
  weaken it or restructure the loop.
- Range and slice loops reject `decreases` -- they terminate by
  construction. They still need an invariant inside a proved function.
- Bounds in the promise are load-bearing for overflow. An unbounded `n`
  that lets intermediates wrap will fail to prove, correctly.
- Choose ensures you can prove inductively. A loose linear bound that
  proves protects callers; a tight nonlinear truth the checker rejects
  protects nobody.

**Exercise.**

Write proved `repeat_add(a:i64, n:i64) -> i64` computing `a` added `n`
times with a condition loop: promise `a` and `n` are each between 0 and
100, ensure the result is between 0 and 10000, and give the loop an
invariant bounding the accumulator by `100 * i` plus a `decreases`
measure. Print `repeat_add(7, 6)`, `repeat_add(100, 100)`, and
`repeat_add(5, 0)`. Compile with `--prove`.

**Solution.**

```tok
// Exercise solution: repeated addition, proved.
// Compile with --prove to check invariant and decreases.
fn repeat_add(a:i64, n:i64) -> i64
  promise a >= 0 && a <= 100 && n >= 0 && n <= 100
  ensures ret >= 0 && ret <= 10000
{
  acc := 0
  i := 0
  for i < n
    invariant i >= 0 && i <= n && acc >= 0 && acc <= 100 * i
    decreases n - i
  {
    acc += a
    i += 1
  }
  ret acc
}

fn main() !io {
  print("repeat_add(7, 6) = ")
  print(repeat_add(7, 6))
  print("\nrepeat_add(100, 100) = ")
  print(repeat_add(100, 100))
  print("\nrepeat_add(5, 0) = ")
  print(repeat_add(5, 0))
  print("\n")
}
```

```text
repeat_add(7, 6) = 42
repeat_add(100, 100) = 10000
repeat_add(5, 0) = 0
```


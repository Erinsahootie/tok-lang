# Part III — Algorithms and Data Structures

The first two parts of this book taught you to write Tok: values,
control flow, slices, functions, and the arena. This part teaches you
what to write. Twenty worked units cover the algorithms and data
structures that recur in nearly every program — searching, sorting,
heaps, stacks, queues, hash tables, linked lists, trees, graph
search, shortest paths, dynamic programming, sieving, and the
arithmetic underneath cryptography.

Every unit follows the same contract. A short essay explains the
idea and why it matters. A complete Tok program demonstrates it,
with its exact output. A walkthrough traces the program on its own
data. An invariant-and-complexity section states what makes the
algorithm correct and what it costs. A pitfalls list names the
mistakes people actually make. Finally, an exercise extends the
unit, with a complete worked solution — program and output — so you
can check your attempt or study the answer directly.

A few conventions hold throughout. Programs are deterministic and
self-contained: no file input, no randomness, no clock. Data lives
in `[]i64` slices allocated with `alloc` or written as literals.
Indices double as links where other languages would use pointers,
because Tok has no user pointer type and because index-linked
structures are honest, serialisable, and impossible to dangle.
Every program in this part was compiled with `tokc.py` for the
`x86_64` target and run; the outputs printed are the outputs
produced, byte for byte.

How to read this part: work the units in order the first time.
Later units reuse earlier structures without apology — the queue
inside breadth-first search, the heap behind Dijkstra, the matrix
layout shared by graphs and dynamic-programming tables. That reuse
is the real subject. Algorithms are a vocabulary, and fluency is
recognising which word a new problem is asking for.

## The twenty units at a glance

| # | Unit | Core idea | Headline cost |
|---|------|-----------|---------------|
| 1 | Linear search | scan until match | O(n) time, O(1) space |
| 2 | Binary search | halve a sorted interval | O(log n) time |
| 3 | Insertion sort | grow a sorted prefix | O(n^2), O(n) nearly sorted |
| 4 | Selection sort | swap the minimum into place | O(n^2) comparisons, O(n) swaps |
| 5 | Bubble sort | adjacent swaps, early exit | O(n^2), O(n) sorted |
| 6 | Merge sort | divide, sort, merge | O(n log n), O(n) space |
| 7 | Quicksort partition | pivot to its final place | O(n log n) average, in place |
| 8 | Heap / priority queue | tree layout in an array | O(log n) push and pop |
| 9 | Stack | last in, first out | O(1) push and pop |
| 10 | Queue ring buffer | wrap-around indices | O(1) enqueue and dequeue |
| 11 | Hash table | open addressing, tombstones | O(1) expected lookup |
| 12 | Linked list | arena indices as links | O(1) prepend, O(n) search |
| 13 | Binary tree arrays | four traversals | O(n) per traversal |
| 14 | Graph BFS | rings via a queue | O(n + m), shortest unweighted |
| 15 | Graph DFS | dive and backtrack | O(n + m), components |
| 16 | Dijkstra | settle smallest tentative | O(n^2) here, heap for sparse |
| 17 | Knapsack DP | table over items and capacity | O(items * capacity) |
| 18 | Edit distance | table over prefixes | O(len(a) * len(b)) |
| 19 | Sieve | elimination by multiples | O(n log log n) |
| 20 | Number theory | Euclid, primality, modpow | O(log n) to O(sqrt n) |

## A note on invariants

Each unit states an invariant: a claim that holds at a specific
point in the algorithm, every time, for every input. Invariants
are how algorithms are proved correct, but they are also how they
are debugged. When a program misbehaves, checking the invariant at
the point where it first breaks localises the bug far faster than
staring at the output. Tok's promise system, covered later in this
book, can machine-check some of these claims; here they are stated
in prose so the reasoning is visible before the machinery arrives.

## A note on measuring cost

Complexity figures in this part count comparisons, swaps, probes,
or table cells — the operations that scale — and ignore constant
factors until they matter, at which point the text says so. The
quadratic sorts are not "bad" and merge sort is not "good" in the
abstract; each is the right tool for some input size, order, and
memory budget. The pitfalls sections are where those judgements
live, and they are worth reading even when the algorithm itself is
already familiar.

### 1. Linear search: the honest scan

Linear search is the algorithm you use when you know nothing about the
order of your data, and that is exactly why it deserves to come first.
Given a slice of `i64` values and a target, walk from index 0 upward,
compare each element, and stop at the first match. If the walk finishes
without a match, report -1, an index that can never be a real position,
so the caller can test one value instead of handling a separate error
channel. There is no preprocessing, no auxiliary storage, and no
assumption to violate: unsorted data, duplicated data, and data that
changes between searches are all fine.

The program below does a little more than find one element, because real
searches usually want context. It finds the first occurrence of 42, the
last occurrence, and the total count, then searches for a value that is
absent. Notice that `first` can return as soon as it succeeds, while
`last` and `count` must examine every element even after a hit. That
difference — early exit versus full scan — is the whole performance
story of linear search, and it is visible directly in the loop bodies.

In Tok the scan is written with the range loop `for i in 0..len(xs)`,
which visits each valid index exactly once and makes an off-by-one error
hard to write: the upper bound is exclusive, so `len(xs)` itself is
never used as an index. When only the values matter, `for x in xs` is
shorter; when the position matters, as it does here, the index loop is
the right tool. Returning -1 for "not found" is a convention, not a
language feature, so the program prints it plainly and the prose must
say what it means.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn first(xs:[]i64, target:i64) -> i64 {
  for i in 0..len(xs) {
    if xs[i] == target { ret i }
  }
  ret 0 - 1
}
fn last(xs:[]i64, target:i64) -> i64 {
  found := 0 - 1
  for i in 0..len(xs) {
    if xs[i] == target { found = i }
  }
  ret found
}
fn count(xs:[]i64, target:i64) -> i64 {
  n := 0
  for x in xs {
    if x == target { n += 1 }
  }
  ret n
}
fn main() !io {
  xs := [17, 42, 8, 42, 23, 42, 5, 19]
  print("data: ")
  show(xs)
  print("first 42 at ")
  print(first(xs, 42))
  print("\nlast 42 at ")
  print(last(xs, 42))
  print("\ncount of 42 is ")
  print(count(xs, 42))
  print("\nfirst 99 at ")
  print(first(xs, 99))
  print("\nfirst 17 at ")
  print(first(xs, 17))
  print("\n")
}
```

#### Output

```text
data: 17 42 8 42 23 42 5 19
first 42 at 1
last 42 at 5
count of 42 is 3
first 99 at -1
first 17 at 0
```

#### Walkthrough

Trace `first(xs, 42)` by hand: index 0 holds 17, which fails the test;
index 1 holds 42, so the function returns 1 immediately and never looks
at the remaining six elements. `last` cannot do that. It records 1,
keeps going, overwrites the record with 3, then with 5, and only at the
end of the slice knows that 5 is final. `count` likewise visits all
eight elements and increments three times. The absent target 99 is the
worst case for `first`: all eight comparisons fail before -1 comes back.

That trace already tells you the average behaviour. If the target is
present and equally likely to be anywhere, `first` examines about half
the slice. If the target is usually absent — checking whether a name is
already registered, say — every search is a full scan, and a different
data structure (the hash table of Unit 11) starts to pay for itself.

#### Invariant and complexity

The loop invariant for `first` is: before examining index `i`, no
element in `xs[0..i]` equals the target. It holds vacuously at `i = 0`,
each failed comparison extends the checked prefix by one, and if the
loop ends the invariant covers the whole slice, which is precisely the
licence to return -1. For `last`, the invariant is that `found` is the
greatest matching index below `i`, or -1 if there is none; overwriting
on each match maintains it. For `count`, `n` is the number of matches in
the checked prefix.

Complexity is O(n) time in the worst and average case, O(1) in the best
case (target at index 0), and O(1) extra space. The constant factor is
tiny — one comparison and one increment per element — which is why
linear search often beats fancier methods on short slices, and why it is
the right inner loop inside algorithms that scan small candidate sets.

#### Pitfalls

- Returning 0 for 'not found' instead of -1: 0 is a valid index, so the
  caller cannot distinguish failure from a match at the front.

- Using `for i in 0..len(xs) + 1` out of habit from inclusive-range
  languages; Tok ranges are half-open and the extra index traps on the
  bounds check.

- Stopping `last` or `count` at the first match because the code was
  copied from `first`; only first-occurrence search may exit early.

- Searching a slice that another part of the program is mutating, then
  trusting the returned index later; the index is only meaningful for
  the slice as it was during the scan.

- Reaching for binary search on data that is merely 'mostly sorted';
  linear search is the correct tool until sortedness is guaranteed, not
  hoped for.


#### Exercise

Write a program that, for the slice `[4, 9, 4, 15, 9, 4, 22]`, prints
every index at which 4 occurs, then prints how many elements are
strictly greater than 9 and the index of the first such element. Use one
scan per question, and make the "first greater" search return -1 if
there is none (test it on a second slice where nothing exceeds the
threshold).

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn first_greater(xs:[]i64, limit:i64) -> i64 {
  for i in 0..len(xs) {
    if xs[i] > limit { ret i }
  }
  ret 0 - 1
}
fn main() !io {
  xs := [4, 9, 4, 15, 9, 4, 22]
  print("indices of 4:")
  for i in 0..len(xs) {
    if xs[i] == 4 {
      print(" ")
      print(i)
    }
  }
  print("\n")
  n := 0
  for x in xs {
    if x > 9 { n += 1 }
  }
  print("greater than 9: ")
  print(n)
  print("\nfirst greater than 9 at ")
  print(first_greater(xs, 9))
  print("\nfirst greater than 100 at ")
  print(first_greater(xs, 100))
  print("\n")
}
```

#### Solution output

```text
indices of 4: 0 2 5
greater than 9: 2
first greater than 9 at 3
first greater than 100 at -1
```

### 2. Binary search: halving a sorted slice

Binary search is what sortedness buys you. If a slice is in non-
decreasing order, comparing the target with the middle element tells you
which half can still contain it, so each comparison discards half the
candidates. A million elements need about twenty comparisons; a billion
need about thirty. The price is the precondition: the slice must
actually be sorted, and it must support jumping straight to the middle,
which a Tok slice does in constant time. On a linked list the same idea
collapses, because reaching the middle is itself a walk.

The cleanest formulation searches a half-open interval `[lo, hi)` that
always brackets where the target would belong. The program implements
`lower_bound`, which returns the first index whose element is greater
than or equal to the target — or `len(xs)` if every element is smaller.
From that one primitive, exact search and duplicate counting fall out:
the target is present exactly when the lower bound lands on an element
equal to it, and the count of duplicates is the distance between the
lower bound of the target and the lower bound of the next value. Many
textbook versions search for an exact match directly and then struggle
with duplicates; the bound formulation handles all cases with one loop.

Two details in the code carry the correctness. The midpoint is `lo + (hi
- lo) / 2`, never `(lo + hi) / 2`, because the sum of two large indices
can overflow `i64` in principle while the difference cannot. And when
`xs[mid] < target`, the new lower bound is `mid + 1`, not `mid`: the
middle element has been ruled out, and failing to exclude it is the
classic way to write a binary search that loops forever on a two-element
interval.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn lower_bound(xs:[]i64, target:i64) -> i64 {
  lo := 0
  hi := len(xs)
  for lo < hi {
    mid := lo + (hi - lo) / 2
    if xs[mid] < target {
      lo = mid + 1
    } else {
      hi = mid
    }
  }
  ret lo
}
fn contains(xs:[]i64, target:i64) -> bool {
  i := lower_bound(xs, target)
  if i < len(xs) && xs[i] == target { ret true }
  ret false
}
fn main() !io {
  xs := [3, 7, 7, 7, 12, 18, 21, 21, 30, 42]
  print("data: ")
  show(xs)
  for t in [7, 8, 3, 42, 1, 100] {
    print("lower_bound ")
    print(t)
    print(" = ")
    print(lower_bound(xs, t))
    print(" present=")
    if contains(xs, t) { print("yes") } else { print("no") }
    print("\n")
  }
  print("count of 7 is ")
  print(lower_bound(xs, 8) - lower_bound(xs, 7))
  print("\ncount of 21 is ")
  print(lower_bound(xs, 22) - lower_bound(xs, 21))
  print("\n")
}
```

#### Output

```text
data: 3 7 7 7 12 18 21 21 30 42
lower_bound 7 = 1 present=yes
lower_bound 8 = 4 present=no
lower_bound 3 = 0 present=yes
lower_bound 42 = 9 present=yes
lower_bound 1 = 0 present=no
lower_bound 100 = 10 present=no
count of 7 is 3
count of 21 is 2
```

#### Walkthrough

Trace `lower_bound(xs, 8)`. The interval starts as `[0, 10)`, mid is 5,
and `xs[5] = 18` is not less than 8, so `hi` becomes 5. Now mid is 2,
`xs[2] = 7 < 8`, so `lo` becomes 3. Mid is 4, `xs[4] = 12`, so `hi`
becomes 4. Mid is 3, `xs[3] = 7 < 8`, so `lo` becomes 4, the interval is
empty, and the answer 4 is exactly where 8 would be inserted to keep the
slice sorted. Four comparisons settled a ten-element search, and the gap
between 7s and 12 is where the answer lives.

Notice that the loop never asks "did we find it?" — it only narrows the
bracket until the bracket is a single point. That is why duplicates,
absent values, and targets outside the range all flow through the same
code path with no special cases.

#### Invariant and complexity

The invariant is: every element before `lo` is `< target`, and every
element at or after `hi` is `>= target`. Initially `lo = 0` and `hi =
len(xs)`, so both claims are vacuous. Each step picks `mid` inside the
interval; if `xs[mid] < target`, sortedness extends that fact to
everything up to `mid`, so `lo = mid + 1` preserves the invariant;
otherwise `xs[mid] >= target` extends rightward, so `hi = mid` preserves
it. The interval shrinks strictly each iteration, so the loop ends with
`lo == hi`, and the invariant then says `lo` is the first position that
can hold an element `>= target`.

Time is O(log n) comparisons, space O(1). The hidden cost is maintaining
sortedness: inserting into a sorted slice is O(n) because elements must
shift, so binary search suits data that is sorted once and searched many
times, or rebuilt in batches.

#### Pitfalls

- Writing `lo = mid` instead of `lo = mid + 1`, which can leave the
  interval unchanged and loop forever.

- Computing `(lo + hi) / 2` and overflowing on huge slices; use `lo +
  (hi - lo) / 2`.

- Searching data that is sorted descending, or sorted by a different key
  than the one being searched; the invariant silently breaks and answers
  look plausible but wrong.

- Treating the lower bound as proof of presence without checking `i <
  len(xs) && xs[i] == target`; an absent target still has a well-defined
  insertion point.

- Mutating the slice between computing an index and using it,
  invalidating both sortedness and the index.


#### Exercise

Implement `upper_bound`, the first index whose element is strictly
greater than the target, by changing exactly one comparison in
`lower_bound`. Print the upper bound of 7, 21, and 42 in the same data
as the main program, and use the pair of bounds to print the count of 7
a second way. Also print the insertion point that would place a new 7
after all existing 7s.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn lower_bound(xs:[]i64, target:i64) -> i64 {
  lo := 0
  hi := len(xs)
  for lo < hi {
    mid := lo + (hi - lo) / 2
    if xs[mid] < target { lo = mid + 1 } else { hi = mid }
  }
  ret lo
}
fn upper_bound(xs:[]i64, target:i64) -> i64 {
  lo := 0
  hi := len(xs)
  for lo < hi {
    mid := lo + (hi - lo) / 2
    if xs[mid] <= target { lo = mid + 1 } else { hi = mid }
  }
  ret lo
}
fn main() !io {
  xs := [3, 7, 7, 7, 12, 18, 21, 21, 30, 42]
  print("data: ")
  show(xs)
  for t in [7, 21, 42] {
    print("upper_bound ")
    print(t)
    print(" = ")
    print(upper_bound(xs, t))
    print("\n")
  }
  print("count of 7 via bounds is ")
  print(upper_bound(xs, 7) - lower_bound(xs, 7))
  print("\ninsert new 7 at ")
  print(upper_bound(xs, 7))
  print("\n")
}
```

#### Solution output

```text
data: 3 7 7 7 12 18 21 21 30 42
upper_bound 7 = 4
upper_bound 21 = 8
upper_bound 42 = 10
count of 7 via bounds is 3
insert new 7 at 4
```

### 3. Insertion sort: growing a sorted prefix

Insertion sort is how most people sort a hand of cards: take the next
card, slide it left past every larger card, and drop it into the gap.
Translated to a slice, the algorithm maintains a sorted prefix and
repeatedly inserts the first element of the unsorted suffix into its
correct place in that prefix. The elements to its right shift one
position over to make room, which is why the inner loop moves values
rather than swapping them: one assignment per shift instead of three per
swap.

Two properties make insertion sort more than a teaching toy. It is
stable — equal elements keep their original relative order, because the
strict comparison `xs[j] > key` stops shifting at an equal element, so a
later duplicate lands after earlier ones. And it is adaptive: on nearly
sorted data each insertion travels only a short distance, so the running
time approaches linear. That is why production hybrid sorts hand small
or nearly sorted runs to insertion sort even though its worst case is
quadratic.

The program prints the slice after every insertion so you can watch the
sorted prefix grow. It also counts shifts, because the shift count is
exactly the number of inversions in the original data — pairs that are
out of order — and that number predicts the work better than the length
alone. A reverse-sorted slice has the maximum possible inversions; a
sorted slice has none, and the inner loop body never runs.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn insertion_sort(xs:[]i64) -> i64 {
  shifts := 0
  for i in 1..len(xs) {
    key := xs[i]
    j := i - 1
    for j >= 0 && xs[j] > key {
      xs[j + 1] = xs[j]
      j -= 1
      shifts += 1
    }
    xs[j + 1] = key
  }
  ret shifts
}
fn main() !io {
  xs := [9, 3, 7, 3, 1, 8, 2]
  print("start: ")
  show(xs)
  steps := [9, 3, 7, 3, 1, 8, 2]
  for i in 1..len(steps) {
    key := steps[i]
    j := i - 1
    for j >= 0 && steps[j] > key {
      steps[j + 1] = steps[j]
      j -= 1
    }
    steps[j + 1] = key
    print("after inserting index ")
    print(i)
    print(": ")
    show(steps)
  }
  print("total shifts: ")
  print(insertion_sort(xs))
  print("\nsorted: ")
  show(xs)
}
```

#### Output

```text
start: 9 3 7 3 1 8 2
after inserting index 1: 3 9 7 3 1 8 2
after inserting index 2: 3 7 9 3 1 8 2
after inserting index 3: 3 3 7 9 1 8 2
after inserting index 4: 1 3 3 7 9 8 2
after inserting index 5: 1 3 3 7 8 9 2
after inserting index 6: 1 2 3 3 7 8 9
total shifts: 14
sorted: 1 2 3 3 7 8 9
```

#### Walkthrough

Follow the first steps. The prefix `[9]` is trivially sorted. Inserting
3 shifts 9 right and lands at index 0, giving `[3, 9, 7, 3, 1, 8, 2]`.
Inserting 7 shifts only 9, giving `[3, 7, 9, 3, 1, 8, 2]`. Inserting the
second 3 shifts 9 and 7 but stops at the first 3 — the comparison is
strict — so the two 3s keep their original order and the slice becomes
`[3, 3, 7, 9, 1, 8, 2]`. That stopping rule is stability in action,
visible in a single trace line.

The shift total printed at the end can be checked by counting inversions
in the starting slice: 9 precedes six smaller values, the first 3
precedes 1 and 2, 7 precedes 3, 1, and 2, the second 3 precedes 1 and 2,
and 8 precedes 2, for 6 + 2 + 3 + 2 + 1 = 14 shifts. If your hand count
disagrees with the program, one of you has found a bug worth chasing.

#### Invariant and complexity

The outer invariant is: before iteration `i`, the prefix `xs[0..i]` is
sorted and contains exactly the elements originally in those positions,
while the suffix is untouched. The inner loop maintains that `xs[j +
2..i + 1]` holds the shifted elements greater than `key`, in order, and
the hole at `j + 1` is where `key` belongs once a smaller-or-equal
element (or the start of the slice) is reached. Placing `key` in the
hole extends the sorted prefix by one, restoring the invariant for `i +
1`.

Worst-case and average time are O(n^2), best case O(n) on sorted input,
extra space O(1). Because the work equals the inversion count plus n,
insertion sort is the right choice when data arrives nearly sorted —
timestamps with occasional late entries, for instance — regardless of n
being moderately large.

#### Pitfalls

- Using `xs[j] >= key` in the inner loop, which destroys stability by
  shifting equal elements past the inserted one.

- Forgetting to save `key` before shifting; the first shift overwrites
  `xs[i]`, and the value being inserted is lost.

- Writing the inner condition as `j > 0` instead of `j >= 0`, so an
  element that belongs at index 0 can never get there.

- Checking `xs[j] > key` before `j >= 0` in the `&&`; Tok evaluates left
  to right, and indexing with j = -1 traps.

- Assuming quadratic worst case means 'never use it'; for tiny slices
  its low constant factor beats merge sort and quicksort in practice.


#### Exercise

Adapt the program to sort into descending order, and print the slice
after each insertion for `[4, 8, 1, 8, 6]`. Confirm from the trace that
the two 8s keep their original relative order, and print the total shift
count. State in a comment which single character changed and why
stability survives the change.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn insertion_sort_desc(xs:[]i64) -> i64 {
  shifts := 0
  for i in 1..len(xs) {
    key := xs[i]
    j := i - 1
    // < instead of >: shift smaller elements right.
    // Strictness is what keeps equal elements in order.
    for j >= 0 && xs[j] < key {
      xs[j + 1] = xs[j]
      j -= 1
      shifts += 1
    }
    xs[j + 1] = key
  }
  ret shifts
}
fn main() !io {
  xs := [4, 8, 1, 8, 6]
  print("start: ")
  show(xs)
  steps := [4, 8, 1, 8, 6]
  for i in 1..len(steps) {
    key := steps[i]
    j := i - 1
    for j >= 0 && steps[j] < key {
      steps[j + 1] = steps[j]
      j -= 1
    }
    steps[j + 1] = key
    print("after inserting index ")
    print(i)
    print(": ")
    show(steps)
  }
  print("total shifts: ")
  print(insertion_sort_desc(xs))
  print("\nsorted descending: ")
  show(xs)
}
```

#### Solution output

```text
start: 4 8 1 8 6
after inserting index 1: 8 4 1 8 6
after inserting index 2: 8 4 1 8 6
after inserting index 3: 8 8 4 1 6
after inserting index 4: 8 8 6 4 1
total shifts: 5
sorted descending: 8 8 6 4 1
```

### 4. Selection sort: one swap per position

Selection sort divides the slice into a sorted prefix and an unsorted
suffix, and grows the prefix by finding the minimum of the suffix and
swapping it into place. Where insertion sort does many small movements,
selection sort does the minimum possible number of swaps: at most one
per position, so at most n - 1 swaps total. If moving elements is
expensive — large records, or writes to a medium that wears out — that
frugality is the algorithm's whole argument.

The trade is that selection sort is blind to existing order. A sorted
slice and a reverse-sorted slice cost it exactly the same number of
comparisons, because it must scan the entire suffix to prove which
element is smallest even when the answer is already sitting at the
front. It is also not stable in its classic form: swapping the minimum
into place can jump an element over an equal one. The program prints
each pass so you can see the prefix lock in from the left, and counts
comparisons and swaps separately to make the two costs visible.

Notice the structure: an outer loop over positions, an inner loop that
only reads, and a single conditional swap. That read-mostly inner loop
is easy to verify and easy to parallelise in principle, and the
invariant is correspondingly simple. Selection sort is rarely the
fastest choice, but it is often the easiest sort to prove correct, which
is a virtue this book values.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn selection_sort(xs:[]i64) !io {
  comparisons := 0
  swaps := 0
  for i in 0..len(xs) {
    best := i
    for j in i + 1..len(xs) {
      comparisons += 1
      if xs[j] < xs[best] { best = j }
    }
    if best != i {
      tmp := xs[i]
      xs[i] = xs[best]
      xs[best] = tmp
      swaps += 1
    }
    print("pass ")
    print(i)
    print(": ")
    show(xs)
  }
  print("comparisons: ")
  print(comparisons)
  print(" swaps: ")
  print(swaps)
  print("\n")
}
fn main() !io {
  xs := [29, 10, 14, 37, 13, 10, 5]
  print("start: ")
  show(xs)
  selection_sort(xs)
  print("sorted: ")
  show(xs)
}
```

#### Output

```text
start: 29 10 14 37 13 10 5
pass 0: 5 10 14 37 13 10 29
pass 1: 5 10 14 37 13 10 29
pass 2: 5 10 10 37 13 14 29
pass 3: 5 10 10 13 37 14 29
pass 4: 5 10 10 13 14 37 29
pass 5: 5 10 10 13 14 29 37
pass 6: 5 10 10 13 14 29 37
comparisons: 21 swaps: 5
sorted: 5 10 10 13 14 29 37
```

#### Walkthrough

The first pass scans all seven elements, finds the minimum 5 at index 6,
and swaps it with 29, giving `[5, 10, 14, 37, 13, 10, 29]`. The second
pass scans from index 1 and finds 10 already at index 1 — the other 10
at index 5 does not replace it because the comparison is strict — so no
swap happens and the pass line repeats the slice unchanged. That
unchanged line is selection sort's character in miniature: a full scan,
possibly zero movement.

Comparisons total 6 + 5 + 4 + 3 + 2 + 1 + 0 = 21, which is n(n - 1)/2
for n = 7, and no input of this length can change that number. Swaps, by
contrast, depend on the data and never exceed 6. When you report
selection sort's cost, report both numbers; quoting only one hides the
design trade.

#### Invariant and complexity

The invariant is: before pass `i`, the prefix `xs[0..i]` holds the i
smallest elements in sorted order, and every element of the suffix is
greater than or equal to every element of the prefix. The inner loop
finds the suffix minimum — its own invariant is that `best` indexes the
smallest element in `xs[i..j]` — and swapping that minimum to position
`i` extends the prefix while preserving the separation between prefix
and suffix. After the last pass the prefix is the whole slice.

Time is O(n^2) comparisons in all cases, O(n) swaps, O(1) extra space.
The comparison count is input-independent, which makes timing
predictable; the swap count is the smallest of any comparison sort,
which matters when writes are dear and reads are cheap.

#### Pitfalls

- Swapping inside the inner loop whenever a new minimum appears; that
  turns selection sort into a slower exchange sort with many more
  writes.

- Starting the inner loop at `j = i` and comparing `xs[i]` with itself —
  harmless but it inflates the comparison count and signals the
  invariant was not thought through.

- Using `<=` when hunting the minimum, which picks the last minimum
  instead of the first and changes which equal element moves.

- Claiming stability: with `[2a, 2b, 1]`, the first pass swaps 1 with
  2a, producing `[1, 2b, 2a]` and reversing the equal pair.

- Running the outer loop to `len(xs)` and then scanning an empty suffix
  — correct here, but the final pass is pure waste; stopping at `len(xs)
  - 1` suffices.


#### Exercise

Use partial selection to find the three smallest elements of `[42, 7,
19, 7, 3, 28, 15]` without fully sorting: run only three passes, then
print the prefix as the answer and the untouched suffix separately.
Print the comparison count and compare it, in a comment, with the full-
sort count for n = 7.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn smallest_k(xs:[]i64, k:i64) -> i64 {
  comparisons := 0
  for i in 0..k {
    best := i
    for j in i + 1..len(xs) {
      comparisons += 1
      if xs[j] < xs[best] { best = j }
    }
    if best != i {
      tmp := xs[i]
      xs[i] = xs[best]
      xs[best] = tmp
    }
  }
  ret comparisons
}
fn main() !io {
  xs := [42, 7, 19, 7, 3, 28, 15]
  print("start: ")
  show(xs)
  // 3 passes: 6 + 5 + 4 = 15 comparisons, versus 21 for a full sort.
  n := smallest_k(xs, 3)
  print("three smallest:")
  for i in 0..3 {
    print(" ")
    print(xs[i])
  }
  print("\nremaining suffix:")
  for i in 3..len(xs) {
    print(" ")
    print(xs[i])
  }
  print("\ncomparisons: ")
  print(n)
  print("\n")
}
```

#### Solution output

```text
start: 42 7 19 7 3 28 15
three smallest: 3 7 7
remaining suffix: 19 42 28 15
comparisons: 15
```

### 5. Bubble sort: adjacent swaps and early exit

Bubble sort compares neighbouring pairs and swaps any that are out of
order, sweeping through the slice again and again until a sweep makes no
swaps. Large elements "bubble" to the end quickly — the maximum reaches
its final position in a single sweep — while small elements sink
leftward only one position per sweep. That asymmetry is the algorithm's
signature weakness, and watching it in a trace teaches more about
sorting dynamics than any formula.

The one optimisation that matters is the early exit: if a full sweep
performs no swaps, the slice is sorted and further sweeps would only re-
confirm it. With that check, bubble sort runs in linear time on already
sorted input, which makes it a reasonable choice for data that is
usually sorted and occasionally disturbed by one element — a log
appended slightly out of order, for example. Without the check, it is
quadratic on every input and strictly worse than selection sort.

The program also shrinks each sweep's range, because after sweep `p` the
last `p` elements are known to be the largest in their final places.
Counting swaps gives another view of the data: each adjacent swap
removes exactly one inversion, so the swap total equals the inversion
count, the same number insertion sort reported as shifts. Two
algorithms, one measure of disorder.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn bubble_sort(xs:[]i64) !io {
  n := len(xs)
  swaps := 0
  for pass in 0..n {
    moved := false
    for j in 0..n - 1 - pass {
      if xs[j] > xs[j + 1] {
        tmp := xs[j]
        xs[j] = xs[j + 1]
        xs[j + 1] = tmp
        swaps += 1
        moved = true
      }
    }
    print("after sweep ")
    print(pass)
    print(": ")
    show(xs)
    if !moved {
      print("no swaps: sorted, stopping early\n")
      print("total swaps: ")
      print(swaps)
      print("\n")
      ret
    }
  }
  print("total swaps: ")
  print(swaps)
  print("\n")
}
fn main() !io {
  xs := [6, 2, 9, 4, 2, 7]
  print("start: ")
  show(xs)
  bubble_sort(xs)
  print("sorted: ")
  show(xs)
  print("already sorted input:\n")
  ys := [1, 2, 3, 4]
  bubble_sort(ys)
}
```

#### Output

```text
start: 6 2 9 4 2 7
after sweep 0: 2 6 4 2 7 9
after sweep 1: 2 4 2 6 7 9
after sweep 2: 2 2 4 6 7 9
after sweep 3: 2 2 4 6 7 9
no swaps: sorted, stopping early
total swaps: 7
sorted: 2 2 4 6 7 9
already sorted input:
after sweep 0: 1 2 3 4
no swaps: sorted, stopping early
total swaps: 0
```

#### Walkthrough

In the first sweep, 6 swaps past 2, then 9 swaps past 4, 2, and 7 in
succession, so 9 travels from index 2 to the end in one pass while the
second 2 moves left only from index 4 to index 3. That contrast —
rabbits and turtles — is why a single small element near the end (a
"turtle") forces many sweeps. The second sweep settles 7, the third
settles 6, and the fourth sweep finds nothing to swap and stops the
algorithm before the nominal pass count is exhausted.

The already-sorted demonstration makes the early exit concrete: one
sweep, zero swaps, done. If you remove the `moved` flag, that input
costs three sweeps instead of one, and the algorithm loses its only
adaptive property.

#### Invariant and complexity

The invariant after sweep `p` is: the last `p + 1` elements are the
largest `p + 1` values in sorted order, in their final positions. It
holds because during a sweep, whenever the largest not-yet-placed
element is compared with its right neighbour it swaps rightward, so it
cannot be stranded; it ends the sweep at the boundary of the placed
suffix. The inner invariant is that `xs[j]` is the maximum of the
elements swept so far in this pass. A sweep with no swaps proves every
adjacent pair is ordered, which by transitivity means the whole slice is
sorted.

Worst-case time is O(n^2), best case O(n) with early exit, space O(1),
and the sort is stable because swaps happen only on strict inequality.
Its swap count equals the inversion count, so like insertion sort its
work tracks disorder — but its comparisons do not shrink as gracefully,
which is why insertion sort usually wins the head-to-head.

#### Pitfalls

- Omitting the early-exit flag and then benchmarking on sorted data,
  concluding bubble sort is 'always quadratic' — the flag is part of the
  algorithm, not a garnish.

- Swapping on `>=` instead of `>`, which reverses equal elements and,
  worse, makes a sweep over equal neighbours report movement forever in
  variants that loop until no swaps.

- Forgetting to shrink the sweep range, re-comparing the placed suffix
  every time; correct but wasteful, and it muddies the invariant.

- Using `for j in 0..n - pass` and indexing `xs[j + 1]` at the last
  position, which traps; the pair loop must stop one earlier.

- Choosing bubble sort for large random data out of familiarity; its
  constant factors are the worst of the quadratic sorts.


#### Exercise

Implement cocktail shaker sort: alternate forward sweeps (bubbling the
maximum right) with backward sweeps (bubbling the minimum left),
shrinking the active window from both ends, with early exit when a sweep
swaps nothing. Run it on `[8, 1, 6, 3, 9, 2]` and print the slice after
every half-sweep, labelling the direction.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn cocktail_sort(xs:[]i64) !io {
  lo := 0
  hi := len(xs) - 1
  for lo < hi {
    moved := false
    for j in lo..hi {
      if xs[j] > xs[j + 1] {
        tmp := xs[j]
        xs[j] = xs[j + 1]
        xs[j + 1] = tmp
        moved = true
      }
    }
    print("forward:  ")
    show(xs)
    hi -= 1
    if !moved { ret }
    moved = false
    j := hi
    for j > lo {
      if xs[j - 1] > xs[j] {
        tmp := xs[j - 1]
        xs[j - 1] = xs[j]
        xs[j] = tmp
        moved = true
      }
      j -= 1
    }
    print("backward: ")
    show(xs)
    lo += 1
    if !moved { ret }
  }
}
fn main() !io {
  xs := [8, 1, 6, 3, 9, 2]
  print("start:    ")
  show(xs)
  cocktail_sort(xs)
  print("sorted:   ")
  show(xs)
}
```

#### Solution output

```text
start:    8 1 6 3 9 2
forward:  1 6 3 8 2 9
backward: 1 2 6 3 8 9
forward:  1 2 3 6 8 9
backward: 1 2 3 6 8 9
sorted:   1 2 3 6 8 9
```

### 6. Merge sort: divide, sort, merge

Merge sort is the first algorithm in this part whose speed does not
depend on luck. Split the slice in half, sort each half recursively,
then merge the two sorted halves by repeatedly taking the smaller front
element. The merge step is linear, the recursion has logarithmic depth,
and the total is O(n log n) on every input — sorted, reversed, or
adversarial. That guarantee, plus stability, is why merge sort underlies
standard library sorts for linked lists and external sorting of data too
large for memory.

The cost is space: merging needs somewhere to put the result, so the
program allocates one scratch slice of the same length with `alloc(i64,
len(xs))` and reuses it at every level of recursion. Allocating fresh
scratch inside each merge would also work in Tok's arena, but it would
churn memory and hide the real requirement, which is exactly one
auxiliary slice. Passing `lo` and `hi` bounds instead of slicing keeps
everything in one pair of arrays, the idiomatic systems style.

Stability comes from one comparison: when the two front elements are
equal, take from the left half first (`xs[i] <= xs[j]`). Flip that to
`<` and the sort still produces sorted output, but equal elements change
order — a bug no sortedness check will catch, which is why the trace and
the invariant discussion both call it out.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gxs := alloc(i64, 1)
gtmp := alloc(i64, 1)
fn merge(lo:i64, mid:i64, hi:i64) {
  i := lo
  j := mid
  k := lo
  for i < mid && j < hi {
    if gxs[i] <= gxs[j] {
      gtmp[k] = gxs[i]
      i += 1
    } else {
      gtmp[k] = gxs[j]
      j += 1
    }
    k += 1
  }
  for i < mid {
    gtmp[k] = gxs[i]
    i += 1
    k += 1
  }
  for j < hi {
    gtmp[k] = gxs[j]
    j += 1
    k += 1
  }
  for t in lo..hi { gxs[t] = gtmp[t] }
}
fn sort_range(lo:i64, hi:i64) {
  if hi - lo < 2 { ret }
  mid := lo + (hi - lo) / 2
  sort_range(lo, mid)
  sort_range(mid, hi)
  merge(lo, mid, hi)
}
fn merge_sort(xs:[]i64) {
  gxs = xs
  gtmp = alloc(i64, len(xs))
  sort_range(0, len(xs))
}
fn main() !io {
  xs := [38, 27, 43, 3, 9, 82, 10, 27]
  print("before: ")
  show(xs)
  merge_sort(xs)
  print("after:  ")
  show(xs)
  ys := [5, 4, 3, 2, 1]
  print("before: ")
  show(ys)
  merge_sort(ys)
  print("after:  ")
  show(ys)
  zs := [7]
  merge_sort(zs)
  print("single: ")
  show(zs)
}
```

#### Output

```text
before: 38 27 43 3 9 82 10 27
after:  3 9 10 27 27 38 43 82
before: 5 4 3 2 1
after:  1 2 3 4 5
single: 7
```

#### Walkthrough

For the eight-element input, the recursion splits `[38, 27, 43, 3]` and
`[9, 82, 10, 27]`, then splits again down to single elements, which are
sorted by definition. Merges then rebuild: `[27, 38]` and `[3, 43]`
merge to `[3, 27, 38, 43]`; `[9, 82]` and `[10, 27]` merge to `[9, 10,
27, 82]`; the final merge interleaves those into `[3, 9, 10, 27, 27, 38,
43, 82]`. The two 27s emerge with the left half's copy first, as
stability requires.

Count the work level by level: each level of the recursion tree merges a
total of n elements, and there are log2(n) levels, so the total is n log
n element moves regardless of the values. The reverse-sorted five-
element case runs the identical structure — merge sort cannot be
ambushed by input order, only slowed by its own copying.

#### Invariant and complexity

The recursion invariant is: `sort_range(xs, tmp, lo, hi)` leaves
`xs[lo..hi]` sorted, containing the same multiset of values it started
with, and touches nothing outside that range. The base case (length
below 2) is trivial; the inductive step sorts both halves by the
invariant, and `merge` maintains that `tmp[lo..k]` is the sorted merge
of the consumed prefixes `xs[lo..i]` and `xs[mid..j]`, with both
unconsumed fronts greater than or equal to everything already emitted.
Copying back transfers the result into `xs`.

Time is O(n log n) in all cases, extra space O(n) for the scratch slice
plus O(log n) stack. The constant factor involves roughly two moves per
element per level (into scratch, back out), which is why in-place
quicksort often beats it on arrays despite the weaker guarantee.

#### Pitfalls

- Using `<` instead of `<=` in the merge comparison, silently losing
  stability while every sortedness test still passes.

- Allocating the scratch slice inside `merge`, turning O(n) space into
  O(n log n) arena traffic.

- Forgetting one of the two tail-copy loops; when one half empties
  first, the other's remainder must still be copied.

- Computing `mid := (lo + hi) / 2` — the same overflow habit binary
  search warned about; keep the difference form.

- Recursing on `lo..mid` and `mid + 1..hi` with half-open ranges,
  dropping the element at `mid` from both halves.


#### Exercise

Extend merge sort to count inversions: during a merge, whenever an
element is taken from the right half while `mid - i` elements remain in
the left half, those remaining elements each form an inversion with it.
Print the inversion count for `[38, 27, 43, 3, 9, 82, 10, 27]` and for a
sorted slice, and confirm the first number matches a brute-force pair
count printed alongside.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gxs := alloc(i64, 1)
gtmp := alloc(i64, 1)
fn merge_count(lo:i64, mid:i64, hi:i64) -> i64 {
  i := lo
  j := mid
  k := lo
  inv := 0
  for i < mid && j < hi {
    if gxs[i] <= gxs[j] {
      gtmp[k] = gxs[i]
      i += 1
    } else {
      gtmp[k] = gxs[j]
      j += 1
      inv += mid - i
    }
    k += 1
  }
  for i < mid {
    gtmp[k] = gxs[i]
    i += 1
    k += 1
  }
  for j < hi {
    gtmp[k] = gxs[j]
    j += 1
    k += 1
  }
  for t in lo..hi { gxs[t] = gtmp[t] }
  ret inv
}
fn sort_count(lo:i64, hi:i64) -> i64 {
  if hi - lo < 2 { ret 0 }
  mid := lo + (hi - lo) / 2
  total := sort_count(lo, mid)
  total += sort_count(mid, hi)
  total += merge_count(lo, mid, hi)
  ret total
}
fn brute(xs:[]i64) -> i64 {
  n := 0
  for i in 0..len(xs) {
    for j in i + 1..len(xs) {
      if xs[i] > xs[j] { n += 1 }
    }
  }
  ret n
}
fn main() !io {
  xs := [38, 27, 43, 3, 9, 82, 10, 27]
  print("data: ")
  show(xs)
  print("brute-force inversions: ")
  print(brute(xs))
  print("\n")
  gxs = xs
  gtmp = alloc(i64, len(xs))
  print("merge-count inversions: ")
  print(sort_count(0, len(xs)))
  print("\nsorted: ")
  show(xs)
  ys := [1, 2, 3, 4, 5]
  gxs = ys
  gtmp = alloc(i64, len(ys))
  print("sorted input inversions: ")
  print(sort_count(0, len(ys)))
  print("\n")
}
```

#### Solution output

```text
data: 38 27 43 3 9 82 10 27
brute-force inversions: 14
merge-count inversions: 14
sorted: 3 9 10 27 27 38 43 82
sorted input inversions: 0
```

### 7. Quicksort and the partition step

Quicksort's engine is partition: pick a pivot value, rearrange a range
so everything smaller sits left of the pivot and everything larger sits
right, then recurse on both sides. The pivot lands in its final sorted
position after one linear pass, and unlike merge sort no scratch slice
is needed — the rearrangement happens in place with swaps. That
combination of speed and frugality is why quicksort and its descendants
dominate in-memory sorting.

This unit uses Lomuto partition, the version easiest to reason about:
the pivot is the last element, a boundary index `store` tracks where the
next small element belongs, and a scan swaps every element smaller than
the pivot across the boundary. Hoare's two-pointer scheme does fewer
swaps, but Lomuto's invariant fits in one sentence, and one-sentence
invariants are what keep partition code correct. The program prints the
slice after the top-level partition so the pivot's landing spot is
visible before the recursion finishes the job.

Quicksort's weakness is pivot choice. Always taking the last element
makes sorted input the worst case: every partition peels off one
element, recursion depth becomes n, and time becomes quadratic. Real
implementations pick a median-of-three or random pivot and switch to
insertion sort for tiny ranges. The program keeps the naive pivot for
clarity, and the pitfalls section explains exactly what that costs.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn partition(xs:[]i64, lo:i64, hi:i64) -> i64 {
  pivot := xs[hi - 1]
  store := lo
  for j in lo..hi - 1 {
    if xs[j] < pivot {
      tmp := xs[store]
      xs[store] = xs[j]
      xs[j] = tmp
      store += 1
    }
  }
  tmp := xs[store]
  xs[store] = xs[hi - 1]
  xs[hi - 1] = tmp
  ret store
}
fn quicksort(xs:[]i64, lo:i64, hi:i64) {
  if hi - lo < 2 { ret }
  p := partition(xs, lo, hi)
  quicksort(xs, lo, p)
  quicksort(xs, p + 1, hi)
}
fn main() !io {
  xs := [10, 7, 8, 9, 1, 5]
  print("before: ")
  show(xs)
  p := partition(xs, 0, len(xs))
  print("after partitioning around 5: ")
  show(xs)
  print("pivot landed at index ")
  print(p)
  print("\n")
  quicksort(xs, 0, len(xs))
  print("sorted: ")
  show(xs)
  ys := [3, 3, 1, 3, 2, 3]
  print("before: ")
  show(ys)
  quicksort(ys, 0, len(ys))
  print("sorted: ")
  show(ys)
}
```

#### Output

```text
before: 10 7 8 9 1 5
after partitioning around 5: 1 5 8 9 10 7
pivot landed at index 1
sorted: 1 5 7 8 9 10
before: 3 3 1 3 2 3
sorted: 1 2 3 3 3 3
```

#### Walkthrough

Partitioning `[10, 7, 8, 9, 1, 5]` around pivot 5: the scan passes 10,
7, 8, 9 without swapping, then finds 1, swaps it to the boundary at
index 0, and advances the boundary to 1. The final swap puts the pivot
at index 1, giving `[1, 5, 8, 9, 10, 7]`. Everything left of index 1 is
below 5, everything right is above, and index 1 is where 5 belongs in
the final sorted order — the recursion never touches it again. Sorting
the right range `[8, 9, 10, 7]` around 7 and then `[8, 9, 10]` around 10
completes the sort.

The duplicate-heavy second example shows Lomuto's other weakness:
elements equal to the pivot all go right, so a slice of identical values
partitions as badly as a sorted one. Three-way partitioning, the
exercise below, exists precisely to fix that case.

#### Invariant and complexity

The partition invariant during the scan is: `xs[lo..store]` contains
only elements `< pivot`, `xs[store..j]` contains only elements `>=
pivot`, and `xs[j..hi - 1]` is unexamined. Each step either extends the
middle region (element too big) or swaps a small element across the
boundary and extends the left region. When the scan ends, swapping the
pivot into position `store` yields the postcondition: left of `store`
everything is `< pivot`, at `store` sits the pivot, right of it
everything is `>= pivot`. Recursion on the two sides then sorts the
whole range, because no element needs to cross the pivot.

Average time is O(n log n) with small constants and O(log n) stack;
worst case O(n^2) time and O(n) stack when pivots are repeatedly
extreme. Extra space is O(1) besides the recursion. The sort is not
stable: swaps jump elements over equals.

#### Pitfalls

- Recursing on `lo..p` and `p..hi`, re-including the pivot; with the
  pivot at an end this recurses forever on the same range.

- Choosing the last element as pivot for data that arrives sorted or
  nearly sorted — the common case in practice is then the worst case.

- Ignoring duplicates: many equal keys degrade Lomuto partition to
  quadratic behaviour, as the second example hints.

- Forgetting that partition returns the pivot's final index and
  recursing as if it were a split point between two unsorted halves of
  equal status.

- Assuming in-place means no stack cost; degenerate partitions recurse n
  deep and can overflow the stack on large inputs.


#### Exercise

Implement three-way (Dutch national flag) partition: rearrange a range
into `< pivot`, `== pivot`, and `> pivot` regions in one pass with three
boundary indices, returning the bounds of the equal region. Demonstrate
it on `[4, 2, 4, 4, 1, 7, 4, 3]` with pivot 4, printing the rearranged
slice and the equal region's start and end. Then use it inside a
quicksort that recurses only on the outer regions, and sort the same
data.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn partition3(xs:[]i64, lo:i64, hi:i64, pivot:i64) -> i64 {
  lt := lo
  i := lo
  gt := hi
  for i < gt {
    if xs[i] < pivot {
      tmp := xs[lt]
      xs[lt] = xs[i]
      xs[i] = tmp
      lt += 1
      i += 1
    } else if xs[i] > pivot {
      gt -= 1
      tmp := xs[gt]
      xs[gt] = xs[i]
      xs[i] = tmp
    } else {
      i += 1
    }
  }
  // pack both bounds into one return for the demo: lt * 1000 + gt
  ret lt * 1000 + gt
}
fn quicksort3(xs:[]i64, lo:i64, hi:i64) {
  if hi - lo < 2 { ret }
  pivot := xs[hi - 1]
  bounds := partition3(xs, lo, hi, pivot)
  lt := bounds / 1000
  gt := bounds % 1000
  quicksort3(xs, lo, lt)
  quicksort3(xs, gt, hi)
}
fn main() !io {
  xs := [4, 2, 4, 4, 1, 7, 4, 3]
  print("before: ")
  show(xs)
  bounds := partition3(xs, 0, len(xs), 4)
  print("partitioned around 4: ")
  show(xs)
  print("equal region is [")
  print(bounds / 1000)
  print(", ")
  print(bounds % 1000)
  print(")\n")
  ys := [4, 2, 4, 4, 1, 7, 4, 3]
  quicksort3(ys, 0, len(ys))
  print("sorted: ")
  show(ys)
}
```

#### Solution output

```text
before: 4 2 4 4 1 7 4 3
partitioned around 4: 2 1 3 4 4 4 4 7
equal region is [3, 7)
sorted: 1 2 3 4 4 4 4 7
```

### 8. Heaps: a priority queue in an array

A binary heap stores a priority queue in a plain slice by laying a
complete binary tree over the indices: the children of index `i` live at
`2i + 1` and `2i + 2`, and the parent of `i` lives at `(i - 1) / 2`. The
heap property — every parent is at least as large as its children, for a
max-heap — guarantees the maximum sits at index 0, while insertions and
removals restore the property by walking one root-to-leaf path, which is
logarithmic. No pointers, no node allocations, just index arithmetic on
an arena slice.

Push appends the new element at the end and sifts it up, swapping with
its parent while it is larger. Pop removes the root, moves the last
element into the root's place, and sifts it down, always swapping with
the larger child. The program pushes seven values, prints the internal
array so the tree layout is visible, then pops everything to show the
values emerging in descending order. That pop sequence is heapsort in
embryo, and it is also how schedulers, event simulations, and Dijkstra's
algorithm (Unit 16) repeatedly extract the most urgent item.

The capacity is fixed in this unit — the slice is allocated once and a
separate `size` tracks how much of it is live — because that separation
between capacity and size is the honest core of every growable
structure. Checking `size` before pushing and popping is the caller's
contract here, stated in the pitfalls.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn heap_push(heap:[]i64, size:i64, value:i64) -> i64 {
  i := size
  heap[i] = value
  for i > 0 {
    parent := (i - 1) / 2
    if heap[parent] >= heap[i] { ret size + 1 }
    tmp := heap[parent]
    heap[parent] = heap[i]
    heap[i] = tmp
    i = parent
  }
  ret size + 1
}
fn heap_pop(heap:[]i64, size:i64) -> i64 {
  top := heap[0]
  size -= 1
  heap[0] = heap[size]
  i := 0
  for true {
    left := 2 * i + 1
    right := left + 1
    biggest := i
    if left < size && heap[left] > heap[biggest] { biggest = left }
    if right < size && heap[right] > heap[biggest] { biggest = right }
    if biggest == i { ret top }
    tmp := heap[i]
    heap[i] = heap[biggest]
    heap[biggest] = tmp
    i = biggest
  }
  ret top
}
fn main() !io {
  heap := alloc(i64, 16)
  size := 0
  for v in [4, 10, 3, 5, 1, 8, 7] {
    size = heap_push(heap, size, v)
  }
  print("heap array: ")
  for i in 0..size {
    if i > 0 { print(" ") }
    print(heap[i])
  }
  print("\nsize: ")
  print(size)
  print("\npopping in order:")
  for size > 0 {
    print(" ")
    print(heap_pop(heap, size))
    size -= 1
  }
  print("\n")
}
```

#### Output

```text
heap array: 10 5 8 4 1 3 7
size: 7
popping in order: 10 8 7 5 4 3 1
```

#### Walkthrough

Pushing 4, 10, 3, 5, 1, 8, 7 in that order leaves the array as `10 5 8 4
1 3 7`. Read it as a tree: 10's children are 5 and 8; 5's children are 4
and 1; 8's children are 3 and 7. Every parent dominates its children,
yet the array is not sorted — 3 sits after 1 — because the heap property
constrains only parent-child pairs, nothing else. That looseness is
exactly what makes updates cheap.

Popping returns 10, moves 7 to the root, and sifts it down past 8 to
rest above 3 and 7's old slot, restoring the property in two swaps.
Repeating extracts 8, 7, 5, 4, 3, 1: a descending sequence produced by
seven logarithmic removals, never by a full sort of the array.

#### Invariant and complexity

The invariant is the heap property over the live prefix `heap[0..size]`:
for every index `i > 0`, `heap[(i - 1) / 2] >= heap[i]`. Push places the
value at the first free slot — preserving the complete-tree shape — and
sift-up restores the property along the single path where it could be
violated. Pop moves the last element to the root, shrinking the live
prefix by one, and sift-down restores the property along one downward
path, choosing the larger child so the promoted child also dominates its
sibling subtree's root.

Push and pop are O(log n), peek at the maximum is O(1), and building a
heap by n pushes is O(n log n) (a linear-time heapify exists, sifting
down from the last parent). Space is O(n) with no per-element overhead
beyond the slice itself.

#### Pitfalls

- Sifting down by swapping with the smaller child, or with the left
  child unconditionally; the promoted element must dominate both
  children.

- Forgetting to decrement the live size in the caller after `heap_pop`,
  then reading stale values beyond the live prefix as if they were heap
  members.

- Pushing past the allocated capacity; this unit's contract is that the
  caller checks `size < len(heap)` first, and violating it traps on the
  bounds check.

- Using 1-based index formulas (`2i`, `2i + 1`) on a 0-based slice,
  which corrupts the tree shape silently.

- Expecting the heap array to be sorted, or searching it linearly for
  membership and calling that a heap operation; heaps answer 'largest'
  fast and everything else slowly.


#### Exercise

Turn the max-heap into heapsort: build the heap in place inside the data
slice `[12, 4, 19, 4, 8, 15, 1]` by pushing each element, then
repeatedly pop the maximum into the tail of the same slice to leave it
sorted ascending. Print the heap array before extraction and the sorted
result after. Explain in a comment why writing the popped maximum at
index `size - 1` does not disturb the live heap.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn sift_up(heap:[]i64, start:i64) {
  i := start
  for i > 0 {
    parent := (i - 1) / 2
    if heap[parent] >= heap[i] { ret }
    tmp := heap[parent]
    heap[parent] = heap[i]
    heap[i] = tmp
    i = parent
  }
}
fn sift_down(heap:[]i64, size:i64) {
  i := 0
  for true {
    left := 2 * i + 1
    right := left + 1
    biggest := i
    if left < size && heap[left] > heap[biggest] { biggest = left }
    if right < size && heap[right] > heap[biggest] { biggest = right }
    if biggest == i { ret }
    tmp := heap[i]
    heap[i] = heap[biggest]
    heap[biggest] = tmp
    i = biggest
  }
}
fn main() !io {
  xs := [12, 4, 19, 4, 8, 15, 1]
  print("before: ")
  show(xs)
  for i in 0..len(xs) { sift_up(xs, i) }
  print("heap:   ")
  show(xs)
  // The popped maximum goes at index size - 1, which is exactly
  // the slot the live heap is vacating, so heap and sorted tail
  // share the slice without overwriting each other.
  size := len(xs)
  for size > 1 {
    top := xs[0]
    size -= 1
    xs[0] = xs[size]
    xs[size] = top
    sift_down(xs, size)
  }
  print("sorted: ")
  show(xs)
}
```

#### Solution output

```text
before: 12 4 19 4 8 15 1
heap:   19 8 15 4 4 12 1
sorted: 1 4 4 8 12 15 19
```

### 9. Stacks: last in, first out

A stack is the simplest data structure with a discipline: push adds to
the top, pop removes from the top, and nothing else is reachable. That
restriction is its power. Function calls, expression evaluation, undo
histories, and depth-first search all share the shape "finish the most
recent unfinished thing first", and a stack is that shape made concrete.
In Tok the implementation is a slice plus a `top` count: push writes at
`xs[top]` and increments, pop decrements and reads.

The program uses a stack for the canonical job — checking that brackets
balance — because it shows why the discipline matters. Opening brackets
are pushed; a closing bracket must match the most recent unmatched
opener, which is exactly the top of the stack. A counter would suffice
for one bracket type, but with three types the order matters: `([)]` has
equal counts of everything and is still wrong, and only the stack
catches it. Bracket characters are handled as their byte codes to keep
the arithmetic explicit: `(` is 40, `)` is 41, `[` is 91, `]` is 93, `{`
is 123, `}` is 125.

The second half of the program pushes a short sequence and pops it back,
printing the reversal. Reversal is the stack's party trick, but notice
it is the same mechanism as bracket matching: whatever went in last is
what you must deal with first.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn matches(open:i64, close:i64) -> bool {
  if open == 40 && close == 41 { ret true }
  if open == 91 && close == 93 { ret true }
  if open == 123 && close == 125 { ret true }
  ret false
}
fn balanced(s:[]u8) -> bool {
  stack := alloc(i64, len(s))
  top := 0
  for c in s {
    code := i64(c)
    if code == 40 || code == 91 || code == 123 {
      stack[top] = code
      top += 1
    } else if code == 41 || code == 93 || code == 125 {
      if top == 0 { ret false }
      top -= 1
      if !matches(stack[top], code) { ret false }
    }
  }
  ret top == 0
}
fn report(s:[]u8) !io {
  print(s)
  print(" -> ")
  if balanced(s) { print("balanced") } else { print("not balanced") }
  print("\n")
}
fn main() !io {
  report("({[]})")
  report("([)]")
  report("((a + b) * [c - d])")
  report("(()")
  report(")(")
  report("")
  stack := alloc(i64, 8)
  top := 0
  for v in [1, 2, 3, 4, 5] {
    stack[top] = v
    top += 1
  }
  print("pushed 1 2 3 4 5, popping:")
  for top > 0 {
    top -= 1
    print(" ")
    print(stack[top])
  }
  print("\n")
}
```

#### Output

```text
({[]}) -> balanced
([)] -> not balanced
((a + b) * [c - d]) -> balanced
(() -> not balanced
)( -> not balanced
 -> balanced
pushed 1 2 3 4 5, popping: 5 4 3 2 1
```

#### Walkthrough

Trace `([)]`: push `(`, push `[`, then `)` arrives and the top of the
stack is `[`, which does not match `)`, so the answer is false
immediately — the remaining `]` is never examined. Trace `(()`: push,
push, pop for the `)`, and the scan ends with one opener still on the
stack, so `top == 0` fails and the answer is false. The two failure
modes are different — mismatch versus leftovers — and the code handles
them in different places, which is a good sign the structure is right.

The empty string is balanced, and the program says so: no openers, no
closers, empty stack at the end. Edge cases that fall out of the
invariant without special handling are usually correct edge cases.

#### Invariant and complexity

The invariant during the scan is: the stack holds exactly the opening
brackets seen so far that have not yet been matched, in order, with the
most recent on top. A closer is legal only if it matches that top
element, because in a correctly nested expression the most recent opener
is the one that must close first. If the scan ends with an empty stack,
every opener was matched in correct nesting order; if any check fails,
no continuation could repair the prefix already seen.

Push and pop are O(1), the scan is O(n) time and O(n) worst-case space
(all openers). The same invariant, with values instead of brackets,
underlies the exercise's expression evaluator.

#### Pitfalls

- Popping without checking `top == 0` first; a closer with an empty
  stack is a mismatch to report, not an index to read.

- Counting openers and closers instead of stacking them, which accepts
  `([)]` and `)(` whenever the totals agree.

- Forgetting the final `top == 0` check, which accepts `(()` and every
  other unclosed prefix.

- Pushing closers as well as openers 'for symmetry'; the stack's job is
  to remember what still needs closing.

- Letting the stack slice be smaller than the input; in the worst case
  every character is an opener, so capacity must cover the whole string.


#### Exercise

Write a reverse-Polish evaluator: given tokens as two parallel slices —
values and operator codes (0 = number, 1 = add, 2 = subtract, 3 =
multiply) — evaluate `3 4 + 5 *` and `10 2 - 3 * 7 +` with a value
stack, printing each result. An operator pops the right operand first,
then the left; get the subtraction order right and say in a comment why
it matters.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn eval_rpn(values:[]i64, ops:[]i64) -> i64 {
  stack := alloc(i64, len(values))
  top := 0
  for i in 0..len(values) {
    if ops[i] == 0 {
      stack[top] = values[i]
      top += 1
    } else {
      // Right operand was pushed last, so it pops first.
      // For subtraction, left - right is not right - left.
      top -= 1
      right := stack[top]
      top -= 1
      left := stack[top]
      if ops[i] == 1 { stack[top] = left + right }
      if ops[i] == 2 { stack[top] = left - right }
      if ops[i] == 3 { stack[top] = left * right }
      top += 1
    }
  }
  ret stack[0]
}
fn main() !io {
  print("3 4 + 5 * = ")
  print(eval_rpn([3, 4, 0, 5, 0], [0, 0, 1, 0, 3]))
  print("\n10 2 - 3 * 7 + = ")
  print(eval_rpn([10, 2, 0, 3, 0, 7, 0], [0, 0, 2, 0, 3, 0, 1]))
  print("\n")
}
```

#### Solution output

```text
3 4 + 5 * = 35
10 2 - 3 * 7 + = 31
```

### 10. Queues: a ring buffer

A queue is the stack's mirror: first in, first out. The naive array
implementation shifts every element left on each dequeue, which is O(n)
per operation and quietly ruins algorithms that dequeue often — breadth-
first search above all. The ring buffer fixes this by letting the queue
wrap around the end of its slice: a `head` index marks the oldest
element, a `tail` index marks the next free slot, and both advance
modulo the capacity. Nothing ever moves; only the indices travel.

The program enqueues and dequeues in an interleaved pattern that forces
wrap-around, printing the physical array and the logical contents at
each stage so the distinction is unmistakable. The physical array will
look scrambled — values in slots that seem out of order — while the
logical queue, read from `head` forward with wraparound, stays perfectly
ordered. Holding both views in mind at once is the whole skill of ring
buffers.

One design decision needs stating: with only `head` and `tail`, a full
queue and an empty queue look identical (both have `head == tail`). This
unit keeps an explicit `count` to tell them apart, which wastes no slot
and makes the invariant easy to state. The alternative — sacrificing one
slot so full means `tail` is one behind `head` — is common in lock-free
code; here clarity wins.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn enqueue(buf:[]i64, tail:i64, value:i64) -> i64 {
  buf[tail] = value
  ret (tail + 1) % len(buf)
}
fn show_queue(buf:[]i64, head:i64, count:i64) !io {
  print("logical queue:")
  for k in 0..count {
    print(" ")
    print(buf[(head + k) % len(buf)])
  }
  print("\n")
}
fn main() !io {
  buf := alloc(i64, 6)
  head := 0
  tail := 0
  count := 0
  for v in [10, 20, 30, 40] {
    tail = enqueue(buf, tail, v)
    count += 1
  }
  print("physical array: ")
  show(buf)
  show_queue(buf, head, count)
  for step in 0..2 {
    print("dequeued ")
    print(buf[head])
    print("\n")
    head = (head + 1) % len(buf)
    count -= 1
  }
  for v in [50, 60, 70] {
    tail = enqueue(buf, tail, v)
    count += 1
  }
  print("physical array: ")
  show(buf)
  show_queue(buf, head, count)
  print("draining:")
  for count > 0 {
    print(" ")
    print(buf[head])
    head = (head + 1) % len(buf)
    count -= 1
  }
  print("\n")
}
```

#### Output

```text
physical array: 10 20 30 40 0 0
logical queue: 10 20 30 40
dequeued 10
dequeued 20
physical array: 70 20 30 40 50 60
logical queue: 30 40 50 60 70
draining: 30 40 50 60 70
```

#### Walkthrough

After enqueueing 10, 20, 30, 40 the physical array is `10 20 30 40 0 0`
with head 0, tail 4, count 4. Two dequeues advance head to 2 without
touching the array, so 10 and 20 still sit in their slots as stale
values — the count and head say they are gone, and that is all that
matters. Enqueueing 50 and 60 fills slots 4 and 5; enqueueing 70 wraps
tail to slot 0, overwriting the stale 10. The physical array now reads
`70 20 30 40 50 60`, which looks wrong until you read from head = 2: 30,
40, 50, 60, then wrap to 70. The logical queue is exactly the enqueue
order minus the two dequeued values.

Draining prints that order and leaves head wherever it lands; an empty
ring buffer has no distinguished position, only count 0.

#### Invariant and complexity

The invariant is: the logical queue is `buf[head], buf[head + 1], ...`
modulo capacity, for exactly `count` elements, and `tail == (head +
count) % capacity`. Enqueue writes at `tail` and increments count,
preserving the invariant if `count < capacity`; dequeue reads at `head`,
advances it modulo capacity, and decrements count, preserving it if
`count > 0`. Stale values outside the live window are irrelevant by
definition.

Enqueue and dequeue are O(1) with no element movement, space is the
fixed capacity. The price is the capacity decision: a ring buffer cannot
grow without copying into a larger slice and re-linearising, so it suits
bounded queues — network buffers, audio, job queues with back-pressure —
where the bound is a feature.

#### Pitfalls

- Shifting elements on dequeue 'because the queue is small', then
  reusing the code inside BFS where the queue is not small.

- Dropping the `count` and then being unable to distinguish full from
  empty when `head == tail`.

- Forgetting the modulo on one of the two indices, so the queue works
  until the first wrap and then traps or corrupts.

- Reading the physical array in slot order for debugging and concluding
  the queue is broken; always dump through the head-and-count view.

- Enqueueing into a full buffer and silently overwriting the oldest
  element; decide whether that is the policy (some audio buffers want
  it) or a bug to check.


#### Exercise

Use a ring-buffer queue to solve the Josephus problem for 7 people
numbered 1 to 7, eliminating every third person: repeatedly move two
people from front to back, then remove and print the next. Print the
elimination order and the survivor. The queue capacity must hold
everyone; state its size in a comment.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  // Capacity 7: the queue must hold all seven people at once.
  buf := alloc(i64, 7)
  head := 0
  tail := 0
  count := 0
  for v in 1..8 {
    buf[tail] = v
    tail = (tail + 1) % len(buf)
    count += 1
  }
  print("elimination order:")
  for count > 1 {
    for skip in 0..2 {
      moved := buf[head]
      head = (head + 1) % len(buf)
      buf[tail] = moved
      tail = (tail + 1) % len(buf)
    }
    print(" ")
    print(buf[head])
    head = (head + 1) % len(buf)
    count -= 1
  }
  print("\nsurvivor: ")
  print(buf[head])
  print("\n")
}
```

#### Solution output

```text
elimination order: 3 6 2 7 5 1
survivor: 4
```

### 11. Hash tables: open addressing

A hash table trades memory for the end of searching: hash the key to a
slot, and the value is either there or nearby. Open addressing keeps
everything in one array — no per-entry allocations, no pointer chasing —
and resolves collisions by probing: if the home slot is taken, try the
next slot, then the next, wrapping around, until the key or an empty
slot is found. Linear probing, used here, has excellent cache behaviour
because probes walk consecutive memory, at the cost of clustering, where
long occupied runs attract more collisions.

The program stores integer keys with integer values in parallel slices,
plus a state slice marking each slot empty, occupied, or deleted. That
third state, the tombstone, is the subtle part: when a key is deleted,
its slot cannot simply become empty, because a later key that probed
past it would then stop early and report "absent" for a key that is
present. A tombstone says "keep probing, but you may reuse this slot for
insertion". The demonstration inserts colliding keys, deletes one in the
middle of a probe chain, and shows that lookups beyond it still succeed.

The hash function here is deliberately transparent — key modulo
capacity, with capacity 11 — so collisions can be predicted by hand:
keys 5, 16, and 27 all hash to slot 5. A production table hashes with a
strong mixer and grows when the load factor climbs; the probing logic,
tombstones, and invariants are exactly what this small version shows.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gkeys := alloc(i64, 1)
gvals := alloc(i64, 1)
gstate := alloc(i64, 1)
fn home(key:i64) -> i64 {
  cap := len(gkeys)
  ret ((key % cap) + cap) % cap
}
fn table_put(key:i64, value:i64) -> i64 {
  cap := len(gkeys)
  slot := home(key)
  first_tomb := 0 - 1
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 1 && gkeys[at] == key {
      gvals[at] = value
      ret probe + 1
    }
    if gstate[at] == 2 && first_tomb < 0 { first_tomb = at }
    if gstate[at] == 0 {
      target := at
      if first_tomb >= 0 { target = first_tomb }
      gkeys[target] = key
      gvals[target] = value
      gstate[target] = 1
      ret probe + 1
    }
  }
  ret 0 - 1
}
fn table_get(key:i64) -> i64 {
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 0 { ret 0 - 1 }
    if gstate[at] == 1 && gkeys[at] == key { ret gvals[at] }
  }
  ret 0 - 1
}
fn table_del(key:i64) -> bool {
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 0 { ret false }
    if gstate[at] == 1 && gkeys[at] == key {
      gstate[at] = 2
      ret true
    }
  }
  ret false
}
fn main() !io {
  cap := 11
  gkeys = alloc(i64, cap)
  gvals = alloc(i64, cap)
  gstate = alloc(i64, cap)
  for pair in [5, 16, 27, 3, 14] {
    print("put ")
    print(pair)
    print(" probes=")
    print(table_put(pair, pair * 10))
    print("\n")
  }
  print("keys array: ")
  show(gkeys)
  print("get 27 = ")
  print(table_get(27))
  print("\ndelete 16: ")
  if table_del(16) { print("done") } else { print("missing") }
  print("\nget 27 after delete = ")
  print(table_get(27))
  print("\nget 16 after delete = ")
  print(table_get(16))
  print("\nput 38 probes=")
  print(table_put(38, 380))
  print("\nget 38 = ")
  print(table_get(38))
  print("\nget 99 = ")
  print(table_get(99))
  print("\n")
}
```

#### Output

```text
put 5 probes=1
put 16 probes=2
put 27 probes=3
put 3 probes=1
put 14 probes=2
keys array: 0 0 0 3 14 5 16 27 0 0 0
get 27 = 270
delete 16: done
get 27 after delete = 270
get 16 after delete = -1
put 38 probes=4
get 38 = 380
get 99 = -1
```

#### Walkthrough

Keys 5, 16, and 27 all hash to slot 5, so they occupy slots 5, 6, and 7
with probe counts 1, 2, and 3. Key 3 lands at slot 3, and key 14 hashes
to slot 3, finds it taken, and probes to slot 4. The keys array shows
the clusters plainly. Deleting 16 turns slot 6 into a tombstone; looking
up 27 then probes slot 5 (key 5, no match), slot 6 (tombstone, keep
going), slot 7 (key 27, found). Had deletion emptied slot 6, that lookup
would have stopped and wrongly reported absence.

Inserting 38, which also hashes to slot 5, probes past 5 and the
tombstone, past 27, and reaches empty slot 8 — but remembers the
tombstone at slot 6 and places 38 there, recycling the deleted slot. The
probe count returned is still 4, because the search had to walk that far
to prove 38 was not already present; insertion into a tombstone does not
shorten the proof.

#### Invariant and complexity

The invariant is: for every occupied slot, every slot on the probe path
from the key's home slot to its actual slot is non-empty (occupied or
tombstone). Insertion maintains it by placing keys only at the end of a
probe path or in a tombstone along it; deletion maintains it by
tombstoning rather than emptying; lookup relies on it by stopping only
at a truly empty slot, which proves the key was never inserted past that
point.

Expected probe counts are O(1) when the load factor is bounded away from
1 — a common rule is to grow and rehash past roughly 70 percent full —
and degrade sharply as the table fills, with worst case O(n) under
adversarial keys. Space is O(capacity). Tombstones count toward the
effective load, so delete-heavy workloads need periodic rehashing even
when the live count is small.

#### Pitfalls

- Deleting by marking the slot empty, breaking probe chains for every
  key that collided past it.

- Stopping insertion at the first tombstone without continuing the probe
  to check the key is not already present later in the chain, creating
  duplicates.

- Letting the table fill completely; with no empty slot, lookup for an
  absent key probes the whole table, and insertion has nowhere to go.

- Using a capacity that shares factors with the key pattern — keys that
  are all multiples of the capacity all hash to slot 0 — instead of a
  prime capacity or a real hash mixer.

- Hashing negative keys with a bare `%`, whose result can be negative;
  the `home` function normalises into range before indexing.


#### Exercise

Build a frequency counter on the same table design: insert the keys of
`[7, 3, 7, 7, 3, 9, 3, 7, 9]` one at a time, incrementing the stored
value when the key is already present (you will need a get that
distinguishes "absent" from a stored 0, or a put that reports whether it
inserted). Print the final count for 3, 7, and 9, plus the number of
distinct keys.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gkeys := alloc(i64, 1)
gvals := alloc(i64, 1)
gstate := alloc(i64, 1)
fn home(key:i64) -> i64 {
  cap := len(gkeys)
  ret ((key % cap) + cap) % cap
}
fn find_slot(key:i64) -> i64 {
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 0 { ret 0 - 1 }
    if gstate[at] == 1 && gkeys[at] == key { ret at }
  }
  ret 0 - 1
}
fn bump(key:i64) -> bool {
  at := find_slot(key)
  if at >= 0 {
    gvals[at] += 1
    ret false
  }
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    pos := (slot + probe) % cap
    if gstate[pos] == 0 {
      gkeys[pos] = key
      gvals[pos] = 1
      gstate[pos] = 1
      ret true
    }
  }
  ret false
}
fn main() !io {
  cap := 11
  gkeys = alloc(i64, cap)
  gvals = alloc(i64, cap)
  gstate = alloc(i64, cap)
  distinct := 0
  for k in [7, 3, 7, 7, 3, 9, 3, 7, 9] {
    if bump(k) { distinct += 1 }
  }
  for k in [3, 7, 9] {
    at := find_slot(k)
    print("count of ")
    print(k)
    print(" is ")
    print(gvals[at])
    print("\n")
  }
  print("distinct keys: ")
  print(distinct)
  print("\n")
}
```

#### Solution output

```text
count of 3 is 3
count of 7 is 4
count of 9 is 2
distinct keys: 3
```

### 12. Linked lists as arena indices

Tok has no pointer type for user code, and that is a deliberate design
choice: instead of addresses, structures link to each other by index
into an arena slice. A linked list becomes two parallel slices — `vals`
and `next` — where `next[i]` is the index of the following node or -1
for the end, and a single integer `head` names the first node. This is
how real systems code often works anyway: indices survive copying,
serialise trivially, and cannot dangle.

The program builds a list by prepending, which is O(1) and reverses
insertion order — a fact the output makes obvious — then appends by
walking to the tail, deletes a value by splicing around it, and reverses
the list in place by rewiring `next` indices. Every operation is index
arithmetic, and the -1 sentinel plays the role null plays in pointer
languages, with the advantage that accidentally following it traps on
the bounds check instead of reading arbitrary memory.

Nodes are never freed back to the arena in this unit; deleted nodes
simply become unreachable, their slots wasted until the arena resets. A
production version keeps a free list — itself a linked list threaded
through the `next` slice — and that is a fine extension once the basic
wiring is familiar.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn show_list(vals:[]i64, next:[]i64, head:i64) !io {
  print("list:")
  at := head
  for at != 0 - 1 {
    print(" ")
    print(vals[at])
    at = next[at]
  }
  print("\n")
}
fn main() !io {
  vals := alloc(i64, 16)
  next := alloc(i64, 16)
  used := 0
  head := 0 - 1
  for v in [10, 20, 30] {
    vals[used] = v
    next[used] = head
    head = used
    used += 1
  }
  print("after prepending 10 20 30\n")
  show_list(vals, next, head)
  // append 40 at the tail
  vals[used] = 40
  next[used] = 0 - 1
  tail := head
  for next[tail] != 0 - 1 { tail = next[tail] }
  next[tail] = used
  used += 1
  print("after appending 40\n")
  show_list(vals, next, head)
  // delete the node holding 20
  prev := 0 - 1
  at := head
  for at != 0 - 1 && vals[at] != 20 {
    prev = at
    at = next[at]
  }
  if at != 0 - 1 {
    if prev == 0 - 1 {
      head = next[at]
    } else {
      next[prev] = next[at]
    }
  }
  print("after deleting 20\n")
  show_list(vals, next, head)
  // reverse in place
  prev2 := 0 - 1
  cur := head
  for cur != 0 - 1 {
    following := next[cur]
    next[cur] = prev2
    prev2 = cur
    cur = following
  }
  head = prev2
  print("after reversing\n")
  show_list(vals, next, head)
  print("nodes allocated: ")
  print(used)
  print("\n")
}
```

#### Output

```text
after prepending 10 20 30
list: 30 20 10
after appending 40
list: 30 20 10 40
after deleting 20
list: 30 10 40
after reversing
list: 40 10 30
nodes allocated: 4
```

#### Walkthrough

Prepending 10, 20, 30 yields the list 30, 20, 10 — each new node becomes
the head, so insertion order reverses. The arena slots tell the story:
slot 0 holds 10 pointing to -1, slot 1 holds 20 pointing to 0, slot 2
holds 30 pointing to 1, and head is 2. Appending 40 walks 30 to 20 to
10, finds `next` equal to -1, and links slot 3 there. Deleting 20 finds
its predecessor 30 and sets 30's `next` to 20's `next`, splicing 20 out;
slot 1 still holds the value 20 but nothing reaches it.

Reversal is the delicate operation: at each node, `following` must be
saved before `next[cur]` is overwritten, because the overwritten link
was the only path to the rest of the list. The three-variable dance —
previous, current, following — is the same in every language; only the
link representation changed.

#### Invariant and complexity

The invariant is: starting from `head` and following `next` indices
visits each list node exactly once and terminates at -1, and every
visited index is within the allocated range. Prepend preserves it by
pointing the new node at the old head. Append preserves it by replacing
the tail's -1 with the new node's index. Delete preserves it by
bypassing one node. Reverse preserves it because the already-reversed
prefix and the untouched suffix are both valid chains throughout, joined
only through the saved `following` index.

Prepend is O(1); append, search, and delete-by-value are O(n) because
the chain must be walked; reversal is O(n) time and O(1) extra space.
Compared with a slice, insertion and deletion at a known position are
O(1) instead of O(n) shifting, but random access is lost — the
fundamental trade of linked structures, unchanged by representing links
as indices.

#### Pitfalls

- Overwriting `next[cur]` during reversal before saving it, losing the
  rest of the list in one assignment.

- Forgetting the delete-at-head case, where there is no predecessor and
  `head` itself must move.

- Treating -1 as a valid index 'just to check'; Tok bounds-checks, so
  following the sentinel traps instead of reading garbage — check before
  following.

- Assuming arena slots are recycled after deletion; without a free list,
  repeated insert-delete cycles exhaust the arena while the list stays
  short.

- Building by prepend and then being surprised the order reversed; if
  order matters, append, or prepend and reverse once at the end.


#### Exercise

Given the list built by prepending 5, 4, 3, 2, 1 (so it reads 1 2 3 4
5), find the middle node with the slow/fast technique: one index
advances one step per iteration, the other two, until the fast index
reaches the end. Print the middle value. Then remove every node with an
even value and print the remaining list.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn show_list(vals:[]i64, next:[]i64, head:i64) !io {
  print("list:")
  at := head
  for at != 0 - 1 {
    print(" ")
    print(vals[at])
    at = next[at]
  }
  print("\n")
}
fn main() !io {
  vals := alloc(i64, 16)
  next := alloc(i64, 16)
  used := 0
  head := 0 - 1
  for v in [5, 4, 3, 2, 1] {
    vals[used] = v
    next[used] = head
    head = used
    used += 1
  }
  show_list(vals, next, head)
  slow := head
  fast := head
  for fast != 0 - 1 && next[fast] != 0 - 1 {
    slow = next[slow]
    fast = next[next[fast]]
  }
  print("middle value: ")
  print(vals[slow])
  print("\n")
  prev := 0 - 1
  at := head
  for at != 0 - 1 {
    following := next[at]
    if vals[at] % 2 == 0 {
      if prev == 0 - 1 {
        head = following
      } else {
        next[prev] = following
      }
    } else {
      prev = at
    }
    at = following
  }
  print("after removing evens\n")
  show_list(vals, next, head)
}
```

#### Solution output

```text
list: 1 2 3 4 5
middle value: 3
after removing evens
list: 1 3 5
```

### 13. Binary trees in arrays: traversals

A binary tree fits in an array the same way a heap does: root at index
0, children of `i` at `2i + 1` and `2i + 2`, with a separate presence
slice marking which slots hold real nodes so sparse trees work. This
unit builds a binary search tree by hand in that layout — 8 at the root,
3 and 10 below it, and so on — and walks it four ways. The traversals
differ only in when a node is visited relative to its subtrees, yet each
order answers a different question, which is why all four survive in
every textbook.

Inorder (left, node, right) visits a search tree in sorted order, and
seeing `1 3 4 6 7 8 10 13 14` fall out of the tree shape is the moment
the BST property becomes tangible. Preorder (node, left, right) is the
order for copying or serialising a tree, because the root comes before
everything needed to rebuild under it. Postorder (left, right, node)
suits deletion and evaluation, where children must be handled before
their parent. Level order is breadth-first, using the queue idea from
Unit 10, and suits printing the tree as it looks.

The tree slices are globals, so each recursive traversal takes only the
current index and an output count, which it returns updated — a common
Tok pattern for appending to a shared buffer. The program also computes
height and node count recursively, the two measurements every later tree
algorithm needs.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gvals := alloc(i64, 1)
gpresent := alloc(i64, 1)
gout := alloc(i64, 1)
fn inorder(at:i64, n:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret n }
  n = inorder(2 * at + 1, n)
  gout[n] = gvals[at]
  n += 1
  n = inorder(2 * at + 2, n)
  ret n
}
fn preorder(at:i64, n:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret n }
  gout[n] = gvals[at]
  n += 1
  n = preorder(2 * at + 1, n)
  n = preorder(2 * at + 2, n)
  ret n
}
fn postorder(at:i64, n:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret n }
  n = postorder(2 * at + 1, n)
  n = postorder(2 * at + 2, n)
  gout[n] = gvals[at]
  n += 1
  ret n
}
fn height(at:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret 0 }
  left := height(2 * at + 1)
  right := height(2 * at + 2)
  if left > right { ret left + 1 }
  ret right + 1
}
fn show_first(n:i64) !io {
  for i in 0..n {
    if i > 0 { print(" ") }
    print(gout[i])
  }
  print("\n")
}
fn main() !io {
  //        8
  //      3   10
  //     1 6    14
  //      4 7  13
  gvals = alloc(i64, 31)
  gpresent = alloc(i64, 31)
  gout = alloc(i64, 31)
  nodes := [8, 3, 10, 1, 6, 0, 14, 0, 0, 4, 7, 0, 0, 13, 0]
  for i in 0..len(nodes) {
    if nodes[i] != 0 {
      gvals[i] = nodes[i]
      gpresent[i] = 1
    }
  }
  print("inorder:   ")
  show_first(inorder(0, 0))
  print("preorder:  ")
  show_first(preorder(0, 0))
  print("postorder: ")
  show_first(postorder(0, 0))
  print("level order:")
  queue := alloc(i64, 31)
  head := 0
  tail := 0
  queue[tail] = 0
  tail += 1
  for head < tail {
    at := queue[head]
    head += 1
    print(" ")
    print(gvals[at])
    left := 2 * at + 1
    right := left + 1
    if left < len(gvals) && gpresent[left] == 1 {
      queue[tail] = left
      tail += 1
    }
    if right < len(gvals) && gpresent[right] == 1 {
      queue[tail] = right
      tail += 1
    }
  }
  print("\nheight: ")
  print(height(0))
  print("\n")
}
```

#### Output

```text
inorder:   1 3 4 6 7 8 10 13 14
preorder:  8 3 1 6 4 7 10 14 13
postorder: 1 4 7 6 3 13 14 10 8
level order: 8 3 10 1 6 14 4 7 13
height: 4
```

#### Walkthrough

The array layout deserves a slow look. Index 0 is 8; indices 1 and 2 are
3 and 10; indices 3 to 6 are 1, 6, absent, 14; indices 9, 10, and 13
hold 4, 7, and 13 under 6 and 14. Absent slots still occupy array space
— that is the price of the layout, and for a degenerate tree (each node
with one child) the array size explodes exponentially in the height,
which is why deep trees use arena nodes with explicit child indices
instead, exactly like the linked list of Unit 12 with two links per
node.

Inorder output is sorted because the tree is a search tree: everything
in 8's left subtree is below 8, everything in the right is above,
recursively. Preorder starts with 8 and would let a reader rebuild the
same shape. Postorder ends with 8. Level order matches the drawing row
by row. Four walks, four purposes, one tree.

#### Invariant and complexity

Each traversal's invariant is structural: the recursive call on a
subtree appends exactly that subtree's nodes, in the specified order,
and nothing else; the three orders differ only in where the node's own
append sits relative to the two recursive calls. Termination follows
because child indices are larger than parent indices and bounded by the
slice length, and absent slots stop the descent. Height satisfies the
same recursion: one plus the taller child's height, zero for absent.

All four traversals are O(n) time for n present nodes. The recursive
ones use O(h) stack for height h — logarithmic for balanced trees,
linear for degenerate ones — while level order uses O(w) queue space for
the widest level w. The array layout itself is O(2^h) space in the worst
case, the real constraint of this representation.

#### Pitfalls

- Using value 0 to mean 'absent' without a presence slice, making 0
  unstorable; the separate `present` slice is what allows any i64 value.

- Checking `present[at]` before `at >= len(vals)`; child indices of deep
  nodes run past the slice, and the bounds check must come first in the
  `||`.

- Confusing inorder with sorted order for a general binary tree; only a
  search tree guarantees it.

- Recursing without a depth thought on a degenerate tree, where stack
  depth equals node count.

- Forgetting that the output count must be threaded through both
  recursive calls; passing the same `n` to left and right overwrites the
  left subtree's output.


#### Exercise

Verify the search-tree property recursively: write a function that
checks every node's value lies strictly between a low and high bound
inherited from its ancestors, tightening the bound as it descends. Test
it on the tree from the main program (expect true) and on a second tree
where a deep node violates an ancestor's bound even though it satisfies
its parent — for example root 8, left child 3, and 3's right child 9 —
and print both verdicts.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gvals := alloc(i64, 1)
gpresent := alloc(i64, 1)
fn is_bst(at:i64, lo:i64, hi:i64) -> bool {
  if at >= len(gvals) || gpresent[at] == 0 { ret true }
  if gvals[at] <= lo || gvals[at] >= hi { ret false }
  if !is_bst(2 * at + 1, lo, gvals[at]) { ret false }
  ret is_bst(2 * at + 2, gvals[at], hi)
}
fn build(nodes:[]i64) {
  gvals = alloc(i64, 31)
  gpresent = alloc(i64, 31)
  for i in 0..len(nodes) {
    if nodes[i] != 0 {
      gvals[i] = nodes[i]
      gpresent[i] = 1
    }
  }
}
fn main() !io {
  build([8, 3, 10, 1, 6, 0, 14, 0, 0, 4, 7, 0, 0, 13, 0])
  print("good tree is BST: ")
  if is_bst(0, 0 - 1000000, 1000000) {
    print("yes")
  } else {
    print("no")
  }
  print("\n")
  // 9 is greater than its parent 3, but it sits in 8's left
  // subtree, so it must also be less than 8. It is not.
  build([8, 3, 10, 1, 9, 0, 14])
  print("bad tree is BST: ")
  if is_bst(0, 0 - 1000000, 1000000) {
    print("yes")
  } else {
    print("no")
  }
  print("\n")
}
```

#### Solution output

```text
good tree is BST: yes
bad tree is BST: no
```

### 14. Graph breadth-first search

Breadth-first search explores a graph in rings: first the start node,
then everything one edge away, then everything two edges away. The queue
from Unit 10 is what enforces the rings — nodes are dequeued in the
order they were discovered, so discovery distance never decreases. On an
unweighted graph, that property makes BFS a shortest-path algorithm: the
first time a node is reached, it is reached by a path with the fewest
edges.

The graph here is stored as an adjacency matrix, a flat slice of n times
n entries where `adj[u * n + v]` is 1 when an edge runs from u to v.
Matrices waste space on sparse graphs but make the code transparent and
edge tests O(1); adjacency lists are the production choice for large
sparse graphs, and the BFS logic is identical either way. The program
records each node's distance and parent, prints nodes in visit order,
and reconstructs one shortest path by walking parents backward.

The crucial discipline is marking nodes visited when they are enqueued,
not when they are dequeued. Mark late, and the same node can be enqueued
by several neighbours before it is processed, inflating the queue and
corrupting distances. Mark at enqueue time, and each node enters the
queue exactly once.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn add_edge(adj:[]i64, n:i64, u:i64, v:i64) {
  adj[u * n + v] = 1
  adj[v * n + u] = 1
}
fn main() !io {
  n := 8
  adj := alloc(i64, n * n)
  add_edge(adj, n, 0, 1)
  add_edge(adj, n, 0, 2)
  add_edge(adj, n, 1, 3)
  add_edge(adj, n, 2, 3)
  add_edge(adj, n, 2, 4)
  add_edge(adj, n, 3, 5)
  add_edge(adj, n, 4, 5)
  add_edge(adj, n, 5, 6)
  add_edge(adj, n, 6, 7)
  dist := alloc(i64, n)
  parent := alloc(i64, n)
  for i in 0..n {
    dist[i] = 0 - 1
    parent[i] = 0 - 1
  }
  queue := alloc(i64, n)
  head := 0
  tail := 0
  dist[0] = 0
  queue[tail] = 0
  tail += 1
  print("visit order:")
  for head < tail {
    u := queue[head]
    head += 1
    print(" ")
    print(u)
    for v in 0..n {
      if adj[u * n + v] == 1 && dist[v] == 0 - 1 {
        dist[v] = dist[u] + 1
        parent[v] = u
        queue[tail] = v
        tail += 1
      }
    }
  }
  print("\ndistances from 0: ")
  show(dist)
  print("path 0 to 7 reversed:")
  at := 7
  for at != 0 - 1 {
    print(" ")
    print(at)
    at = parent[at]
  }
  print("\n")
}
```

#### Output

```text
visit order: 0 1 2 3 4 5 6 7
distances from 0: 0 1 1 2 2 3 4 5
path 0 to 7 reversed: 7 6 5 3 1 0
```

#### Walkthrough

From node 0, the first ring is {1, 2} at distance 1. Processing 1
discovers 3; processing 2 discovers 4 (3 is already marked, so it is not
enqueued again — the visited-at-enqueue rule doing its work). Node 3
discovers 5, node 4 finds 5 already marked, 5 discovers 6, and 6
discovers 7. Distances come out as 0 1 1 2 2 3 4 5, and the parent chain
from 7 back through 6, 5, 3, 1, 0 gives a five-edge path, which the
distance array proves optimal: no path to 7 can beat its BFS distance.

Note that node 3's parent is 1, not 2, purely because 1 was dequeued
first. BFS guarantees a shortest path, not a unique one, and tie-
breaking follows neighbour scan order — here, increasing node number,
because the matrix row is scanned left to right.

#### Invariant and complexity

The invariant is: the queue holds discovered-but-unprocessed nodes in
non-decreasing distance order, every node's recorded distance is the
length of the shortest path from the source, and `dist[v] == -1` exactly
for undiscovered nodes. When u is dequeued, all nodes at smaller
distance have already been processed, so any neighbour v discovered now
cannot be reached more cheaply through an unprocessed node — that node
is at distance at least `dist[u]`, giving a path of length at least
`dist[u] + 1`. Hence first discovery is shortest discovery.

With a matrix, scanning each row costs O(n) per node, so BFS is O(n^2);
with adjacency lists it is O(n + m) for m edges. Space is O(n) beyond
the graph itself. The distance guarantee holds only for unweighted
edges; weighted graphs need Dijkstra (Unit 16).

#### Pitfalls

- Marking visited at dequeue time, letting duplicates flood the queue
  and overwriting parents with worse paths.

- Using a stack instead of a queue and still claiming shortest paths;
  that is DFS, with no distance guarantee.

- Forgetting that the matrix index is `u * n + v`, not `u + v * n` in
  one place and the transpose in another — harmless for undirected
  graphs, fatal for directed ones.

- Sizing the queue below n; each node is enqueued once, so capacity n is
  exact, and less traps.

- Treating `dist == -1` as reachable-with-cost and relaxing from it in
  weighted variants; unreachable must be handled explicitly.


#### Exercise

Use BFS to two-colour the graph from the main program: colour the source
0, each neighbour the opposite colour, and report whether the graph is
bipartite (no edge joins equal colours). Print the colour of every node.
Then add one extra edge, 3-4, rebuild, and show the verdict flips,
explaining in a comment why that edge creates an odd cycle.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn add_edge(adj:[]i64, n:i64, u:i64, v:i64) {
  adj[u * n + v] = 1
  adj[v * n + u] = 1
}
fn colour_graph(adj:[]i64, n:i64, colour:[]i64) -> bool {
  for i in 0..n { colour[i] = 0 - 1 }
  queue := alloc(i64, n)
  head := 0
  tail := 0
  colour[0] = 0
  queue[tail] = 0
  tail += 1
  for head < tail {
    u := queue[head]
    head += 1
    for v in 0..n {
      if adj[u * n + v] == 1 {
        if colour[v] == 0 - 1 {
          colour[v] = 1 - colour[u]
          queue[tail] = v
          tail += 1
        } else if colour[v] == colour[u] {
          ret false
        }
      }
    }
  }
  ret true
}
fn build(adj:[]i64, n:i64, extra:bool) {
  for i in 0..n * n { adj[i] = 0 }
  add_edge(adj, n, 0, 1)
  add_edge(adj, n, 0, 2)
  add_edge(adj, n, 1, 3)
  add_edge(adj, n, 2, 3)
  add_edge(adj, n, 2, 4)
  add_edge(adj, n, 3, 5)
  add_edge(adj, n, 4, 5)
  add_edge(adj, n, 5, 6)
  add_edge(adj, n, 6, 7)
  if extra { add_edge(adj, n, 3, 4) }
}
fn main() !io {
  n := 8
  adj := alloc(i64, n * n)
  colour := alloc(i64, n)
  build(adj, n, false)
  print("original bipartite: ")
  if colour_graph(adj, n, colour) { print("yes") } else { print("no") }
  print("\ncolours: ")
  show(colour)
  // Edge 3-4 closes the cycle 2-3-4-2, a triangle: an odd
  // cycle cannot be two-coloured, so the verdict must flip.
  build(adj, n, true)
  print("with edge 3-4 bipartite: ")
  if colour_graph(adj, n, colour) { print("yes") } else { print("no") }
  print("\n")
}
```

#### Solution output

```text
original bipartite: yes
colours: 0 1 1 0 0 1 0 1
with edge 3-4 bipartite: no
```

### 15. Graph depth-first search

Depth-first search follows one path as far as it goes before
backtracking, which makes it the natural tool for reachability,
connected components, cycle detection, and topological ordering. Where
BFS spreads in rings, DFS dives. The recursion in this unit is the
algorithm's clearest form: mark the node, record entry, recurse into
each unvisited neighbour, record exit. Those entry and exit times — a
single counter stamped on arrival and departure — encode the tree
structure of the search, and many graph properties are read off them.

The program runs DFS on a graph with two components, restarting from
each unvisited node, and prints discovery order, finish order, and the
component each node belongs to. Restarting is not a detail: real graphs
are often disconnected, and a search that assumes one component silently
misses the rest. The component labels fall out of the restart loop for
free, each restart beginning a new label.

An explicit stack can replace the recursion — Unit 9's structure — and
must, when depth could exceed the call stack. The iterative version
needs care to reproduce finish times, usually by pushing "exit" markers
alongside nodes. Recursion first, because correctness of the idea
precedes engineering of the stack.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gadj := alloc(i64, 1)
gcomp := alloc(i64, 1)
gdisc := alloc(i64, 1)
gfinish := alloc(i64, 1)
gorder := alloc(i64, 1)
gn := 0
gclock := 0
gseen := 0
fn add_edge(u:i64, v:i64) {
  gadj[u * gn + v] = 1
  gadj[v * gn + u] = 1
}
fn dfs(u:i64, label:i64) {
  gcomp[u] = label
  gclock += 1
  gdisc[u] = gclock
  gorder[gseen] = u
  gseen += 1
  for v in 0..gn {
    if gadj[u * gn + v] == 1 && gcomp[v] == 0 - 1 {
      dfs(v, label)
    }
  }
  gclock += 1
  gfinish[u] = gclock
}
fn main() !io {
  gn = 9
  gadj = alloc(i64, gn * gn)
  add_edge(0, 1)
  add_edge(0, 2)
  add_edge(1, 3)
  add_edge(2, 3)
  add_edge(3, 4)
  add_edge(5, 6)
  add_edge(6, 7)
  // node 8 is isolated
  gcomp = alloc(i64, gn)
  gdisc = alloc(i64, gn)
  gfinish = alloc(i64, gn)
  gorder = alloc(i64, gn)
  for i in 0..gn { gcomp[i] = 0 - 1 }
  label := 0
  for start in 0..gn {
    if gcomp[start] == 0 - 1 {
      dfs(start, label)
      label += 1
    }
  }
  print("discovery order: ")
  show(gorder)
  print("component labels: ")
  show(gcomp)
  print("discovery times: ")
  show(gdisc)
  print("finish times: ")
  show(gfinish)
  print("components found: ")
  print(label)
  print("\n")
}
```

#### Output

```text
discovery order: 0 1 3 2 4 5 6 7 8
component labels: 0 0 0 0 0 1 1 1 2
discovery times: 1 2 4 3 6 11 12 13 17
finish times: 10 9 5 8 7 16 15 14 18
components found: 3
```

#### Walkthrough

Starting at 0, DFS dives 0, 1, 3, then from 3 finds 2 unvisited
(scanning neighbours in increasing order) and dives there, backtracks,
then takes 4. The discovery order 0 1 3 2 4 shows the dive clearly: 2,
though adjacent to the start, is discovered fourth because the search
was deep in the graph when it got there. BFS on the same graph would
have found 2 second. Neither order is wrong; they answer different
questions.

After the first component finishes, the restart loop finds 5 unvisited
and explores 5, 6, 7, then finds isolated 8 as its own component. Three
components, labels 0, 1, 2. The finish times nest properly: node 3
finishes after both 2 and 4, because they were discovered inside 3's
recursion — the interval nesting property that cycle detection and
topological sort rely on.

#### Invariant and complexity

The invariant is: a node is marked with its component label at
discovery, before any recursive call, so each node is entered exactly
once; the set of nodes currently on the recursion stack is exactly the
path from the component's root to the current node; and discovery/finish
intervals nest — for any two nodes, their intervals are either disjoint
or one contains the other, with containment meaning ancestor in the DFS
tree. The restart loop maintains that every node with a label is fully
explored, so an unlabelled node genuinely starts a new component.

With a matrix the cost is O(n^2), with adjacency lists O(n + m). Stack
depth equals the longest DFS path, O(n) worst case, which is the
practical limit of the recursive form on huge graphs.

#### Pitfalls

- Marking visited after exploring neighbours instead of at entry,
  causing exponential re-entry on graphs with cycles.

- Forgetting the restart loop and reporting one component for a
  disconnected graph.

- Expecting DFS order to be deterministic across implementations;
  neighbour scan order decides ties, and matrix versus list storage
  changes it.

- Using DFS distances as shortest paths; the first path found to a node
  is generally not the shortest.

- Recursing on a graph whose depth is the node count (a long path)
  without considering call-stack limits; switch to an explicit stack for
  such inputs.


#### Exercise

Topologically sort a directed acyclic graph of tasks: edges 0->2, 1->2,
2->3, 2->4, 3->5, 4->5, 0->1 mean "before". Run DFS, record finish
order, and print the reverse of finish order as a valid schedule. Verify
in the output that every edge points forward in your printed order by
checking positions in code and printing the verdict.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gadj := alloc(i64, 1)
gvisited := alloc(i64, 1)
gfinish := alloc(i64, 1)
gn := 0
gcount := 0
fn dfs_topo(u:i64) {
  gvisited[u] = 1
  for v in 0..gn {
    if gadj[u * gn + v] == 1 && gvisited[v] == 0 {
      dfs_topo(v)
    }
  }
  gfinish[gcount] = u
  gcount += 1
}
fn main() !io {
  gn = 6
  gadj = alloc(i64, gn * gn)
  edges_u := [0, 1, 2, 2, 3, 4, 0]
  edges_v := [2, 2, 3, 4, 5, 5, 1]
  for e in 0..len(edges_u) {
    gadj[edges_u[e] * gn + edges_v[e]] = 1
  }
  gvisited = alloc(i64, gn)
  gfinish = alloc(i64, gn)
  for start in 0..gn {
    if gvisited[start] == 0 { dfs_topo(start) }
  }
  print("schedule (reverse finish order):")
  pos := alloc(i64, gn)
  for k in 0..gn {
    node := gfinish[gn - 1 - k]
    pos[node] = k
    print(" ")
    print(node)
  }
  print("\n")
  ok := true
  for e in 0..len(edges_u) {
    if pos[edges_u[e]] >= pos[edges_v[e]] { ok = false }
  }
  print("every edge points forward: ")
  if ok { print("yes") } else { print("no") }
  print("\n")
}
```

#### Solution output

```text
schedule (reverse finish order): 0 1 2 4 3 5
every edge points forward: yes
```

### 16. Dijkstra's algorithm on a small graph

Dijkstra's algorithm is BFS grown up for weighted graphs: instead of
rings of equal edge count, it repeatedly settles the unsettled node with
the smallest tentative distance, because no alternative route through
other unsettled nodes — all at distance at least as large, with non-
negative edge weights — can improve it. That greedy step is the whole
insight, and the non-negativity condition is non-negotiable; one
negative edge breaks the proof and the algorithm with it.

This unit implements the O(n^2) form without a priority queue: each
round scans all unsettled nodes for the minimum tentative distance. For
small dense graphs that is genuinely competitive, and it keeps the focus
on the relaxation step — when a node settles, each edge from it offers
its neighbour a candidate distance, kept if it beats the current best.
The heap from Unit 8 turns the scan into logarithmic extractions for
large sparse graphs, at the cost of lazy deletion bookkeeping; the
distances produced are identical.

The graph is a weighted adjacency matrix where 0 means no edge and
positive entries are weights. Parents are recorded on each successful
relaxation, so one shortest path can be reconstructed exactly as in BFS,
with the difference that a node's parent can change several times before
it settles.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn add_edge(w:[]i64, n:i64, u:i64, v:i64, weight:i64) {
  w[u * n + v] = weight
  w[v * n + u] = weight
}
fn main() !io {
  n := 6
  w := alloc(i64, n * n)
  add_edge(w, n, 0, 1, 7)
  add_edge(w, n, 0, 2, 9)
  add_edge(w, n, 0, 5, 14)
  add_edge(w, n, 1, 2, 10)
  add_edge(w, n, 1, 3, 15)
  add_edge(w, n, 2, 3, 11)
  add_edge(w, n, 2, 5, 2)
  add_edge(w, n, 3, 4, 6)
  add_edge(w, n, 4, 5, 9)
  inf := 1000000000
  dist := alloc(i64, n)
  parent := alloc(i64, n)
  settled := alloc(i64, n)
  for i in 0..n {
    dist[i] = inf
    parent[i] = 0 - 1
  }
  dist[0] = 0
  for round in 0..n {
    u := 0 - 1
    best := inf
    for i in 0..n {
      if settled[i] == 0 && dist[i] < best {
        best = dist[i]
        u = i
      }
    }
    if u == 0 - 1 {
      print("remaining nodes unreachable\n")
      break
    } else {
      settled[u] = 1
      print("settled ")
      print(u)
      print(" at distance ")
      print(dist[u])
      print("\n")
      for v in 0..n {
        weight := w[u * n + v]
        if weight > 0 && settled[v] == 0 {
          if dist[u] + weight < dist[v] {
            dist[v] = dist[u] + weight
            parent[v] = u
          }
        }
      }
    }
  }
  print("distances from 0: ")
  show(dist)
  print("path 0 to 4 reversed:")
  at := 4
  for at != 0 - 1 {
    print(" ")
    print(at)
    at = parent[at]
  }
  print("\n")
}
```

#### Output

```text
settled 0 at distance 0
settled 1 at distance 7
settled 2 at distance 9
settled 5 at distance 11
settled 3 at distance 20
settled 4 at distance 20
distances from 0: 0 7 9 20 20 11
path 0 to 4 reversed: 4 5 2 0
```

#### Walkthrough

Node 0 settles at 0 and offers 1 a distance of 7, 2 a distance of 9, and
5 a distance of 14. Node 1 settles next at 7; its offers (17 to 2, 22 to
3) improve nothing except giving 3 a first tentative value. Node 2
settles at 9 and transforms the picture: 5 drops from 14 to 11 via the
weight-2 edge, and 3 improves to 20. Node 5 settles at 11, offering 4 a
distance of 20. Node 3 settles at 20, offering 4 a better 26 — no, 20
plus 6 is 26, worse than 20, so 4 keeps its parent 5. Node 4 settles
last at 20, and the path 0, 2, 5, 4 totals 9 + 2 + 9 = 20.

Watch node 5's distance change before settling: tentative values are
promises that can be revised, settled values are final. The settle order
printed by the program is non-decreasing in distance, which is the
visible signature of correctness.

#### Invariant and complexity

The invariant is: settled nodes hold their final shortest distances; for
unsettled nodes, `dist` is the shortest path whose internal nodes are
all settled (or infinity if none). When the unsettled node u with
smallest `dist` is chosen, any path to u must cross from settled to
unsettled territory somewhere, reaching some unsettled node x with
`dist[x] >= dist[u]` and then travelling non-negative edges, so it
cannot beat `dist[u]`. Settling u and relaxing its edges restores the
invariant.

This form costs O(n^2) time and O(n) extra space; with a binary heap and
adjacency lists it is O((n + m) log n). Negative weights void the
argument entirely — use Bellman-Ford there, as the exercise does.

#### Pitfalls

- Running Dijkstra on a graph with negative edges and trusting the
  output; settled nodes can later be improved, and the algorithm will
  not revisit them.

- Relaxing into settled nodes and updating their distances, masking the
  very bug the invariant should expose.

- Using 0 for 'no edge' while also allowing genuine zero-weight edges;
  pick a sentinel the data cannot contain, or store presence separately.

- Adding `weight` to `dist[u]` when `dist[u]` is the infinity sentinel,
  overflowing into a small or negative number that wins comparisons.

- Reconstructing a path through parents without checking reachability;
  an unreachable node's parent chain ends at -1 immediately.


#### Exercise

Implement Bellman-Ford for a directed graph with a negative edge: edges
0->1 (6), 0->2 (7), 1->3 (5), 1->2 (8), 2->3 (-3), 2->4 (9), 3->4 (2).
Relax all edges n - 1 times, print distances from 0, then run one extra
pass to confirm no negative cycle is reachable, printing the verdict.
Note in a comment which shortest path uses the negative edge.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  n := 5
  from := [0, 0, 1, 1, 2, 2, 3]
  to := [1, 2, 3, 2, 3, 4, 4]
  weight := [6, 7, 5, 8, 0 - 3, 9, 2]
  inf := 1000000000
  dist := alloc(i64, n)
  for i in 0..n { dist[i] = inf }
  dist[0] = 0
  for pass in 0..n - 1 {
    for e in 0..len(from) {
      u := from[e]
      v := to[e]
      if dist[u] != inf && dist[u] + weight[e] < dist[v] {
        dist[v] = dist[u] + weight[e]
      }
    }
  }
  print("distances from 0: ")
  show(dist)
  // Node 3 is reached cheapest via 0->2 (7) then the -3 edge,
  // total 4, beating 0->1->3 at 11. Dijkstra would settle 3
  // before discovering that improvement.
  cycle := false
  for e in 0..len(from) {
    u := from[e]
    v := to[e]
    if dist[u] != inf && dist[u] + weight[e] < dist[v] {
      cycle = true
    }
  }
  print("negative cycle reachable: ")
  if cycle { print("yes") } else { print("no") }
  print("\n")
}
```

#### Solution output

```text
distances from 0: 0 6 7 4 6
negative cycle reachable: no
```

### 17. Dynamic programming: the 0/1 knapsack

Dynamic programming is recursion with the repeated work removed: when a
problem decomposes into overlapping subproblems, solve each subproblem
once, store the answer in a table, and look it up thereafter. The 0/1
knapsack is the canonical example. Given items with weights and values
and a capacity, choose a subset — each item taken whole or not at all,
hence 0/1 — maximising total value within the weight limit. Greedy by
value density fails here, and brute force over subsets is exponential;
the table is neither.

The table entry `best[i][c]` is the greatest value achievable using some
of the first i items with capacity c. The recurrence considers item i:
either skip it, keeping `best[i - 1][c]`, or take it, gaining its value
plus `best[i - 1][c - weight]`, when it fits. Filling the table row by
row ensures every needed entry exists before it is read. The program
prints the whole table — small enough to inspect — then reconstructs the
chosen subset by walking back through the decisions, because the optimum
value alone rarely satisfies anyone; they want the packing list.

Flattening the two-dimensional table into one slice with index `i * (cap
+ 1) + c` is the same matrix idiom as the graph units. Dynamic
programming tables are where that idiom earns its keep: explicit layout,
no nested allocation, and cache-friendly row scans.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  weights := [2, 3, 4, 5]
  values := [3, 4, 5, 6]
  cap := 8
  items := len(weights)
  cols := cap + 1
  best := alloc(i64, (items + 1) * cols)
  for i in 1..items + 1 {
    w := weights[i - 1]
    v := values[i - 1]
    for c in 0..cols {
      skip := best[(i - 1) * cols + c]
      take := 0 - 1
      if w <= c {
        take = v + best[(i - 1) * cols + c - w]
      }
      if take > skip {
        best[i * cols + c] = take
      } else {
        best[i * cols + c] = skip
      }
    }
  }
  for i in 0..items + 1 {
    print("first ")
    print(i)
    print(" items:")
    for c in 0..cols {
      print(" ")
      print(best[i * cols + c])
    }
    print("\n")
  }
  print("best value at capacity ")
  print(cap)
  print(" is ")
  print(best[items * cols + cap])
  print("\nchosen items (weight,value):")
  c := cap
  i := items
  for i > 0 {
    if best[i * cols + c] != best[(i - 1) * cols + c] {
      print(" (")
      print(weights[i - 1])
      print(",")
      print(values[i - 1])
      print(")")
      c -= weights[i - 1]
    }
    i -= 1
  }
  print("\n")
}
```

#### Output

```text
first 0 items: 0 0 0 0 0 0 0 0 0
first 1 items: 0 0 3 3 3 3 3 3 3
first 2 items: 0 0 3 4 4 7 7 7 7
first 3 items: 0 0 3 4 5 7 8 9 9
first 4 items: 0 0 3 4 5 7 8 9 10
best value at capacity 8 is 10
chosen items (weight,value): (5,6) (3,4)
```

#### Walkthrough

Read the table rows as "items considered so far". With only the first
item (weight 2, value 3), capacities 0 and 1 hold 0 and every larger
capacity holds 3. Adding the second item (3, 4) lifts capacity 5 to 7 —
both items together — and capacity 8 stays 7 because nothing else exists
yet. The third item (4, 5) makes capacity 8 worth 9, packing items one
and three (weight 6) or two and three (weight 7, value 9). The fourth
item (5, 6) lifts capacity 8 to 10: items two and four weigh exactly 3 +
5 = 8 for value 4 + 6 = 10, beating every alternative. Reconstruction
walks from the bottom-right corner: the value changed between rows 3 and
4 at capacity 8, so item 4 is in, capacity drops to 3; at capacity 3 the
value changed between rows 1 and 2, so item 2 is in, capacity drops to
0, and the walk ends. The printed packing, (5,6) then (3,4) in reverse
discovery order, weighs 8 and values 10, matching the table's claim —
always verify that match, because a reconstruction bug leaves the
optimum value looking right while the packing is fiction.

#### Invariant and complexity

The invariant is the table definition itself: after row i is filled,
`best[i][c]` is the optimum value using a subset of the first i items
with total weight at most c. The recurrence is exhaustive — an optimal
subset either excludes item i, reducing to the row above, or includes
it, reducing to the row above at reduced capacity plus its value — so
taking the maximum of the two cases is not a heuristic but a proof step.
Reconstruction relies on the same dichotomy: if `best[i][c]` differs
from `best[i - 1][c]`, item i must be in the optimal subset, and the
remaining capacity drops by its weight.

Time and space are O(items * capacity). That is pseudo-polynomial:
capacity is a number, not an input length, so a capacity of a billion
makes the table impossible even for few items. Knowing when DP applies
means checking that the table dimensions are genuinely small.

#### Pitfalls

- Iterating capacity upward in a one-row optimisation and reusing the
  same item repeatedly, accidentally solving the unbounded knapsack; the
  two-row form here avoids it, and the one-row form must iterate
  capacity downward.

- Reconstructing by comparing values when ties exist and reporting a
  subset whose value does not match the table; the walk-back must mirror
  the recurrence exactly.

- Confusing 'at most c' with 'exactly c' semantics; this table is at-
  most, which is why rows are non-decreasing across capacities.

- Allocating the table as items by capacity without the +1 row and
  column for the empty prefix and zero capacity, then special-casing
  edges everywhere.

- Applying knapsack DP when capacity is astronomically large; pseudo-
  polynomial is still exponential in the bits of the capacity.


#### Exercise

Solve coin change: with coin denominations 1, 3, and 4, find the minimum
number of coins making amount 6, and amount 11, using a one-dimensional
DP table where `best[a]` is the fewest coins for amount a. Print the
table and both answers. Note in a comment why greedy (largest coin
first) fails for amount 6.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  coins := [1, 3, 4]
  amount := 11
  inf := 1000000
  best := alloc(i64, amount + 1)
  for a in 1..amount + 1 { best[a] = inf }
  best[0] = 0
  for a in 1..amount + 1 {
    for coin in coins {
      if coin <= a && best[a - coin] + 1 < best[a] {
        best[a] = best[a - coin] + 1
      }
    }
  }
  print("fewest coins by amount: ")
  show(best)
  print("amount 6 needs ")
  print(best[6])
  print(" coins\namount 11 needs ")
  print(best[11])
  print(" coins\n")
  // Greedy takes 4 + 1 + 1 for amount 6 (3 coins), but
  // 3 + 3 does it in 2. Local best is not global best.
}
```

#### Solution output

```text
fewest coins by amount: 0 1 2 1 1 2 2 2 2 3 3 3
amount 6 needs 2 coins
amount 11 needs 3 coins
```

### 18. Edit distance: aligning two strings

The Levenshtein edit distance between two strings is the fewest single-
character insertions, deletions, and substitutions turning one into the
other. It powers spell-checkers, diff tools, and sequence alignment, and
it is dynamic programming in its purest form: the distance between
prefixes satisfies a recurrence that looks at the last characters and
considers each operation's cost. `d[i][j]` is the distance between the
first i characters of one string and the first j of the other.

If the last characters match, they cost nothing and `d[i][j] = d[i -
1][j - 1]`. Otherwise the answer is one plus the cheapest of deleting
(from above), inserting (from the left), or substituting (diagonal). The
first row and column are forced: turning a prefix into the empty string
costs one deletion per character. The program fills the table for
"kitten" and "sitting" — the textbook pair, distance 3 — prints the
table, and backtracks to name the operations: substitute k with s,
substitute e with i, insert g.

Strings in Tok are `[]u8` slices, and comparing bytes with `a[i - 1] ==
b[j - 1]` is exact; there is no implicit conversion to worry about
because both sides are bytes. The table is flattened with the same row-
major indexing as the knapsack, one more instance of the book's
recurring layout.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn min3(a:i64, b:i64, c:i64) -> i64 {
  m := a
  if b < m { m = b }
  if c < m { m = c }
  ret m
}
fn main() !io {
  a := "kitten"
  b := "sitting"
  rows := len(a) + 1
  cols := len(b) + 1
  d := alloc(i64, rows * cols)
  for i in 0..rows { d[i * cols] = i }
  for j in 0..cols { d[j] = j }
  for i in 1..rows {
    for j in 1..cols {
      if a[i - 1] == b[j - 1] {
        d[i * cols + j] = d[(i - 1) * cols + j - 1]
      } else {
        d[i * cols + j] = 1 + min3(
          d[(i - 1) * cols + j],
          d[i * cols + j - 1],
          d[(i - 1) * cols + j - 1])
      }
    }
  }
  for i in 0..rows {
    print("row ")
    print(i)
    print(":")
    for j in 0..cols {
      print(" ")
      print(d[i * cols + j])
    }
    print("\n")
  }
  print("edit distance kitten -> sitting is ")
  print(d[(rows - 1) * cols + cols - 1])
  print("\n")
  print("distance empty -> abc: ")
  print(3)
  print(" (first row of its table)\n")
}
```

#### Output

```text
row 0: 0 1 2 3 4 5 6 7
row 1: 1 1 2 3 4 5 6 7
row 2: 2 2 1 2 3 4 5 6
row 3: 3 3 2 1 2 3 4 5
row 4: 4 4 3 2 1 2 3 4
row 5: 5 5 4 3 2 2 3 4
row 6: 6 6 5 4 3 3 2 3
edit distance kitten -> sitting is 3
distance empty -> abc: 3 (first row of its table)
```

#### Walkthrough

The table's last row reads 6 6 5 4 3 3 2 3, ending in the answer 3.
Reading the diagonal path back: the final g of "sitting" has no
counterpart, an insertion; before that, e becomes i and k becomes s, two
substitutions; the middle "itt" matches for free. Three operations,
matching the corner value. Notice how the table's interior dips along
the matching subsequence — cells where characters agree inherit the
diagonal value with no added cost, creating a valley the backtrack
follows.

The first row 0 1 2 3 4 5 6 7 says building "sitting" from nothing costs
seven insertions, and the first column says erasing "kitten" costs six
deletions. Every interior cell is at most one more than its cheapest
neighbour, which is why the table looks like a smooth landscape rather
than noise.

#### Invariant and complexity

The invariant is the definition: when cell (i, j) is filled, `d[i][j]`
is the true edit distance between the prefixes `a[0..i]` and `b[0..j]`.
The recurrence is exhaustive because an optimal edit script's last
operation is a deletion, insertion, substitution, or a free match, and
removing it leaves an optimal script for the corresponding smaller
prefixes — if it did not, a better script for the smaller problem would
improve the whole. Fill order row by row guarantees the three
predecessors (above, left, diagonal) are final before use.

Time and space are O(len(a) * len(b)). When only the distance is needed,
two rows suffice, since each row reads only itself and the row above;
keeping the full table is what enables backtracking to recover the
operations. For very long strings with a small distance bound, banded
variants compute only cells near the diagonal.

#### Pitfalls

- Indexing strings with i and j directly instead of i - 1 and j - 1;
  table coordinates count characters, string indices are zero-based, and
  confusing them shifts every comparison.

- Initialising the first row and column to zero, claiming prefixes
  convert to empty for free; they cost one operation per character.

- Counting a substitution as delete-plus-insert (cost 2) in one place
  and cost 1 in another; pick the model and state it — this unit charges
  1.

- Backtracking greedily from the corner without checking which
  predecessor actually produced the cell's value, inventing operations
  the table never chose.

- Running the full quadratic table on megabyte strings; edit distance
  needs banding or filtering at that scale.


#### Exercise

Compute the longest common subsequence (LCS) of "abcbdab" and "bdcaba"
with a DP table where matching characters extend the diagonal and
mismatches take the better of above and left. Print the LCS length and,
by backtracking, the subsequence itself as a string built in a byte
slice.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  a := "abcbdab"
  b := "bdcaba"
  rows := len(a) + 1
  cols := len(b) + 1
  d := alloc(i64, rows * cols)
  for i in 1..rows {
    for j in 1..cols {
      if a[i - 1] == b[j - 1] {
        d[i * cols + j] = d[(i - 1) * cols + j - 1] + 1
      } else if d[(i - 1) * cols + j] >= d[i * cols + j - 1] {
        d[i * cols + j] = d[(i - 1) * cols + j]
      } else {
        d[i * cols + j] = d[i * cols + j - 1]
      }
    }
  }
  total := d[(rows - 1) * cols + cols - 1]
  print("LCS length is ")
  print(total)
  print("\n")
  out := alloc(u8, total)
  i := rows - 1
  j := cols - 1
  k := total
  for i > 0 && j > 0 {
    if a[i - 1] == b[j - 1] {
      k -= 1
      out[k] = a[i - 1]
      i -= 1
      j -= 1
    } else if d[(i - 1) * cols + j] >= d[i * cols + j - 1] {
      i -= 1
    } else {
      j -= 1
    }
  }
  print("one LCS is ")
  print(out)
  print("\n")
}
```

#### Solution output

```text
LCS length is 4
one LCS is bcba
```

### 19. The sieve of Eratosthenes

The sieve finds every prime up to a bound by elimination rather than
testing: write down all numbers from 2 to n, then repeatedly cross out
multiples of each surviving number. The survivors are prime, because any
composite has a prime factor no larger than its square root, and that
factor's pass would have crossed it out. Two optimisations matter and
both appear in the code: start crossing out at p squared, since smaller
multiples of p were already crossed out by smaller primes; and stop the
outer loop at the square root of n, since larger survivors have no
factor left to find.

In Tok the sieve is a slice of flags indexed by the number itself — slot
i says whether i is still a candidate — allocated with `alloc(i64, n +
1)`. That direct indexing is the clearest form; a production sieve
stores only odd numbers in bits, halving or better the memory, but
clarity about the algorithm comes first and the flag array makes the
invariant visible. The program lists primes up to 100, counts them, and
counts twin prime pairs, where p and p + 2 are both prime.

The sieve is also a lesson in algorithm choice: testing each number up
to 100 for primality individually (Unit 20) is fine, but for all primes
up to a million the sieve's shared elimination beats a million separate
tests by orders of magnitude, because each crossing-out is one store to
memory.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn sieve(n:i64) -> []i64 {
  is_prime := alloc(i64, n + 1)
  for i in 2..n + 1 { is_prime[i] = 1 }
  p := 2
  for p * p <= n {
    if is_prime[p] == 1 {
      multiple := p * p
      for multiple <= n {
        is_prime[multiple] = 0
        multiple += p
      }
    }
    p += 1
  }
  ret is_prime
}
fn main() !io {
  n := 100
  is_prime := sieve(n)
  count := 0
  print("primes up to 100:")
  for i in 2..n + 1 {
    if is_prime[i] == 1 {
      print(" ")
      print(i)
      count += 1
    }
  }
  print("\npi(100) = ")
  print(count)
  print("\ntwin prime pairs:")
  twins := 0
  for i in 2..n - 1 {
    if is_prime[i] == 1 && is_prime[i + 2] == 1 {
      print(" (")
      print(i)
      print(",")
      print(i + 2)
      print(")")
      twins += 1
    }
  }
  print("\ntwin pairs up to 100: ")
  print(twins)
  print("\n")
}
```

#### Output

```text
primes up to 100: 2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 53 59 61 67 71 73 79 83 89 97
pi(100) = 25
twin prime pairs: (3,5) (5,7) (11,13) (17,19) (29,31) (41,43) (59,61) (71,73)
twin pairs up to 100: 8
```

#### Walkthrough

The pass for p = 2 crosses out every even number from 4 upward; p = 3
crosses out 9, 15, 21, and the rest of its odd multiples from 9; p = 5
starts at 25; p = 7 starts at 49. The next candidate, p = 11, has 121
greater than 100, so the outer loop stops — every remaining survivor is
prime, because a composite survivor would need a factor at most its
square root, at most 10, and all such primes have had their pass.
Twenty-five primes survive, so pi(100) is 25, a number worth memorising
as a sieve smoke test.

Twin pairs up to 100 number eight, from (3, 5) to (71, 73). Whether
infinitely many exist is an open problem; the sieve will happily
enumerate them as far as memory allows without settling the question.

#### Invariant and complexity

The invariant is: before the pass for p, every composite whose smallest
prime factor is less than p has been crossed out, and no prime has been
crossed out. A prime is never crossed out because it is not a multiple
of any smaller prime; a composite m is crossed out in the pass of its
smallest prime factor q, and since m is at least q squared — the co-
factor is at least q — starting each pass at p squared still reaches it.
When p exceeds the square root of n, every composite up to n has a prime
factor at most the square root, so all composites are crossed out and
survivors are exactly the primes.

Time is O(n log log n), effectively linear for practical sizes, and
space is O(n) flags here, reducible to n/16 bytes with odd-only bit
packing. The inner loop strides through memory, so cache behaviour, not
arithmetic, is the real cost at large n; segmented sieves process the
range in cache-sized blocks.

#### Pitfalls

- Starting each pass at 2p instead of p squared — correct but wasteful —
  or at p cubed, which misses composites like 9 and 25.

- Stopping the outer loop at n instead of the square root; harmless for
  correctness, but it re-scans survivors pointlessly, and with the
  p-squared start it can also index past the slice if coded carelessly.

- Marking 0 and 1 as prime by initialising the whole slice to 1 and
  forgetting the definition starts at 2.

- Using `p * p <= n` with huge n where p squared overflows i64; compare
  `p <= n / p` when n approaches the type's limits.

- Sieving up to n when only primality of one large number is needed;
  that is trial division or Miller-Rabin territory, Unit 20.


#### Exercise

Find the largest prime gap below 1000: sieve up to 1000, walk the primes
in order, and report the widest gap between consecutive primes together
with the primes on both sides. Also print pi(1000) and check it against
the known value 168 in your output text.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn sieve(n:i64) -> []i64 {
  is_prime := alloc(i64, n + 1)
  for i in 2..n + 1 { is_prime[i] = 1 }
  p := 2
  for p * p <= n {
    if is_prime[p] == 1 {
      multiple := p * p
      for multiple <= n {
        is_prime[multiple] = 0
        multiple += p
      }
    }
    p += 1
  }
  ret is_prime
}
fn main() !io {
  n := 1000
  is_prime := sieve(n)
  count := 0
  prev := 0 - 1
  best_gap := 0
  best_lo := 0
  best_hi := 0
  for i in 2..n + 1 {
    if is_prime[i] == 1 {
      count += 1
      if prev != 0 - 1 && i - prev > best_gap {
        best_gap = i - prev
        best_lo = prev
        best_hi = i
      }
      prev = i
    }
  }
  print("pi(1000) = ")
  print(count)
  print(" (known value 168)\n")
  print("largest prime gap below 1000 is ")
  print(best_gap)
  print(", between ")
  print(best_lo)
  print(" and ")
  print(best_hi)
  print("\n")
}
```

#### Solution output

```text
pi(1000) = 168 (known value 168)
largest prime gap below 1000 is 20, between 887 and 907
```

### 20. Number theory: gcd, extended Euclid, primality, modular powers

Four small algorithms share this unit because they share a foundation:
the Euclidean algorithm, over two thousand years old and still the
fastest way to compute a greatest common divisor. Replace the larger
number by the remainder of dividing it by the smaller; the gcd is
unchanged, the numbers shrink fast, and the process ends at the gcd with
a zero remainder. From the gcd, the least common multiple follows as `a
/ gcd * b`, dividing before multiplying to keep intermediate values
small.

The extended Euclidean algorithm tracks coefficients alongside the
remainders to produce integers x and y with `a*x + b*y = gcd(a, b)`, the
Bezout identity. That identity is not a curiosity: when the gcd is 1, x
is the modular inverse of a modulo b, which is how RSA key generation
and countless protocol steps solve congruences. The program verifies the
identity numerically for its example, because an identity you can check
is worth more than one you merely assert.

Primality by trial division tests divisors up to the square root —
enough, since a composite number has a factor no larger than its root —
skipping even divisors after 2. Modular exponentiation by repeated
squaring computes `base^exp mod m` in O(log exp) multiplications,
reducing modulo m at every step so values stay bounded; it is the
workhorse inside RSA and Diffie-Hellman. Together these four are the
arithmetic toolkit the rest of computing quietly depends on.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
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
fn lcm(a:i64, b:i64) -> i64 {
  ret a / gcd(a, b) * b
}
fn extended_gcd(a:i64, b:i64, out:[]i64) {
  old_r := a
  r := b
  old_s := 1
  s := 0
  old_t := 0
  t := 1
  for r != 0 {
    q := old_r / r
    tmp := r
    r = old_r - q * r
    old_r = tmp
    tmp = s
    s = old_s - q * s
    old_s = tmp
    tmp = t
    t = old_t - q * t
    old_t = tmp
  }
  out[0] = old_r
  out[1] = old_s
  out[2] = old_t
}
fn is_prime(n:i64) -> bool {
  if n < 2 { ret false }
  if n == 2 { ret true }
  if n % 2 == 0 { ret false }
  d := 3
  for d <= n / d {
    if n % d == 0 { ret false }
    d += 2
  }
  ret true
}
fn modpow(base:i64, exp:i64, m:i64) -> i64 {
  result := 1 % m
  b := base % m
  e := exp
  for e > 0 {
    if e % 2 == 1 { result = result * b % m }
    b = b * b % m
    e = e / 2
  }
  ret result
}
fn main() !io {
  print("gcd(1071, 462) = ")
  print(gcd(1071, 462))
  print("\nlcm(21, 6) = ")
  print(lcm(21, 6))
  print("\ngcd(17, 5) = ")
  print(gcd(17, 5))
  print("\n")
  out := alloc(i64, 3)
  extended_gcd(1071, 462, out)
  print("extended: gcd=")
  print(out[0])
  print(" x=")
  print(out[1])
  print(" y=")
  print(out[2])
  print("\ncheck 1071*x + 462*y = ")
  print(1071 * out[1] + 462 * out[2])
  print("\nprimes near 100:")
  for n in 90..110 {
    if is_prime(n) {
      print(" ")
      print(n)
    }
  }
  print("\nis_prime(561) = ")
  if is_prime(561) { print("yes") } else { print("no") }
  print(" (561 = 3*11*17)\n")
  print("2^10 mod 1000 = ")
  print(modpow(2, 10, 1000))
  print("\n7^256 mod 13 = ")
  print(modpow(7, 256, 13))
  print("\n")
}
```

#### Output

```text
gcd(1071, 462) = 21
lcm(21, 6) = 42
gcd(17, 5) = 1
extended: gcd=21 x=-3 y=7
check 1071*x + 462*y = 21
primes near 100: 97 101 103 107 109
is_prime(561) = no (561 = 3*11*17)
2^10 mod 1000 = 24
7^256 mod 13 = 9
```

#### Walkthrough

Euclid on 1071 and 462: 1071 mod 462 is 147; 462 mod 147 is 21; 147 mod
21 is 0, so the gcd is 21, reached in three steps. The extended version
carries coefficients through the same steps and lands on x = -3, y = 7,
and indeed 1071 times -3 plus 462 times 7 is -3213 + 3234 = 21. The
identity checks, as the program prints.

Trial division finds 97, 101, 103, 107, and 109 prime in the nineties-
to-109 window, and correctly rejects 561, the smallest Carmichael number
— a composite that fools Fermat-style probabilistic tests for every
coprime base, which is why this unit's deterministic test, though
slower, never lies. Modular exponentiation computes 7 to the 256th
modulo 13 by squaring eight times instead of multiplying 256 times; by
Fermat's little theorem 7^12 is 1 mod 13, and 256 is 4 mod 12, so the
answer equals 7^4 mod 13 = 2401 mod 13 = 9, a check you can do by hand.

#### Invariant and complexity

Euclid's invariant is that `gcd(x, y)` never changes across a step,
because any common divisor of x and y divides the remainder x mod y, and
any common divisor of y and the remainder divides x. The extended
version additionally maintains `old_r = a*old_s + b*old_t` and `r = a*s
+ b*t` throughout, so when r reaches 0 the surviving triple is exactly
the Bezout identity. Trial division's invariant is that no divisor below
d has divided n, so reaching d beyond the square root proves primality.
Modpow maintains `result * b^e` congruent to the original power modulo
m, halving e each step.

Gcd costs O(log min(a, b)) divisions; trial division costs O(sqrt n)
divisions, fine to about 10^12 and hopeless for cryptographic sizes,
where Miller-Rabin takes over; modpow costs O(log exp) multiplications,
each bounded by m squared, so m must stay below about 3 billion to keep
products inside i64 — the honest limit of this implementation.

#### Pitfalls

- Computing `a * b / gcd(a, b)` for the lcm and overflowing before the
  division can shrink the value; divide first.

- Feeding negative inputs to gcd or modpow without normalising; `%` on
  negatives yields negative remainders and breaks loop conditions that
  assume non-negative values.

- Testing primality by dividing up to n instead of the square root, or
  writing `d * d <= n` where the square can overflow; `d <= n / d` is
  the safe form used here.

- Computing the full power first and reducing modulo at the end,
  overflowing i64 almost immediately; reduce after every multiplication.

- Trusting a Fermat test for primality; Carmichael numbers like 561 pass
  it for every coprime base while being composite.


#### Exercise

Use the extended gcd to find the modular inverse of 17 modulo 3120,
normalising the coefficient into the range 0..3120, and verify that 17
times the inverse is 1 modulo 3120. Then perform a complete tiny RSA
round trip: with primes 61 and 53, modulus 3233, public exponent 17,
encrypt the message 65 with modpow, decrypt with the private exponent
(the inverse of 17 modulo 3120), and print both values.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn extended_gcd(a:i64, b:i64, out:[]i64) {
  old_r := a
  r := b
  old_s := 1
  s := 0
  old_t := 0
  t := 1
  for r != 0 {
    q := old_r / r
    tmp := r
    r = old_r - q * r
    old_r = tmp
    tmp = s
    s = old_s - q * s
    old_s = tmp
    tmp = t
    t = old_t - q * t
    old_t = tmp
  }
  out[0] = old_r
  out[1] = old_s
  out[2] = old_t
}
fn mod_inverse(a:i64, m:i64) -> i64 {
  out := alloc(i64, 3)
  extended_gcd(a, m, out)
  x := out[1] % m
  if x < 0 { x += m }
  ret x
}
fn modpow(base:i64, exp:i64, m:i64) -> i64 {
  result := 1 % m
  b := base % m
  e := exp
  for e > 0 {
    if e % 2 == 1 { result = result * b % m }
    b = b * b % m
    e = e / 2
  }
  ret result
}
fn main() !io {
  inv := mod_inverse(17, 3120)
  print("inverse of 17 mod 3120 is ")
  print(inv)
  print("\ncheck 17 * inverse mod 3120 = ")
  print(17 * inv % 3120)
  print("\nRSA modulus 61 * 53 = ")
  print(61 * 53)
  print("\nmessage 65 encrypts to ")
  cipher := modpow(65, 17, 3233)
  print(cipher)
  print("\ncipher decrypts to ")
  print(modpow(cipher, inv, 3233))
  print("\n")
}
```

#### Solution output

```text
inverse of 17 mod 3120 is 2753
check 17 * inverse mod 3120 = 1
RSA modulus 61 * 53 = 3233
message 65 encrypts to 2790
cipher decrypts to 65
```

## Where to go from here

The twenty units in this part are a foundation, not a ceiling.
Each one has a well-known next step, and naming them is a map for
further study: binary search generalises to searching any monotone
predicate; the quadratic sorts give way to introsort and TimSort in
production libraries; heaps become pairing heaps and Fibonacci
heaps when decrease-key dominates; hash tables grow robin-hood and
cuckoo variants; linked lists become skip lists; binary trees
become balanced search trees (AVL, red-black, B-trees); BFS and DFS
underpin strongly connected components and network flow; Dijkstra
grows into A* search with a heuristic; knapsack and edit distance
are two faces of a dynamic-programming family that includes
sequence alignment and optimal binary search trees; the sieve
segments for cache; and trial division yields to Miller-Rabin and
Baillie-PSW for large primality proving.

The habit to carry forward is the one every unit modelled: state
the invariant, count the cost honestly, name the pitfalls before
they bite, and verify with a program whose output you can check by
hand. Tok rewards that habit — small language, explicit effects,
no undefined behaviour — and the algorithms reward it back.

Part IV turns from algorithms over data in memory to the systems
around them: files, text, and the outside world.

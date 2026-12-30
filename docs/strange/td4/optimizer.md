---
title: Optimizing compiler
---

# Optimization

[Last time](compiler.md) we wrote a compiler, and I think we are ready to write a game.
There are 12 stones on the table.
You take one, two or three of them, then the computer does the same, and so on.
The player who takes the last stone wins, and you go first.

It is a variant of the game of [Nim](https://en.wikipedia.org/wiki/Nim), and here is the program:

```python
def nim():
    while True:
        B = 12
        while True:
            print(B)            # show the pile
            while True:         # wait for your move
                A = input()
                A -= 1
                if carry:
                    break
            while True:         # wait until the switches are back to 0
                A = input()
                A -= 1
                if not carry:
                    break
            B -= 4              # your move and mine
            A = B
            A -= 1
            if not carry:       # the pile is empty: I win
                break
        print(15)
```

The LEDs show how many stones are left.
To make a move, set the number of stones on the red switches, and then put them all back to 0.
The LEDs are updated once per round, after your move and the move of the computer.
So take 12 real stones: when you have made your move, remove as many as needed to match the LEDs, this is what the computer has taken.
When all four LEDs flash, the game is over, and a new one starts.

Let us compile it:

```python
switches(compiler(nim))
```

```
SyntaxError: nim needs 23 blocks, but there are only 16
```

Oops.
We need to save seven blocks, without changing what the program does.
Let us see where the blocks are wasted.
This loop waits for your move:

```python
while True:
    A = input()
    A -= 1
    if carry:
        break
```

And this is what the compiler makes of it:

```
block 2: A = input()
block 3: A -= 1
block 4: if not carry: go to 7
block 5: go to 8
block 6: go to 7
block 7: go to 2
```

Four jumps out of six instructions!
The block 4 jumps to another jump, and it could go to the block 2 directly.
Then nobody would ever come to the blocks 6 and 7, and we could remove them.
And then the block 5 would jump to the very next instruction, so we could remove it too:

```
block 2: A = input()
block 3: A -= 1
block 4: if not carry: go to 2
```

This is exactly what I would write by hand.
And we have just found three simple rules, one after another.
Our compiler writes assembly, a list of lines, so each rule will be a small function that improves this list.

## Jump threading

If a jump goes to another jump, go directly to the final target:

```python
def shorten_jumps(assembly):                # a jump to a jump
    for i, line in enumerate(assembly):
        match line:
            case ("0", "PC", n, *conditional) if n < len(assembly):
                match assembly[n]:
                    case ("0", "PC", target):
                        assembly[i] = ("0", "PC", target, *conditional)
```

The first jump can be conditional, but the second one can not: we do not know in advance if it will jump.
This is why the second pattern has exactly three elements, there is no place for `True`.
This rule makes programs faster, but not shorter: the number of lines is the same.
But wait for the next one.

## Dead code elimination

After a jump the computer never continues to the next line.
So, if nobody else jumps there, this line is never executed, and we can remove it:

```python
def remove_unreachable(assembly):           # after a jump, and nobody jumps here
    for i in reversed(range(1, len(assembly))):
        targets = [n for source, dest, n, *conditional in assembly if dest == "PC"]
        match assembly[i - 1]:
            case ("0", "PC", _) if i not in targets:
                remove(assembly, i)
```

But it is not that easy to remove a line.
All the lines below move up by one block, so all the jumps that go there must be corrected:

```python
def remove(assembly, i):
    del assembly[i]
    for j, (source, dest, n, *conditional) in enumerate(assembly):
        if dest == "PC" and n > i:
            assembly[j] = (source, dest, n - 1, *conditional)
```

By the way, this is why we work with assembly and not with machine code: here a jump is easy to recognize and to correct.
We walk through the list in reverse, so a removed line does not disturb the ones that we have not checked yet.

## Jump to next instruction

If a jump goes to the next line, the computer would get there anyway:

```python
def remove_useless_jumps(assembly):         # a jump to the next line
    for i in reversed(range(len(assembly))):
        match assembly[i]:
            case ("0", "PC", n, *conditional) if n == i + 1:
                remove(assembly, i)
```

## All together

One rule can create work for another one, so we repeat them until there is nothing to improve:

```python
def optimize(assembly):
    before = None
    while before != assembly:               # until there is nothing to improve
        before = assembly.copy()
        shorten_jumps(assembly)
        remove_unreachable(assembly)
        remove_useless_jumps(assembly)
```

And we need one more line in the compiler, just after the code generation:

```python hl_lines="5"
def compiler(function):
    tree = ast.parse(inspect.getsource(function))
    assembly = []
    translate(tree.body[0].body, assembly)
    optimize(assembly)
    if len(assembly) > 16:
        raise SyntaxError(f"{function.__name__} needs {len(assembly)} blocks, but there are only 16")
    return [instruction(*line) for line in assembly]
```

Our game shrinks from 23 instructions to 16.
Not a single block to spare.

```python
switches(compiler(nim))
```

```
block 0: 0011 1110
block 1: 0000 1001
block 2: 0000 0100
block 3: 1111 0000
block 4: 0100 0111
block 5: 0000 0100
block 6: 1111 0000
block 7: 1001 0111
block 8: 1010 1111
block 9: 0011 1010
block a: 0000 1000
block b: 1111 0000
block c: 0111 0111
block d: 1000 1111
block e: 1111 1101
block f: 0000 1111
```

Set the switches, choose the fast clock, and try to win. Check TD4 playing against a kid:

<video src="nim_web.mp4" poster="nim.jpg" controls playsinline preload="none" width="100%"></video>

!!! note "Big compilers do the same"
    Big optimizing compilers work exactly in this way: they combine a number of optimization passes, and run many of them several times.
    For example, this is what one of the versions of clang does with `-O3`:

    ??? example "clang -O3 optimization passes"
        ```
        -targetlibinfo -tti -targetpassconfig -tbaa -scoped-noalias
        -assumption-cache-tracker -profile-summary-info -forceattrs -inferattrs
        -ipsccp -called-value-propagation -attributor -globalopt -domtree -mem2reg
        -deadargelim -domtree -basicaa -aa -loops -lazy-branch-prob -lazy-block-freq
        -opt-remark-emitter -instcombine -simplifycfg -basiccg -globals-aa -prune-eh
        -inline -functionattrs -domtree -sroa -basicaa -aa -memoryssa
        -early-cse-memssa -speculative-execution -aa -lazy-value-info
        -jump-threading -correlated-propagation -simplifycfg -domtree -basicaa -aa
        -loops -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -instcombine
        -libcalls-shrinkwrap -loops -branch-prob -block-freq -lazy-branch-prob
        -lazy-block-freq -opt-remark-emitter -pgo-memop-opt -basicaa -aa -loops
        -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -tailcallelim
        -simplifycfg -reassociate -domtree -loops -loop-simplify -lcssa-verification
        -lcssa -basicaa -aa -scalar-evolution -loop-rotate -memoryssa -licm
        -loop-unswitch -simplifycfg -domtree -basicaa -aa -loops -lazy-branch-prob
        -lazy-block-freq -opt-remark-emitter -instcombine -loop-simplify
        -lcssa-verification -lcssa -scalar-evolution -indvars -loop-idiom
        -loop-deletion -loop-unroll -mldst-motion -phi-values -aa -memdep
        -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -gvn -phi-values
        -basicaa -aa -memdep -memcpyopt -sccp -demanded-bits -bdce -aa
        -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -instcombine
        -lazy-value-info -jump-threading -correlated-propagation -basicaa -aa
        -phi-values -memdep -dse -aa -memoryssa -loops -loop-simplify
        -lcssa-verification -lcssa -scalar-evolution -licm -postdomtree -adce
        -simplifycfg -domtree -basicaa -aa -loops -lazy-branch-prob -lazy-block-freq
        -opt-remark-emitter -instcombine -barrier -elim-avail-extern -basiccg
        -rpo-functionattrs -globalopt -globaldce -basiccg -globals-aa -domtree
        -float2int -lower-constant-intrinsics -domtree -loops -loop-simplify
        -lcssa-verification -lcssa -basicaa -aa -scalar-evolution -loop-rotate
        -loop-accesses -lazy-branch-prob -lazy-block-freq -opt-remark-emitter
        -loop-distribute -branch-prob -block-freq -scalar-evolution -basicaa -aa
        -loop-accesses -demanded-bits -lazy-branch-prob -lazy-block-freq
        -opt-remark-emitter -loop-vectorize -loop-simplify -scalar-evolution -aa
        -loop-accesses -lazy-branch-prob -lazy-block-freq -loop-load-elim -basicaa
        -aa -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -instcombine
        -simplifycfg -domtree -loops -scalar-evolution -basicaa -aa -demanded-bits
        -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -slp-vectorizer
        -opt-remark-emitter -instcombine -loop-simplify -lcssa-verification -lcssa
        -scalar-evolution -loop-unroll -lazy-branch-prob -lazy-block-freq
        -opt-remark-emitter -instcombine -memoryssa -loop-simplify
        -lcssa-verification -lcssa -scalar-evolution -licm -lazy-branch-prob
        -lazy-block-freq -opt-remark-emitter -transform-warning
        -alignment-from-assumptions -strip-dead-prototypes -globaldce -constmerge
        -domtree -loops -branch-prob -block-freq -loop-simplify -lcssa-verification
        -lcssa -basicaa -aa -scalar-evolution -block-freq -loop-sink
        -lazy-branch-prob -lazy-block-freq -opt-remark-emitter -instsimplify
        -div-rem-pairs -simplifycfg -domtree -basicaa -aa -memoryssa -loops
        -loop-simplify -lcssa-verification -lcssa -scalar-evolution -licm -verify
        -print-module
        ```

    There are 259 passes in this list!
    Some of them only collect information about the program, the others improve it.
    And our three rules together are more or less one of them: [`-simplifycfg`](https://llvm.org/docs/Passes.html#simplifycfg-simplify-the-cfg), which clang runs seven times.

The complete code is available [in this commit](https://github.com/ssloy/td4/tree/43ea007f7e2f8147129d66600235e5219392c499).
Note that so far our compiler uses only the documented instructions, so our programs must work on any version of TD4, and not only on my board.

But do you remember the [undocumented ones](mystery.md#undocumented-instructions)?
There are two jumps that can go to an address stored in `B`, and we have not used them yet.
What if we put there the address to come back to?
A computer with 16 bytes of memory and no stack was never supposed to have subroutines.
Well, [let us see about that](subroutines.md).

--8<-- "comments.html"

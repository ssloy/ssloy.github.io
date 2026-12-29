---
title: From python to assembly
---

# From python to assembly

[Last time](assembler.md) we wrote an assembler.
It translates word for word: one instruction, one byte.
But it is still us who translate the program into instructions, line by line.
Now we need a translator that understands whole sentences. I want to write:

```python
def blink():
    while True:
        print(1)
        print(2)
```

And the computer must translate it to the TD4 machine code:

```
block 0: 1000 1101
block 1: 0100 1101
block 2: 0000 1111
```

A program that takes a text in one language and translates it to another one is called a compiler.
In our case, it goes from python to assembly, and then our assembler makes the bytes.

## What is inside a compiler

Compilers have a reputation of being scary, and the big ones really are: they have millions of lines of code.
But the idea is simple.
Basically, a compiler is made of three parts that work one after another:

1. [Parsing](#parsing-the-source-code): read the source code and understand its structure. Here is a loop, and there are two `print`s inside.
2. [Code generation](#code-generation): walk through this structure, and write down the instructions that do the same thing.
3. [Optimization](#optimization): look at the instructions, and make the program shorter and faster without changing what it does.

The first part only knows about python, it has never heard of TD4.
The last part only knows about TD4, it does not care where the instructions came from.
And the second one is the bridge between them.
We will build our compiler in the same order, in small steps, and at the end of each step there will be something to run.

## Parsing the source code

This is usually the first big chapter in any book about compilers ([except mine :)](../../tinycompiler/index.md)): how to cut the text into words, how to find where a loop starts and where it ends, what to do with parentheses, and so on.
We are going to cheat.
There is already a program that knows perfectly well how to read python, and it is python itself!
It has two standard modules that do exactly what we need.
The module `inspect` can find the source code of any function, and the module `ast` turns this text into a tree:

```python
import ast, inspect

tree = ast.parse(inspect.getsource(blink))
```

![](compiler/tree.svg)

The function contains a loop, the loop contains two calls, and each call has a name and an argument.
No more spaces, commas and parentheses, only the meaning.
This is called an abstract syntax tree, hence the name of the module; there is [a chapter about it](../../tinycompiler/ast.md) in my tinycompiler project.

Note that we wrote `blink` and not `blink()`.
We do not call the function, we only ask what is written inside.
In fact, we will *never* call it: this program is not for our big computer, it is for the tiny one.

And that is all, the first part of our compiler is ready.
It took us one line of code, since python can read python :)

## Code generation

Now we have a tree, and we want a list of TD4 instructions.
We do not need to think about the bytes, we already have an assembler for that.
So our code generator will write assembly, one line per instruction.
A line is what we give to `instruction()`: the source, the destination and the number.
For example, this is our blinking program:

```
("0", "OUT", 1)
("0", "OUT", 2)
("0", "PC", 0)
```

Let us walk through the tree, and append such lines to a list, `assembly`.

There are only two things to translate in our program:

- `print` with a number is one instruction, it sends the number to the output;
- `while True` is everything that is inside, plus a jump back to the beginning.

But where exactly is the beginning?
It is not always the block 0, there can be something before the loop.
Fortunately, it is very easy to find out.
If there are already three instructions in the list, then the next one goes to the block 3.
In other words, the address of the next instruction is simply `len(assembly)`.

### Our first compiler

```python
from assembler import instruction, switches

def translate(statements, assembly):
    for statement in statements:
        match statement:
            case ast.Expr(ast.Call(ast.Name("print"), [ast.Constant(n)])):
                assembly.append(("0", "OUT", n))
            case ast.While(ast.Constant(True), body):
                start = len(assembly)
                translate(body, assembly)
                assembly.append(("0", "PC", start))
            case _:
                raise SyntaxError(f"I do not understand: {ast.unparse(statement)}")

def compiler(function):
    tree = ast.parse(inspect.getsource(function))
    assembly = []
    translate(tree.body[0].body, assembly)
    return [instruction(*line) for line in assembly]
```

We have already used `match` in our [first simulator](computer.md#let-us-write-a-simulator), but there we compared numbers, and here we compare whole trees.
Look at the first `case` and at the drawing above, it is the same thing: `Expr`, then `Call`, then `Name` and `Constant`.
We just put a variable `n` in the place of the number, and python fills it for us.

The second `case` is the loop: remember where we are, translate everything inside, and add a jump back to the place we have remembered.
Note that `translate()` calls itself to translate the body.
The program is a tree, and this is how we walk through a tree.

When the whole program is translated, the last line of `compiler()` gives the list to our assembler, and we get the bytes.

### Moment of truth

```python
switches(compiler(blink))
```

```
block 0: 1000 1101
block 1: 0100 1101
block 2: 0000 1111
```

These are the very same switches that we have set by hand at the beginning of the story:

<video src="../kit/blink.mp4" autoplay loop muted playsinline></video>

But now it is the computer who has done all the work.
We have written a program in python, and it runs on a pile of logic gates.
I think it deserves a small celebration!

Now let us try [our counter](mystery.md#let-us-count):

```python
def count():
    while True:
        B += 1
        print(B)

switches(compiler(count))
```

```
SyntaxError: I do not understand: B += 1
```

Attention, it is not python who complains that the variable `B` does not exist.
This code is never executed, for us it is just a string that we turn into a tree, and the tree is perfectly fine.
The error comes from our own code generator: there is no `case` for `B += 1`, so it does not recognize the instruction.
From now on, all we have to do is to teach it new lines, one `case` at a time.

??? question "Try it yourself: teach it to count"
    Add two more `case`s to `translate()`, one for `B += 1` and one for `print(B)`.
    You do not need to draw the trees, python can print any branch as a text:

    ```python
    print(ast.dump(ast.parse("B += 1").body[0]))
    print(ast.dump(ast.parse("print(B)").body[0]))
    ```

    ```
    AugAssign(target=Name(id='B', ctx=Store()), op=Add(), value=Constant(value=1))
    Expr(value=Call(func=Name(id='print', ctx=Load()), args=[Name(id='B', ctx=Load())]))
    ```

    The counter must compile to this:

    ```
    block 0: 1000 1010
    block 1: 0000 1001
    block 2: 0000 1111
    ```

    Check that `A += 5` works as well, you do not need a separate `case` for each register.

    ??? tip "The answer"
        A name can be put in a variable too, exactly like a number:

        ```python
        case ast.AugAssign(ast.Name(reg), ast.Add(), ast.Constant(n)):
            assembly.append((reg, reg, n))
        case ast.Expr(ast.Call(ast.Name("print"), [ast.Name("B")])):
            assembly.append(("B", "OUT", 0))
        ```

        In the second `case` we write `"B"` and not a variable, because the output can only be connected to `B`.
        So the compiler still refuses to `print(A)`, and it is right.

So we know how to get into a loop.
But did you notice that we have no way to get *out* of it?
Our program can only repeat the same thing again and again, until we unplug the cable.
To do something smarter, it must be able to make a decision.

### Conditions

TD4 can make exactly one decision: to look at the [carry flag](computer.md#let-us-write-a-simulator), and to jump if it is not set.
Remember, the carry flag tells us that the last addition did not fit in four bits.
One decision is not much, but let us see what we can do with it.
For example, a lighthouse: it is dark for a long time, then there is a flash, then it is dark again.

```python
def lighthouse():
    while True:
        B += 1
        if carry:
            print(15)
            print(0)
```

Here `B` counts silently, the LEDs do not show it.
Once in 16 rounds it overflows, and only then all the LEDs flash.

As usual, let us look at the tree:

```python
tree = ast.parse(inspect.getsource(lighthouse))
loop = tree.body[0].body[0]
print(ast.dump(loop.body[1], indent=4))
```

```
If(
    test=Name(id='carry', ctx=Load()),
    body=[
        Expr(
            value=Call(
                func=Name(id='print', ctx=Load()),
                args=[
                    Constant(value=15)])),
        Expr(
            value=Call(
                func=Name(id='print', ctx=Load()),
                args=[
                    Constant(value=0)]))])
```

It looks a lot like a loop: a statement with other statements inside.
So the new `case` looks a lot like the previous one:

??? example "translate() with conditions"
    ```python hl_lines="14-18" linenums="1"
    def translate(statements, assembly):
        for statement in statements:
            match statement:
                case ast.Expr(ast.Call(ast.Name("print"), [ast.Constant(n)])):
                    assembly.append(("0", "OUT", n))
                case ast.Expr(ast.Call(ast.Name("print"), [ast.Name("B")])):
                    assembly.append(("B", "OUT", 0))
                case ast.AugAssign(ast.Name(reg), ast.Add(), ast.Constant(n)):
                    assembly.append((reg, reg, n))
                case ast.While(ast.Constant(True), body):
                    start = len(assembly)
                    translate(body, assembly)
                    assembly.append(("0", "PC", start))
                case ast.If(ast.Name("carry"), body, []):
                    hole = len(assembly)
                    assembly.append(None)
                    translate(body, assembly)
                    assembly[hole] = ("0", "PC", len(assembly), True)
                case _:
                    raise SyntaxError(f"I do not understand: {ast.unparse(statement)}")
    ```

The difference is in the jump.
A loop jumps backwards, so when we write the jump, we already know where to go.
And a condition jumps forward: if there is no carry, skip the body.
This jump comes before the body, and we do not know yet where the body ends.

So we put `None` in the list to reserve the block, translate the body, and only then come back and write the jump; `True` at the end means that it is conditional.
This trick is called **backpatching**, and real compilers do it too.

```python
switches(compiler(lighthouse))
```

```
block 0: 1000 1010
block 1: 0010 0111
block 2: 1111 1101
block 3: 0000 1101
block 4: 0000 1111
```

Yay it works!
Set the switches, choose the fast clock, and you will see a flash every 5 seconds: 15 rounds of 3 instructions, plus one round of 5 instructions with the flash.
At 10 instructions per second, it is exactly 5 seconds.

![](compiler/lighthouse.gif)

!!! warning "Do not wait"
    The carry flag [does not live long](computer.md#let-us-write-a-simulator): the very next instruction overwrites it.
    So `if carry` must be written immediately after the addition.
    If you put a `print(B)` between them, the condition will never be true.
    Our compiler does not check it, so it is up to us to be careful.

### And all the rest

I have added a few other instructions in the same way: `B -= 4`, `B = 12`, `A = B`, `A = input()`, `else`, `if not carry` and `break`.
There is nothing new in them, so I will not describe them here, the complete code is available [in this commit](https://github.com/ssloy/td4/tree/2bdfde09304fcf89f86de722218f928e32344318).

## Optimization

Our compiler is not very smart.
Look once again at the lighthouse:

```
block 0: B += 1
block 1: if not carry: go to 4
block 2: print(15)
block 3: print(0)
block 4: go to 0
```

While the lighthouse is dark, the computer jumps from the block 1 to the block 4, only to find there another jump, to the block 0.
Why not go to the block 0 directly?
You and I see it at once, but the compiler does not: when it wrote the first jump, it only knew where the body ended.

It is not its fault.
Code generation translates one small piece of the program at a time, and it is much simpler if it does not try to be clever.
Being clever is the job of the third part: it looks at the whole list of instructions, and finds things like this one.

For a lighthouse it is not a big deal.
But we only have 16 blocks, and sooner or later we will want to write a program that does not fit.
Then every instruction will count, and this is what the [next chapter](optimizer.md) is about.

--8<-- "comments.html"

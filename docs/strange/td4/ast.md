---
title: Python reads Python
---

# Python reads Python

[Last time](assembler.md) we wrote an assembler.
We tell it which instructions we want, and it takes care of the bits.
But it is still us who translate the program into instructions, line by line.
Now we want the computer to do that part too. I want to write:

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

A program that takes a text in one language and translates it to another one is called a **compiler**.
In our case, it goes from Python to the bytes of TD4.

Compilers have a reputation of being scary, and the big ones really are: they have millions of lines of code.
But the idea is simple, and we will build ours in small steps.
At the end of each step there will be something to run.

## How to read a program

Before we translate a program, we need to read it.
And this is usually the first big chapter in any book about compilers: how to cut the text into words, how to find where a loop starts and where it ends, what to do with parentheses, and so on.

We are going to cheat.
There is already a program that knows perfectly well how to read Python, and it is Python itself!
It has two standard modules that do exactly what we need.

## From a function to its text

Let us start with something simpler than a loop, just two lines:

```python
def hello():
    print(1)
    print(2)
```

The module `inspect` can find the source code of any function:

```python
import inspect

print(inspect.getsource(hello))
```

```
def hello():
    print(1)
    print(2)
```

Note that we wrote `hello` and not `hello()`.
We do not call the function, we only ask what is written inside.
In fact, we will *never* call it: this program is not for our big computer, it is for the tiny one.

## From a text to a tree

What we have now is just a string of characters.
The module `ast` turns it into something much more convenient:

```python
import ast

tree = ast.parse(inspect.getsource(hello))
function = tree.body[0]
for statement in function.body:
    print(ast.dump(statement))
```

```
Expr(value=Call(func=Name(id='print', ctx=Load()), args=[Constant(value=1)]))
Expr(value=Call(func=Name(id='print', ctx=Load()), args=[Constant(value=2)]))
```

Do not be afraid of all these parentheses, let us read the first line slowly, from the outside to the inside:

- `Expr`: this line is an expression,
- `Call`: which is a call of a function,
- `Name(id='print')`: the function is named `print`,
- `Constant(value=1)`: and its argument is the number 1.

No more spaces, commas and parentheses, only the meaning.
This is called an **abstract syntax tree**, hence the name of the module.
Why a tree?
Because the things are nested one inside another: a function contains statements, a statement contains a call, a call contains a name and a number.
If you are a bit lost, check the [corresponding chapter](/tinycompiler/ast/) of my tinycompiler project.

## Our first compiler

Now we need to look at a branch of the tree, and to decide which instruction it is.
And there is a very convenient tool for it, we have already used it in our [first simulator](computer.md#let-us-write-a-simulator).
It is `match`, but this time we will match not a number, but a whole tree:

```python
from assembler import instruction, switches

def translate(statement):
    match statement:
        case ast.Expr(ast.Call(ast.Name("print"), [ast.Constant(n)])):
            return instruction("0", "OUT", n)
        case _:
            raise SyntaxError(f"I do not understand: {ast.unparse(statement)}")
```

Compare the first `case` with the output of `ast.dump()` above, it is the same thing!
We just draw the tree that we are looking for, and we put a variable `n` in the place of the number.
If the statement has this shape, Python puts the actual number in `n`, and we give it to our assembler.

And if the statement looks like anything else, we honestly admit that we do not understand it.

The rest is easy: take a function, get its tree, and translate the statements one by one.

```python
def compiler(function):
    tree = ast.parse(inspect.getsource(function))
    return [translate(statement) for statement in tree.body[0].body]
```

Let us try it:

```python
switches(compiler(hello))
```

```
block 0: 1000 1101
block 1: 0100 1101
```

These are the first two blocks of our blinking program!
But this time nobody told the computer that `print(1)` is "zero plus one to the output", it has found it itself.

This is a real compiler.
Well, the only thing it understands is `print` with a number.
But look what happens if we give it something else:

```python
def greedy():
    print(1)
    print(A)

compiler(greedy)
```

```
SyntaxError: I do not understand: print(A)
```

It does not crash in some obscure place, and it does not silently produce garbage.
It points at the line it does not like.

??? question "Try it yourself: teach it to count"
    Our compiler does not understand these two lines:

    ```python
    def count():
        B += 1
        print(B)
    ```

    Add two more `case`s to `translate()` to fix it.
    First, look at the trees, they tell you what to write:

    ```python
    for statement in ast.parse(inspect.getsource(count)).body[0].body:
        print(ast.dump(statement))
    ```

    ```
    AugAssign(target=Name(id='B', ctx=Store()), op=Add(), value=Constant(value=1))
    Expr(value=Call(func=Name(id='print', ctx=Load()), args=[Name(id='B', ctx=Load())]))
    ```

    Then compile it.
    You must get the first two blocks of [our counter](computer.md#let-us-count):

    ```
    block 0: 1000 1010
    block 1: 0000 1001
    ```

    Check that `A += 5` works as well, you do not need a separate `case` for each register!

    ??? tip "The answer"
        A name can be put in a variable too, exactly like a number:

        ```python
        case ast.AugAssign(ast.Name(reg), ast.Add(), ast.Constant(n)):
            return instruction(reg, reg, n)
        case ast.Expr(ast.Call(ast.Name("print"), [ast.Name("B")])):
            return instruction("B", "OUT")
        ```

        In the second `case` we write `"B"` and not a variable, because the output can only be connected to `B`.
        So the compiler still refuses to `print(A)`, and it is right.

--8<-- "comments.html"

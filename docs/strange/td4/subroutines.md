---
title: Subroutines
---

# Subroutines

This time we will do something pretty odd for TD4: subroutines.
Why? Because I can, and because nobody expects them from a computer with 16 bytes of memory.
For example, let us make a traffic light: a long green, a short yellow, a long red, then red and yellow together for a short time, and all over again.
We need to wait four times, so let us write the waiting once, and give it a name:

```python
def traffic_light():
    def wait(A=15):             # count down from A to zero
        while True:
            A -= 1
            if not carry:       # below zero: time is up, and A is 15 again
                return

    while True:
        print(0b001)            # green
        wait()
        print(0b010)            # yellow
        wait(4)
        print(0b100)            # red
        wait()
        print(0b110)            # red and yellow
        wait(4)
```

In python, there is nothing special about this program.
But TD4 can neither call a function nor return from it: there are no such instructions.
We will have to make them from what we have.

What does it mean to call a function?
The computer executes the instructions one after another, and `wait()` is just a few instructions placed after the main program.
To call it, we leave the main program, execute these instructions, and then come back to where we left.

To leave is easy: there is an instruction "go to the block number so-and-so", this is how our loops work.
But where should `wait()` go when it is done?
After the first call it is time for the yellow light, and after the second one for the red light.
The same instruction must send us to different places!

So the main program has to leave a note: "when you are done, go to the block 3".
We write this number in `B` just before going to `wait()`.
And the last instruction of `wait()` says "go to the block whose number is in `B`".
Luckily, TD4 can do it, this is one of the [undocumented instructions](mystery.md#undocumented-instructions).

![](subroutines/call.svg)

That's the whole trick!
What about the parameter?
There is nothing to invent: we put it in `A`, and the function finds it there.

!!! warning "`B` is taken"
    While a function is running, `B` holds the return address.
    So the function can not use `B`, and it can not call another function: the second return address would overwrite the first one.
    And after a call, whatever the main program had in `B` is lost.
    Our compiler does not check it, so be careful.

## Code generation

We need to add three cases to the `translate()` function: a `return`, a call, and a call with a parameter.
A `return` is one instruction, and a call is two of them.
A call with a parameter is an assignment followed by a call without parameters:

```python
case ast.Return():                                              # return
    assembly.append(("B", "PC", 0))
case ast.Expr(ast.Call(ast.Name(name), [])):                    # wait()
    assembly.append(("PC", "B", len(assembly) + 2))
    assembly.append(("0", "PC", name))
case ast.Expr(ast.Call(ast.Name(name), [ast.Constant(n)])):     # wait(n)
    assembly.append(("0", "A", n))
    translate([ast.Expr(ast.Call(ast.Name(name), []))], assembly)
```

There are two strange things here.

First, the return address is written as `("PC", "B", n)`, and not as `("0", "B", n)`.
For the switches it is the same instruction, `B = n`.
But the optimizer must know that this number is an address, and we will see why in a minute.

Second, the jump goes to a name, `("0", "PC", "wait")`.
We do not know the address of the function yet, because we have not translated it.
It is [backpatching](compiler.md#conditions) once again: when we get to the function, we replace its name with the address.
So there is one more case, for the function itself:

```python
case ast.FunctionDef(name, _, body):                            # def wait(A):
    assembly.append(("0", "PC", 0))
    for block in range(len(assembly)):
        if assembly[block] == ("0", "PC", name):
            assembly[block] = ("0", "PC", len(assembly))
    translate(body, assembly)
    assembly.append(("B", "PC", 0))
```

The first line is a fence: if the code above comes to its end, it starts again, and does not run into the function by accident.
The last line is a `return`, in case the programmer did not write one.

Finally, the computer starts at the block 0, so the main program must come first, and the functions after it.
In python it is the other way around: a function must be defined before we call it.
So the compiler has to sort them:

```python hl_lines="4 5"
def compiler(function):
    tree = ast.parse(inspect.getsource(function))
    assembly = []
    body = sorted(tree.body[0].body, key=lambda s: isinstance(s, ast.FunctionDef))
    translate(body, assembly)                   # the functions go after the main program
    optimize(assembly)
    if len(assembly) > 16:
        raise SyntaxError(f"{function.__name__} needs {len(assembly)} blocks, but there are only 16")
    return [instruction(*line) for line in assembly]
```

## Optimization

Without optimization our traffic light needs 22 blocks.
The [three rules](optimizer.md) still work, but they must learn that there are addresses not only in jumps.

When we remove a line, everything below moves up, and the return addresses must be corrected as well.
This is why we have marked them: if we see `B = 3`, we can not know whether 3 is an address or just a number.
But `("PC", "B", 3)` is clearly an address:

```python hl_lines="4"
def remove(assembly, i):
    del assembly[i]
    for j, (source, dest, n, *conditional) in enumerate(assembly):
        if "PC" in (source, dest) and n > i:
            assembly[j] = (source, dest, n - 1, *conditional)
```

In the same way, a line is not dead if some function returns to it.

And jump threading has got two new cases:

- a jump to a `return` is a `return` itself;
- if a function returns to a jump, it can return directly to its target.

This is what we get after optimization, exactly 16 blocks:

```
block 0: 1000 1101    # print(0b001)
block 1: 1100 1110    # B = 3
block 2: 1011 1111    # go to d
block 3: 0100 1101    # print(0b010)
block 4: 0010 1100    # A = 4
block 5: 1110 1110    # B = 7
block 6: 1011 1111    # go to d
block 7: 0010 1101    # print(0b100)
block 8: 0101 1110    # B = a
block 9: 1011 1111    # go to d
block a: 0110 1101    # print(0b110)
block b: 0010 1100    # A = 4
block c: 0000 1110    # B = 0
block d: 1111 0000    # A -= 1
block e: 0000 0011    # if not carry: go to B
block f: 1011 1111    # go to d
```

Take a look at the last call, in the blocks b and c.
There is no jump to the function, because the function is just below.
And there is no jump back to the beginning of the loop either, `wait()` returns there by itself!

Set the switches, and choose the fast clock: green and red stay on for 5 seconds each, and the two short phases take almost 2.

![](subroutines/traffic.gif)

And how does it work on real computers?
Surprisingly, almost in the same way.
Take ARM, the processor in your phone: a call puts the return address in a special register, just like our `B`, and a return is a jump to this address.
The first few parameters are passed in registers too, just like our `A`.

The complete code is available [here](https://github.com/ssloy/td4).

--8<-- "comments.html"

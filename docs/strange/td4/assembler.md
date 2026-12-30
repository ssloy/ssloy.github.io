---
title: Assembler
---

# Assembler

We know everything about our computer, and we even have [its simulator](mystery.md#a-better-simulator) in a few lines of python.
But programming it is still a pain: we think in terms of instructions, look up the opcodes, put the bits together, mirror them, and flip the switches.
The last part is fun, all the rest is a job for a machine.

A program that does this job is called an assembler.
We give it a list of instructions, and it gives us the bytes, one byte per instruction.
It does not try to be smart: we still decide which instructions to use, the assembler only takes care of the bits.

So here is the goal.
We write our blinking program as a list of three instructions, "send 1 to the LEDs", "send 2 to the LEDs" and "go to 0", and we want to get the positions of the switches:

```
block 0: 1000 1101
block 1: 0100 1101
block 2: 0000 1111
```

Real assemblers have thousands of lines of code.
Ours will have about a dozen.

## One instruction, one byte

Let us start with the smallest possible program, a single instruction.
How do we find the byte for "send 1 to the LEDs", or `print(1)` in python?

Recall that TD4 has [only one instruction](mystery.md#one-instruction-to-rule-them-all):

$$\text{destination} \leftarrow \text{source} + n$$

To send 1 to the LEDs is to store \(0 + 1\) in the output register.
So the source is zero, the destination is `OUT`, and \(n = 1\).
The number \(n\) goes to the lower half of the byte as is.
The upper half is the opcode, and this is the only thing we need to find.

## The decoder, backwards

We could take the documentation, and type in the table of opcodes by hand.
But we already have a function that knows everything about the opcodes, it is the decoder from our simulator!
It answers the question "what does this opcode do?":

```python
from td4 import TD4, decoder

print(decoder(0b1011, carry=0))
```

```
('0', 'OUT')
```

The assembler needs to ask the opposite question: "which opcode does this?"
There are only 16 opcodes, so let us simply ask the decoder about all of them, and write down the answers in a dictionary:

```python
OPCODES = {}
for opcode in range(16):
    source, dest = decoder(opcode, carry=0)
    conditional = decoder(opcode, carry=1) != (source, dest)
    OPCODES[source, dest, conditional] = opcode
```

Why do we ask twice?
Because of the conditional jumps.
Without the carry, the opcodes `1110` and `1111` do exactly the same thing, they both jump.
The difference shows up only when the carry flag is set: the first one does nothing, and the second one still jumps.
So, if the answer of the decoder depends on the carry flag, the instruction is conditional.
It is not a trick, it is the very definition of a conditional instruction.

Here is what we have got:

| Source | Destination | Conditional | Opcode |
|:------:|:-----------:|:-----------:|:------:|
| `A`    | `A`         |             | `0000` |
| `B`    | `A`         |             | `0001` |
| `IN`   | `A`         |             | `0010` |
| zero   | `A`         |             | `0011` |
| `A`    | `B`         |             | `0100` |
| `B`    | `B`         |             | `0101` |
| `IN`   | `B`         |             | `0110` |
| zero   | `B`         |             | `0111` |
| `B`    | `OUT`       |             | `1001` |
| zero   | `OUT`       |             | `1011` |
| `B`    | `PC`        | yes         | `1100` |
| `B`    | `PC`        |             | `1101` |
| zero   | `PC`        | yes         | `1110` |
| zero   | `PC`        |             | `1111` |

Note that we did not type a single opcode, all of them come from the decoder.
Therefore, the assembler and the simulator can never disagree.
And we have got the undocumented jumps for free!

??? question "We asked for 16 opcodes, why are there only 14 rows?"
    The opcode `1000` does the same thing as `1001`, and `1010` does the same thing as `1011`.
    They have the same key in the dictionary, so the last one wins.
    We lose nothing: to print a number, one opcode is enough.

## Putting the byte together

Now we can build any instruction.
The opcode goes to the upper half of the byte, and the number goes to the lower one:

```python
def instruction(source, dest, n=0, conditional=False):
    return OPCODES[source, dest, conditional] * 16 + n % 16
```

There is only room for four bits, hence `n % 16`.
It also lets us write negative numbers: -1 becomes 15, and we know that [adding 15 is the same as subtracting 1](mystery.md#there-is-no-subtraction).

Let us check it with `print(1)`:

```python
print(f"{instruction('0', 'OUT', 1):08b}")
```

```
10110001
```

It is exactly the byte that we have set by hand on the very first switches.

What if we ask for something impossible?
For example, let us try to print `A`:

```python
instruction("A", "OUT")
```

```
KeyError: ('A', 'OUT', False)
```

It is not a bug, it is a fact about the hardware: there is no opcode that sends `A` to the output.
If we want to print `A`, we need to copy it to `B` first.

## From bytes to switches

There is one last boring job to automate.
The switch 1 is the lowest bit, so we need to mirror each byte:

```python
def switches(rom):
    for block, byte in enumerate(rom):
        bits = f"{byte:08b}"[::-1]
        print(f"block {block:x}: {bits[:4]} {bits[4:]}")
```

And here is our blinking program:

```python
blink = [
    instruction("0", "OUT", 1),    # print(1)
    instruction("0", "OUT", 2),    # print(2)
    instruction("0", "PC",  0),    # go to 0
]
switches(blink)
```

```
block 0: 1000 1101
block 1: 0100 1101
block 2: 0000 1111
```

Compare it with the video, all the switches are in their places:

<video src="../kit/blink.mp4" autoplay loop muted playsinline></video>

If you do not have the board at hand, run the program in the simulator:

```python
computer = TD4(blink)
for tick in range(1, 7):
    computer.step()
    print(f"tick {tick}: LEDs {computer.reg['OUT']:04b}")
```

```
tick 1: LEDs 0001
tick 2: LEDs 0010
tick 3: LEDs 0010
tick 4: LEDs 0001
tick 5: LEDs 0010
tick 6: LEDs 0010
```

## That's it

We have got a working assembler, and it is tiny, because all the knowledge was already in the decoder.
We do not need to remember the opcodes anymore, and we never mirror the bits by hand.

But let us take another look at our program:

```python
blink = [
    instruction("0", "OUT", 1),    # print(1)
    instruction("0", "OUT", 2),    # print(2)
    instruction("0", "PC",  0),    # go to 0
]
```

The comments on the right are what we *want*, and the code on the left is what the machine *needs*.
Who translated one into the other?
We did.
It was us who understood that `print(1)` means "send zero plus one to the output", and it was us who turned the `while True` loop into a jump to the block 0.

It would be much nicer to write only the right column, and let the computer figure out the left one.
A program that does it is called a compiler, and this is what we are going to write next.

??? question "Try it yourself: a counter"
    This program counts on the LEDs:

    ```python
    while True:
        B += 1
        print(B)
    ```

    Translate it to a list of calls to `instruction()`, and print the switches.
    You will find the answer [here](mystery.md#let-us-count).

--8<-- "comments.html"

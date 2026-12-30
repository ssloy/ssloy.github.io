---
title: The missing instructions
---

# The missing instructions

We have just written [a simulator](computer.md#let-us-write-a-simulator), and it follows the documentation to the letter.
But there is something strange about this documentation.
The opcode has four bits, so there must be 16 instructions, and the table lists only 12 of them.
The opcodes `1000`, `1010`, `1100` and `1101` are missing!

Our simulator raises an exception if it encounters one of these.
But the real computer has no exceptions.
It is a bunch of wires and logic gates, it can not refuse to work: whatever we set on the switches, *something* will happen on the next tick.
What exactly?
The documentation does not say a word.

Let us investigate.

## What is inside

To answer the question, we need to open the CPU and see how it is done.
Here is the block diagram from the [documentation of the kit](https://github.com/wuxx/TD4-4BIT-CPU):

![](mystery/diagram.png)

It can be confusing at first glance, so let us take it piece by piece.
Solid lines carry data, and dashed lines carry control signals.
We already know the program counter and the ROM at the bottom left.
Here are the other blocks:

- **Registers.** There are four of them: the program counter, the output register connected to the LEDs, and our two variables `A` and `B`.
- **Adder.** The ALU of a big CPU can do many things, but the ALU of TD4 can only add two numbers. One of them is always the immediate value, it comes straight from the ROM.
- **Data selector.** It chooses the other number to add. There are four candidates: `A`, `B`, the input port (our red keyboard), or simply zero.
- **Decoder.** A handful of logic gates that translate the opcode into the control signals.

Look at the long wire that goes from the adder back to the left.
The result arrives at *all four* registers at once, but the decoder tells only one of them to store it, and the others ignore it.
So, the decoder makes two choices: where the data comes from, and where the result goes to.

What does our blinking program look like from the inside?
The data selector always chooses zero:

| `PC` | Data selector | Adder     | Who stores the result |
|:----:|:-------------:|:---------:|:---------------------:|
| 0    | zero          | 0 + 1 = 1 | output register       |
| 1    | zero          | 0 + 2 = 2 | output register       |
| 2    | zero          | 0 + 0 = 0 | program counter       |

It may look silly to add zero, but there is no other path for the data.

### Let us count

Blinking does not need any variables, so let us try something more interesting.
This program counts on the LEDs, and it also has three instructions:

| Block | Switches 1 to 8 | Byte        | Meaning                |
|:-----:|:---------------:|:-----------:|:-----------------------|
| 0     | `1000 1010`     | `0101 0001` | add 1 to `B`           |
| 1     | `0000 1001`     | `1001 0000` | send `B` to the LEDs   |
| 2     | `0000 1111`     | `1111 0000` | go back to the block 0 |

After a reset all registers contain zeroes.
Here are the first ticks, the last two columns show the registers after the tick:

| Tick | `PC` | Data selector | Adder     | Who stores the result | `B` | LEDs   |
|:----:|:----:|:-------------:|:---------:|:---------------------:|:---:|:------:|
| 1    | 0    | `B`           | 0 + 1 = 1 | `B`                   | 1   | `0000` |
| 2    | 1    | `B`           | 1 + 0 = 1 | output register       | 1   | `0001` |
| 3    | 2    | zero          | 0 + 0 = 0 | program counter       | 1   | `0001` |
| 4    | 0    | `B`           | 1 + 1 = 2 | `B`                   | 2   | `0001` |
| 5    | 1    | `B`           | 2 + 0 = 2 | output register       | 2   | `0010` |

### The decoder

The decoder is the only block that knows about the opcodes, so this is where the answer must be.
Here are its equations, where \(D_7 D_6 D_5 D_4\) is the opcode and \(C\) is the carry flag:

$$
\begin{aligned}
\text{SEL}_A &= D_4 \lor D_7 \\
\text{SEL}_B &= D_5 \\
\overline{\text{LOAD}_0} &= D_6 \lor D_7 \\
\overline{\text{LOAD}_1} &= \overline{D_6} \lor D_7 \\
\overline{\text{LOAD}_2} &= \overline{\overline{D_6} \land D_7} \\
\overline{\text{LOAD}_3} &= \overline{D_6 \land D_7 \land (\overline{C} \lor D_4)}
\end{aligned}
$$

The pair \(\text{SEL}_B \text{SEL}_A\) chooses the source: `00` is `A`, `01` is `B`, `10` is the input port and `11` is zero.
The load signals are active low, and choose who stores the sum: `A`, `B`, the output port and `PC`, respectively.
The carry flag \(C\) is not shown on the diagram, but here it is, in the very last equation.
This is all it can do: prevent the program counter from storing the result.

### A better simulator

Now let us forget the documentation, and write another simulator.
This time we do not care what the instructions *mean*, we just follow the wires, one function per block of the diagram:

```python
# The TD4, one function per block of the schematic:
#
#   ROM -> decoder -> selector -> adder -> registers (A, B, OUT, PC)

def decoder(opcode, carry):
    """Choose what goes into the adder, and which register stores the result."""
    d7, d6, d5, d4 = opcode // 8, opcode // 4 % 2, opcode // 2 % 2, opcode % 2
    source = ("A", "B", "IN", "0")[2 * d5 + (d4 or d7)]
    dest   = ("A", "B", "OUT", "PC")[2 * d7 + d6]
    if dest == "PC" and carry and not d4:
        dest = None                         # "if not carry: go to n" does not jump
    return source, dest


def selector(source, a, b, in_port):
    """Let one of the four inputs through."""
    return {"A": a, "B": b, "IN": in_port, "0": 0}[source]


def adder(x, y):
    """Add two 4-bit numbers: a 4-bit sum and a carry."""
    return (x + y) % 16, (x + y) // 16


class TD4:
    def __init__(self, rom):
        self.rom = rom + [0] * (16 - len(rom)) # unused blocks are all off
        self.reset()

    def reset(self):
        self.reg = {"A": 0, "B": 0, "OUT": 0, "PC": 0}
        self.carry = 0

    def step(self, in_port=0):
        """One clock tick."""
        reg = self.reg
        byte = self.rom[reg["PC"]]
        opcode, n = byte // 16, byte % 16

        source, dest = decoder(opcode, self.carry)
        data = selector(source, reg["A"], reg["B"], in_port)
        result, self.carry = adder(data, n)

        reg["PC"] = (reg["PC"] + 1) % 16    # the PC counts by itself...
        if dest:
            reg[dest] = result              # ...unless this loads it: a jump
```

Here `n` is the immediate value.
The method `step()` is the whole computer, and it reads exactly like the diagram: ROM, decoder, data selector, adder, registers.

The decoder is nothing but the equations above.
The number `2 * d5 + (d4 or d7)` is the pair \(\text{SEL}_B \text{SEL}_A\).
As for the load signals, notice that only one register can be chosen at a time, and that it is given by the bits \(D_7 D_6\).

Let us run our blinking program:

```python
blink = [0b1011_0001,    # print(1)
         0b1011_0010,    # print(2)
         0b1111_0000]    # go to 0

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

The output is exactly the same as before.
But look at the code: there is no list of instructions anymore!
No `ADD`, no `MOV`, no `JMP`, and there is no such thing as an unknown opcode.

## One instruction to rule them all

So where have all the instructions gone?
The truth is that there is only one, and it always does the very same thing:

$$\text{destination} \leftarrow \text{source} + \text{Im}$$

The opcode merely chooses the source and the destination.
The source is `A`, `B`, the switches or zero, and the destination is `A`, `B`, the LEDs or the program counter.
Twelve names in the documentation are just twelve ways to fill in the blanks.

### There is no subtraction

...but there is no need for it either: the sums are computed modulo 16, so subtracting \(n\) is the same as adding \(16-n\).
For example, `ADD A, 15` decrements `A`.
Note the meaning of the carry flag in this case:

- carry = 1: the result did **not** go below zero;
- carry = 0: the result went below zero and wrapped around.

Therefore, `ADD A, 15` followed by `JNC` jumps if `A` was equal to zero before the decrement.

### Moves can add for free

The documentation asks for `Im = 0` in five instructions.
Nothing in the hardware enforces it, and since `Im` is always added, we get for free:

| Opcode | Documented | What it really does |
|:------:|:-----------|:--------------------|
| `0001` | `MOV A, B` | `A = B + Im`        |
| `0010` | `IN A`     | `A = input + Im`    |
| `0100` | `MOV B, A` | `B = A + Im`        |
| `0110` | `IN B`     | `B = input + Im`    |
| `1001` | `OUT B`    | `output = B + Im`   |

These additions update the carry flag like any other.

## Undocumented instructions

Now we are ready to answer the question: what do the opcodes `1000`, `1010`, `1100` and `1101` do?
The decoder has no notion of an illegal instruction, whatever we feed it, it selects some source and some destination.
It suffices to evaluate its equations for the four missing opcodes:

| Opcode | Mnemonic      | Effect                      |                      |
|:------:|:--------------|:----------------------------|:---------------------|
| `1000` | `OUT B+Im`    | `output = B + Im`           | duplicates `1001`    |
| `1010` | `OUT Im`      | `output = Im`               | duplicates `1011`    |
| `1100` | `JNC B+Im`    | `if not carry: PC = B + Im` | **new**              |
| `1101` | `JMP B+Im`    | `PC = B + Im`               | **new**              |

The mnemonics are mine, there are no official ones.
Two opcodes are mere duplicates, but the other two are really interesting: these are **computed jumps**, the target depends on the contents of the register `B`.

!!! note
    This table is derived from the schematic of the MuseLab board v1.3, and I have [checked](#does-it-really-work) both computed jumps on the real hardware.
    Other TD4 variants may have a different decoder, so run the test on your board first.

What are they good for?

- **Jump tables.** The data can choose where to go, without a single comparison: read a number to `B`, and `JMP B+Im` brings us directly to the right place in the program.
- **Subroutines.** If `B` holds a return address, then `JMP B+0` is a return instruction, and `JNC B+0` is a conditional one. A call is a pair of instructions: load the return address to `B`, and jump to the subroutine. Naturally, there is no stack: a subroutine must preserve `B`, and can not call another one.

## Does it really work?

All this is nice in theory, but does the real computer agree?
Here is a program that uses both computed jumps, and this time let us write it in python:

```python
def test():
    def check():
        A += 1
        if not carry:
            return          # 1100: conditional return
        print(4)
        return              # 1101: return

    A = 0
    print(1)
    check()                 # no carry, returns at once
    print(2)
    A = 15
    check()                 # carry, shows 4 before returning
    print(15)
    return
```

The subroutine `check()` is called from two different places, and it has two ways to return.
My compiler (we will talk about it later) translates it to 13 instructions:

| Block | Switches 1 to 8 | Meaning |
|:-----:|:---------------:|:--------|
| 0     | `1000 1101`     | `print(1)` |
| 1     | `1100 1110`     | `B = 3`, the return address |
| 2     | `1001 1111`     | go to 9: call |
| 3     | `0100 1101`     | `print(2)` |
| 4     | `1111 1100`     | `A = 15` |
| 5     | `1110 1110`     | `B = 7`, the return address |
| 6     | `1001 1111`     | go to 9: call |
| 7     | `1111 1101`     | `print(15)` |
| 8     | `0001 1111`     | go to 8: stop here |
| 9     | `1000 0000`     | `A += 1` |
| a     | `0000 0011`     | **if not carry: go to `B`** |
| b     | `0010 1101`     | `print(4)` |
| c     | `0000 1011`     | **go to `B`** |

If everything works, the LEDs must show `0001`, `0010`, `0100` and finally `1111`.
Let us set the switches, and press the `RST` button:

<video src="../mystery/undocumented.mp4" autoplay loop muted playsinline></video>

It does work!
The undocumented instructions are very real, and we have got subroutines on a computer that was never supposed to have them.

If you try it on your board, and it behaves differently, the LEDs tell what is wrong:

- stuck at `0001`: the opcode `1100` ignores the register `B`;
- `0001`, `0010`, `0100` over and over again: the opcode `1101` ignores the register `B`.

--8<-- "comments.html"


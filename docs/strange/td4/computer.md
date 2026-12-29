---
title: Meet the computer
---

# Meet the computer

TD4 is not just a CPU, it is a whole computer on a single board.
It has everything a computer needs:

- **A keyboard**: the four red switches.
- **A screen**: the four red LEDs next to them. Yes, the resolution is 4 pixels.
- **A program memory**: the blue switches, 16 blocks of eight.
- **A CPU**: the black chips on the left. There are about a dozen of them, and each one is very simple.

<video src="../assembly/blink.mp4" autoplay loop muted playsinline></video>


Nothing else is needed.
Turn the power on, and the computer executes one command every second.
If you are in a hurry, there is a switch that makes it ten commands per second, this is the speed you see on the video.

Modern computers do the very same thing, only billions of times faster, and they are so complex that it is hard to see the forest for the trees.
TD4 is small enough to be understood completely, so let us do exactly that.

The program you see in the video blinks two pixels in turns.
Look at the video again: the whole program is right before your eyes, and it has only three instructions.
By the end of the next section you will be able to read it.

## Fetch, decode, execute, repeat

### The program

A program is a list of instructions, and it must be stored somewhere.
In TD4 it lives in the **ROM** (read-only memory), and here you can literally touch it: these are the blue switches.
Each block of eight switches is one byte of memory, and one byte is one instruction.
There are 16 blocks, so our programs can have up to 16 instructions.
To write a program we flip the switches by hand; no operating system, no files.

Look at the top row of the video.
Only the first three blocks are in use, all other switches are off:

| Block | Switches 1 to 8 | Byte        | Meaning                    |
|:-----:|:---------------:|:-----------:|:---------------------------|
| 0     | `1000 1101`     | `1011 0001` | send `0001` to the LEDs    |
| 1     | `0100 1101`     | `1011 0010` | send `0010` to the LEDs    |
| 2     | `0000 1111`     | `1111 0000` | go back to the block 0     |

Mind that the switch 1 is the **lowest** bit, whereas we write numbers starting from the highest one.
This is why the byte looks like a mirror image of the switches.

Now compare it with the Python code: the first two instructions are `print(1)` and `print(2)`, and the third one is the `while True` loop.

```python
while True:
    print(1)
    print(2)
```



### Fetch

The CPU executes one instruction at a time, so it needs to remember where it is.
This is the job of the **program counter**, or `PC` for short.
It stores a number from 0 to 15, the address of the current instruction.
The ROM receives this address, and answers with the byte set on the corresponding block of switches.

### Decode

The byte is made of two halves:

| Bits    | 7 6 5 4 | 3 2 1 0              |
|:--------|:-------:|:--------------------:|
| Meaning | opcode  | immediate value `Im` |

The **opcode** tells what to do, and the **immediate value** is the number to do it with.
In our program the opcode `1011` means "send the number to the LEDs", and `1111` means "jump to the address".
So the instructions 0 and 1 have the same opcode, and differ only in the immediate value: 1 lights up the first LED, and 2 lights up the second one.

### Execute

The data goes to the **ALU** (arithmetic logic unit), the part of the CPU that computes.
Then the result must be stored somewhere.
The ROM is read-only, so the CPU has a few tiny pieces of writable memory called **registers**, 4 bits each.
One of them is connected to the LEDs: whatever we write there, we see it on our 4-pixel screen immediately, and it stays there until the next write.

### Repeat

The program counter advances by one, and everything starts over with the next instruction.
Rinse, repeat.

And what about the jump?
The program counter is a register too, so an instruction can write to it.
In this case it does not advance, but takes the new value, and the execution continues from another place.
**A jump is nothing but a write to the program counter.**
This is how we make loops.

The rhythm is given by the clock: one tick, one instruction.
Besides the two automatic speeds, there is also a button to tick by hand, so you can execute a program step by step.
Here are the first ticks of our program:

| Tick | `PC` | Instruction             | LEDs after the tick |
|:----:|:----:|:------------------------|:-------------------:|
| 1    | 0    | send `0001` to the LEDs | `0001`              |
| 2    | 1    | send `0010` to the LEDs | `0010`              |
| 3    | 2    | go back to 0            | `0010`              |
| 4    | 0    | send `0001` to the LEDs | `0001`              |

Do you see it? The jump also takes one tick, and it does not touch the LEDs.
Therefore, the second LED stays on twice as long as the first one.

## Let us write a simulator

If we understand how it works, then we can program it.
Our blinking program uses only two different instructions, here is the complete list from the [documentation](https://github.com/wuxx/TD4-4BIT-CPU/blob/master/doc/instruction.md):

| Opcode | `Im` | Mnemonic    | Effect                    |
|:------:|:----:|:------------|:--------------------------|
| `0000` | `Im` | `ADD A, Im` | `A = A + Im`              |
| `0001` | `0000` | `MOV A, B`  | `A = B`                   |
| `0010` | `0000` | `IN A`      | `A = input`               |
| `0011` | `Im` | `MOV A, Im` | `A = Im`                  |
| `0100` | `0000` | `MOV B, A`  | `B = A`                   |
| `0101` | `Im` | `ADD B, Im` | `B = B + Im`              |
| `0110` | `0000` | `IN B`      | `B = input`               |
| `0111` | `Im` | `MOV B, Im` | `B = Im`                  |
| `1001` | `0000` | `OUT B`     | `output = B`              |
| `1011` | `Im` | `OUT Im`    | `output = Im`             |
| `1110` | `Im` | `JNC Im`    | `if not carry: PC = Im`   |
| `1111` | `Im` | `JMP Im`    | `PC = Im`                 |

??? note "`JNC` or `JZ`?"
    The [documentation of the kit](https://github.com/wuxx/TD4-4BIT-CPU/blob/master/doc/instruction.md) calls the instruction `1110` `JZ`.
    The name is misleading: it tests the carry flag, and not whether the result is zero.

Here `A` and `B` are two registers at our disposal, 4 bits each.
These are all the variables we have!

The last piece of the puzzle is the **carry flag**, one more bit of memory.
The sum of two 4-bit numbers may not fit in 4 bits: \(15 + 1 = 16\).
The registers keep the lower four bits, so the result wraps around to 0, and the fifth bit goes to the carry flag.
The instruction `JNC` ("jump if no carry") looks at it to decide whether to jump or not, and this is how we make conditions.

!!! warning "The carry flag does not live long"
    **Every** instruction overwrites the carry flag, including moves, outputs and jumps.
    A conditional jump sees the carry of the instruction executed just before it, so it must immediately follow the addition it tests.

Now we can write a simulator as people usually do: take the documentation, and transcribe the instructions one by one.

```python
def simulate(rom, ticks, keyboard=0):
    A = B = LEDs = PC = carry = 0
    for tick in range(1, ticks+1):
        opcode, Im = rom[PC] // 16, rom[PC] % 16            # fetch and decode
        jump, overflow = None, 0
        match opcode:                                       # execute
            case 0b0000: overflow, A = divmod(A + Im, 16)   # ADD A, Im
            case 0b0001: A = B                              # MOV A, B
            case 0b0010: A = keyboard                       # IN  A
            case 0b0011: A = Im                             # MOV A, Im
            case 0b0100: B = A                              # MOV B, A
            case 0b0101: overflow, B = divmod(B + Im, 16)   # ADD B, Im
            case 0b0110: B = keyboard                       # IN  B
            case 0b0111: B = Im                             # MOV B, Im
            case 0b1001: LEDs = B                           # OUT B
            case 0b1011: LEDs = Im                          # OUT Im
            case 0b1110: jump = None if carry else Im       # JNC Im
            case 0b1111: jump = Im                          # JMP Im
            case _: raise ValueError(f"unknown opcode {opcode:04b}")
        carry = overflow
        PC = (PC + 1) % 16 if jump is None else jump        # repeat
        print(f"tick {tick}: LEDs {LEDs:04b}")
```

Let us run our blinking program:

```python
blink = [0b1011_0001,    # OUT 1
         0b1011_0010,    # OUT 2
         0b1111_0000]    # JMP 0
simulate(blink, 6)
```

```
tick 1: LEDs 0001
tick 2: LEDs 0010
tick 3: LEDs 0010
tick 4: LEDs 0001
tick 5: LEDs 0010
tick 6: LEDs 0010
```

It works, and it even has the same rhythm as the real hardware: the second LED stays on twice as long.
Job done?

## Wait, why 12?

Look at the table once again.
The opcode has four bits, so there must be 16 instructions, but the documentation lists only 12 of them.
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

![](computer/diagram.png)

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


class CPU:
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
cpu = CPU(blink)
for tick in range(1, 7):
    cpu.step()
    print(f"tick {tick}: LEDs {cpu.reg['OUT']:04b}")
```

```
tick 1: LEDs 0001
tick 2: LEDs 0010
tick 3: LEDs 0010
tick 4: LEDs 0001
tick 5: LEDs 0010
tick 6: LEDs 0010
```

The output is exactly the same.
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
Here is a program that uses both computed jumps, and this time let us write it in Python:

```python
@td4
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

<video src="../computer/undocumented.mp4" autoplay loop muted playsinline></video>

It does work!
The undocumented instructions are very real, and we have got subroutines on a computer that was never supposed to have them.

If you try it on your board, and it behaves differently, the LEDs tell what is wrong:

- stuck at `0001`: the opcode `1100` ignores the register `B`;
- `0001`, `0010`, `0100` over and over again: the opcode `1101` ignores the register `B`.

--8<-- "comments.html"


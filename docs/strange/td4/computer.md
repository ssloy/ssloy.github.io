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

Nothing else is needed.
Turn the power on, and the computer executes one command every second.
If you are in a hurry, there is a switch that makes it ten commands per second, this is the speed you see on the video.

Modern computers do the very same thing, only billions of times faster, and they are so complex that it is hard to see the forest for the trees.
TD4 is small enough to be understood completely, so let us do exactly that.

Our program blinks two pixels in turns.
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

## What is inside

Now that we know what the computer does, let us open the CPU and see how it is done.
Here is the block diagram from the [documentation of the kit](https://github.com/wuxx/TD4-4BIT-CPU):

![](cpu/diagram.png)

Solid lines carry data, and dashed lines carry control signals.
We already know the program counter and the ROM at the bottom left.
Here are the other blocks:

- **Registers.** There are four of them: the program counter, the output register connected to the LEDs, and two registers `A` and `B` at our disposal. These two are all the variables we have.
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

## Let us count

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

## One instruction to rule them all

You might have noticed that all these instructions did the very same thing:

$$\text{destination} \leftarrow \text{source} + \text{Im}$$

It is true for every instruction of TD4.
The opcode merely chooses the source and the destination.

There is one last detail that is missing from the diagram.
The sum of two 4-bit numbers may not fit in 4 bits: \(15 + 1 = 16\).
The registers keep the lower four bits, so the result wraps around to 0, and the fifth bit is saved in a separate 1-bit register, the **carry flag**.
The decoder can look at it to decide whether to jump or not, and this is how we make conditions.

!!! warning "The carry flag does not live long"
    **Every** instruction overwrites the carry flag, including moves, outputs and jumps.
    A conditional jump sees the carry of the instruction executed just before it, so it must immediately follow the addition it tests.

## Documented instructions

Four bits of opcode give us 16 possible instructions, but the documentation lists only 12 of them.
Let us start with these, and then see what the other four do.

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

What about the opcodes `1000`, `1010`, `1100` and `1101`?
The instruction decoder is made of a handful of logic gates, it has no notion of an illegal instruction.
Whatever we feed it, it selects some source and some destination.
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
It suffices to evaluate the equations for the four missing opcodes:

| Opcode | Mnemonic      | Effect                      |                      |
|:------:|:--------------|:----------------------------|:---------------------|
| `1000` | `OUT B+Im`    | `output = B + Im`           | duplicates `1001`    |
| `1010` | `OUT Im`      | `output = Im`               | duplicates `1011`    |
| `1100` | `JNC B+Im`    | `if not carry: PC = B + Im` | **new**              |
| `1101` | `JMP B+Im`    | `PC = B + Im`               | **new**              |

The mnemonics are mine, there are no official ones.
Two opcodes are mere duplicates, but the other two are really interesting: these are **computed jumps**, the target depends on the contents of the register `B`.

!!! note
    This table is derived from the schematic of the kit, v1.3.
    Other TD4 variants may have a different decoder, so run the [test program](#test-program) on your board first.

### Jump tables

With `JMP B+Im` the data can choose where to go, without a single comparison.
This program reads the input port, and shows the corresponding Fibonacci number:

| Address | Code        | Instruction | Effect                |
|:-------:|:-----------:|:------------|:----------------------|
| 0       | `0110 0000` | `IN B`      | `B = input`           |
| 1       | `1101 0010` | `JMP B+2`   | `PC = B + 2`          |
| 2       | `1011 0001` | `OUT 1`     | input 0               |
| 3       | `1111 0000` | `JMP 0`     |                       |
| 4       | `1011 0001` | `OUT 1`     | input 2               |
| 5       | `1111 0000` | `JMP 0`     |                       |
| 6       | `1011 0010` | `OUT 2`     | input 4               |
| 7       | `1111 0000` | `JMP 0`     |                       |
| 8       | `1011 0011` | `OUT 3`     | input 6               |
| 9       | `1111 0000` | `JMP 0`     |                       |
| 10      | `1011 0101` | `OUT 5`     | input 8               |
| 11      | `1111 0000` | `JMP 0`     |                       |
| 12      | `1011 1000` | `OUT 8`     | input 10              |
| 13      | `1111 0000` | `JMP 0`     |                       |
| 14      | `1011 1101` | `OUT 13`    | input 12              |
| 15      | `1111 0000` | `JMP 0`     |                       |

Each entry of the table takes two instructions, hence the even inputs: set the position from 0 to 6 on the three upper switches, and leave the lowest one off.

!!! warning "Beware of 15"
    If the input is 15, `JMP B+2` jumps to the address \((15+2) \bmod 16 = 1\), that is, to itself.
    The program hangs until reset.
    An unconditional `JMP B+Im` always has exactly one such value of `B`.

### Subroutines

If `B` holds a return address, then `JMP B+0` is a return instruction, and `JNC B+0` is a conditional one.
A call is a pair of instructions: load the return address to `B`, and jump to the subroutine.

Here is a traffic light that changes each time we flip an input switch on and off.
The waiting code is shared between three calls:

| Address | Code        | Instruction | Effect                              |
|:-------:|:-----------:|:------------|:------------------------------------|
| 0       | `1011 0001` | `OUT 1`     | green                               |
| 1       | `0111 0011` | `MOV B, 3`  | return to 3                         |
| 2       | `1111 1000` | `JMP 8`     | call                                |
| 3       | `1011 0010` | `OUT 2`     | yellow                              |
| 4       | `0111 0110` | `MOV B, 6`  | return to 6                         |
| 5       | `1111 1000` | `JMP 8`     | call                                |
| 6       | `1011 0100` | `OUT 4`     | red                                 |
| 7       | `0111 0000` | `MOV B, 0`  | return to 0, fall into the subroutine |
| **8**   | `0010 0000` | `IN A`      | **subroutine**: wait for a switch   |
| 9       | `0000 1111` | `ADD A, 15` | carry = 0 if `A` was 0              |
| 10      | `1110 1000` | `JNC 8`     | still off                           |
| 11      | `0010 0000` | `IN A`      | wait for the release                |
| 12      | `0000 1111` | `ADD A, 15` |                                     |
| 13      | `1100 0000` | `JNC B+0`   | all off: return                     |
| 14      | `1111 1011` | `JMP 11`    | still on                            |

It takes 15 instructions, whereas repeating the waiting code three times would need 25, and the ROM has only 16.
Naturally, there is no stack: a subroutine must preserve `B`, and can not call another one.

## Test program

This program executes all four undocumented opcodes.
The last column gives the positions of the DIP switches 1 to 8, from left to right, for the MuseLab board.
Mind that the switch 1 is the **lowest** bit, so the code is reversed.

| Address | Code        | Instruction | Expected                | Switches    |
|:-------:|:-----------:|:------------|:------------------------|:-----------:|
| 0       | `0111 0001` | `MOV B, 1`  |                         | `1000 1110` |
| 1       | `1000 0001` | `OUT B+1`   | LEDs show `0010`        | `1000 0001` |
| 2       | `1010 0100` | `OUT 4`     | LEDs show `0100`        | `0010 0101` |
| 3       | `1101 0100` | `JMP B+4`   | jumps to 5              | `0010 1011` |
| 4       | `1111 0100` | `JMP 4`     | failure, stay here      | `0010 1111` |
| 5       | `0101 1111` | `ADD B, 15` | `B` = 0, carry = 1      | `1111 1010` |
| 6       | `1100 0100` | `JNC B+4`   | does not jump           | `0010 0011` |
| 7       | `0111 0001` | `MOV B, 1`  | `B` = 1, carry = 0      | `1000 1110` |
| 8       | `1100 1001` | `JNC B+9`   | jumps to 10             | `1001 0011` |
| 9       | `1111 0100` | `JMP 4`     | failure                 | `0010 1111` |
| 10      | `1011 1111` | `OUT 15`    | LEDs show `1111`        | `1111 1101` |
| 11      | `1111 1011` | `JMP 11`    | success, stay here      | `1101 1111` |

At 1 Hz the LEDs must show `0010`, then `0100`, and finally `1111`.
If they are stuck at `0100`, then the computed jumps do not work on your board.

--8<-- "comments.html"


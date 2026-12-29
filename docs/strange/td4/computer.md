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

<video src="../kit/blink.mp4" autoplay loop muted playsinline></video>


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

Now compare it with the python code: the first two instructions are `print(1)` and `print(2)`, and the third one is the `while True` loop.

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

Well, almost.
Count the instructions in the table: there are only 12 of them, and with four bits we can have 16.
[Where are the other four?](mystery.md)

--8<-- "comments.html"

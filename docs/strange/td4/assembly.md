# Assembly

No, not the assembly language, we will get there [later](computer.md).
First we need to build the computer.

There are many variants of TD4 out there.
Here I describe the board made by MuseLab v1.3; the schematic and the list of components can be found in its [GitHub repository](https://github.com/wuxx/TD4-4BIT-CPU).

You do not need any background in electronics for this kit, a programmer will be quite all right with it.
My 12-year-old has assembled it just fine.
I helped along the way, especially with the surface-mount components, so here are a few tips for those who are not proficient in electronics.

## What you need

- a regular soldering iron with a fine tip, thin solder, and some flux, preferably a mild one that you do not need to wash off. If you do not have any, a thin rosin-core solder wire will do;
- tweezers and small side cutters;
- a multimeter, even the cheapest one;
- a micro-USB cable and a wall charger;
- desoldering wick, because everyone makes mistakes.

!!! warning "Before you give a soldering iron to a kid"
    Open the window, and wash your hands afterwards.
    Wear glasses when you cut the leads: they fly surprisingly far.
    And obviously, stay around, the thing is at 350°C.

The general rule is **the lowest components first**.
When you flip the board to solder, it lies flat on the table and holds the components in place.
If you start with the tall ones, everything else will be falling out.

## Surface-mount components

There are only five of them, four LEDs and the micro-USB connector:

![](assembly/smd-1.jpg)

I recommend to solder them first.
It is crucial to get them right, and other components would only get in the way.
Surface mount sounds scary, but these parts are big enough for a regular soldering iron, there is no need for a hot air gun and solder paste.

### LEDs

An LED is a diode: the current flows only in one direction, so **the polarity matters**.
The tiny markings are not very reliable, but it is easy to check with a multimeter.
Put it in the diode test mode, and touch both ends of the LED with the probes.
If nothing happens, swap the probes.
When the LED glows, the red probe is on the anode (+), and the black one is on the cathode (-).

On the board, the cathode goes to the **bottom**, towards the labels `b3`, `b2`, `b1` and `b0`.
It is the direction where the little triangles on the silkscreen point.

To solder an LED, put a bit of solder on *one* pad only.
Hold the LED with the tweezers, melt this solder, and slide the LED in place.
Check that it is straight, then solder the other end.

### Micro-USB connector

This is the trickiest part of the whole kit, but there is good news.
The connector has five tiny pins, and we only need the two outermost ones: 5V and ground.
The three in the middle are not connected to anything on this board, so do not panic if they are not perfect.

1. Put some flux on the pads, and place the connector. It sits just fine in its place, no need to fix it.
2. Solder the pins. Take very little solder; if you make a bridge, add flux and remove the excess with the wick.
3. Put the multimeter in the continuity mode, and touch the two pads labeled `GND` and `5V`. It must *not* beep. If it does, there is a short circuit, look for a bridge between the pins.
4. Only when everything is fine, solder the metal tabs of the shell, and be generous here. They hold the connector when you plug the cable, the tiny pins can not do it.

Do not be tempted to start with the shell.
Once it is soldered, the connector is very hard to remove, so if you discover an error in the pins, you are in trouble.

## Smoke test

It is time to check our work, before the board gets crowded.

**First, without power.**
Check once again that there is no short circuit between `GND` and `5V`, the shell might have changed something.

**Then plug the cable.**
I prefer a wall charger over a computer: if something is wrong, I would rather fry a charger than a USB port.
Measure the voltage between two pads of any chip, for example, the pins 24 (top right) and 12 (bottom left) of `U13`.
It must be close to 5 volts:

![](assembly/smd-2.jpg)

**Finally, test the LEDs.**
Take a 1K resistor from the kit.
Put one lead in the bottom left hole of `U12`, this is 5V, and touch with the other one the bottom holes of `R12`, `R13`, `R14` and `R15`, one after another:

![](assembly/smd-3.jpg)

All four LEDs must light up.
If one does not, it is either badly soldered or reversed, and now is the best moment to fix it.

!!! warning
    Never connect an LED to 5V directly, without a resistor. It will shine very brightly, but only once.

Unplug the cable before you continue, and never solder a board that is powered.

## Resistors

Now the easy part, through-hole components.
Resistors have no polarity, they can be soldered in any direction.
There are 27 of them, and here is which one goes where:

| Reference          | Value  | Quantity |
|:-------------------|:-------|:--------:|
| R1, R4, R9, R12-19 | 1K     | 11       |
| R2, R7, R8         | 100K   | 3        |
| R3, R20-27         | 10K    | 9        |
| R5                 | 3K3    | 1        |
| R6                 | 33K    | 1        |
| R10, R11           | 100R   | 2        |

The color bands are hard to read, so do not guess, measure every resistor with the multimeter.

To bend a lead, grab it with the tweezers **near the body** of the component, and bend the free part.
If you bend it right at the body, all the stress goes to the component, and it may crack.

Insert the resistor, flip the board, solder, cut the leads:

![](assembly/resistors.jpg)

A good joint is small, shiny, and looks like a volcano, not like a ball.
Heat the pad and the lead together, and bring the solder to them, not to the tip of the iron.

## Diodes

Take a deep breath: there are 128 of them, one for each bit of the program memory.
The technique is the same, and it is pretty art-therapeutic.

This time **the polarity matters**: the black band goes towards the **top** of the board.
There is a thick white line on the silkscreen at the same side.

![](assembly/diodes.jpg)

Do it in batches.
Insert 8 or 16 diodes, check that all the bands look up, flip the board, and solder.
Count every pad aloud while soldering; it is very easy to miss some otherwise.
It is nice to catch a rhythm, 1 to 2 seconds per pad is a good one.
A programmer will appreciate the total: 256 pads.

??? tip "Test the diodes before going further"
    It takes five minutes, and it can save you an evening.
    Put the multimeter in the diode test mode.
    In each group of eight, the band sides are all connected together.
    So, put the black probe on any of the *upper* pads, and touch the eight *lower* pads with the red one.
    Each time you must see about 0.6 V.
    If there is nothing, the diode is reversed or there is a bad joint.

    Do it now: later the switches will get in the way.

## IC sockets

The chips are not soldered directly, they go into sockets.
A socket has a notch on one side, it shows the orientation of the future chip.
Electrically the socket works in both directions, but do respect the silkscreen, you will thank yourself later.

!!! warning "The notches do not all look in the same direction"
    - `U13`: to the top;
    - `U2`: to the left;
    - all others: to the **bottom**.

![](assembly/ic-sockets.jpg)

Solder two opposite corners first, then check that the socket sits flat on the board.
If it does not, press it with a finger while reheating the corner (not the one you are touching!).
Then solder the rest of the pins.

## Switches, buttons and capacitors

![](assembly/switches.jpg)

- **Blue DIP switches**: `ON` is at the top, and the switch number 1 is on the left.
- **Red DIP switch**: it is mounted upside down, `ON` is at the bottom. It is not a mistake, look at the silkscreen.
- **Buttons and slide switches**: no polarity here, they simply fit in the holes.
- **Capacitors**: all three are 10uF, and **the polarity matters**. The longer lead is the plus, and the stripe on the body marks the minus. The plus is on the right for `C1`, and at the bottom for `C2` and `C3`; it is marked on the board.

As with the sockets, solder two corners of a switch first, and check that it is flat.
Do not heat the pins for too long, the plastic inside melts easily.

## Handling the chips

Up to now it was hard to break anything.
The chips are more delicate, so a few words before we take the first one.

!!! warning "Take off your Christmas pullover"
    Wool and synthetics on a dry winter day are a perfect generator of static electricity.
    A spark that you do not even feel can kill a chip.

    - Take the pullover off *before* you start, and not next to the board: this is precisely the moment when the sparks fly. A cotton T-shirt is the best choice.
    - Touch something metallic and grounded, like the bare metal of a radiator or of a water tap, before you take a chip. Do it again each time you come back to the table, especially if you walk on a carpet.
    - Leave the chips in their packaging until the very last moment.
    - Hold a chip by its plastic body, not by the legs.

    No need to be paranoid, these chips have some protection inside. But the precautions are free, and the spare chips are not.

- **Unplug the cable** each time you install or remove a chip.
- **Match the notches.** A reversed chip dies quickly.
- **The legs of a new chip are too wide** for the socket. Put the chip on its side on the table, and gently press to bend the whole row at once.
- **Check all the legs** before you push, it is easy to fold one under the chip.

## Second smoke test

Before installing all the chips, let us be sure that we will not fry them.

1. Without power, check again that there is no short circuit between `GND` and `5V`.
2. Plug the cable, and measure the voltage on **every** socket. If you look at a socket with the notch up, 5V is at the top right corner, and the ground is at the bottom left one.

Now unplug the cable, and install one chip only, `U2`.
It generates the clock and the reset signals, and we can test it alone.
Choose `1HZ` and `normal` with the slide switches, and plug the cable.
Put the black probe on `GND`, and the red one on the socket of `U3`, whose notch is at the bottom, so its pin 1 is at the bottom right:

- **Pin 2 is the clock.** The voltage must jump between 0 and 5 V, about once per second. This is the heartbeat of our computer!
- **Pin 1 is the reset.** It must be 5 V, and fall to 0 if you hold the `RST` button for a second or two.

## Chips

Unplug the cable, and install all the others:

| Reference      | Part    | Pins | Description                                         |
|:---------------|:--------|:----:|:----------------------------------------------------|
| U1             | 74HC74  | 14   | Dual D-Type Flip-flop                               |
| U2             | 74HC14  | 14   | Hex Schmitt Trigger Inverter                        |
| U3, U4, U5, U6 | 74HC161 | 16   | 4-bit Synchronous Binary Counter                    |
| U7, U8         | 74HC153 | 16   | Dual 4-Line to 1-Line Data Selector/Multiplexer     |
| U9             | 74HC283 | 16   | 4-Bit Binary Full Adder with Fast Carry             |
| U10            | 74HC32  | 14   | Quad 2-Input Positive OR Gate                       |
| U11            | 74HC10  | 14   | Three 3-Input Positive NAND Gate                    |
| U12            | 74HC540 | 20   | Octal Buffer and Line Driver with Tri-State Outputs |
| U13            | 74HC154 | 24   | 4-Line to 16-Line Decoder/Demultiplexer             |

![](assembly/ic.jpg)

Many chips look the same and fit in the wrong socket, so **read the markings**.
Do not worry about the letters around the number: `SN74HC161N` is a 74HC161.

## Hello world

Moment of truth, let us make our computer count!
Set the blue switches, here `1` means `ON`:

| Block | Switches 1 to 8 | Block | Switches 1 to 8 |
|:-----:|:---------------:|:-----:|:---------------:|
| 0     | `0000 1101`     | 8     | `0001 1101`     |
| 1     | `1000 1101`     | 9     | `1001 1101`     |
| 2     | `0100 1101`     | a     | `0101 1101`     |
| 3     | `1100 1101`     | b     | `1101 1101`     |
| 4     | `0010 1101`     | c     | `0011 1101`     |
| 5     | `1010 1101`     | d     | `1011 1101`     |
| 6     | `0110 1101`     | e     | `0111 1101`     |
| 7     | `1110 1101`     | f     | `1111 1101`     |

It looks tedious, but there is a pattern.
The switches 5, 6 and 8 are on **in every block**, and 7 is always off: it means "show the number on the LEDs".
The switches 1 to 4 are the number to show, and it is simply the number of the block.
Mind that the switch 1 is the lowest bit.

!!! tip "A tip from a programmer"
    Do not set the blocks one by one, it is slow and error-prone.
    Start with all the switches down, and go bit by bit:

    1. Set the switches 5, 6 and 8 up in all 16 blocks.
    2. Switch 4: 8 blocks down, 8 blocks up. These are the two lower rows.
    3. Switch 3: 4 down, 4 up, 4 down, 4 up. These are the second and the fourth rows.
    4. Switch 2: 2 down, 2 up, and so on. These are the two right columns.
    5. Switch 1: down, up, down, up... These are the second and the fourth columns.

    Congratulations, you have just counted in binary with your own fingers.

Choose `10HZ` and `normal` with the slide switches, plug the cable, and wait for a second:

<video src="../assembly/counter.mp4" autoplay loop muted playsinline></video>


The LEDs count in binary from 0 to 15, and start over.
Congratulations, you have just built a computer!

Choose `1HZ` if you want to follow the numbers.
You can also switch to `manual`, then the computer makes one step each time you press the `CLK` button.

This program is also a good final test, because it uses all 16 blocks.
If the counting stumbles, you know exactly which block to inspect.

Now let us see [how it works](computer.md).

??? question "It does not work!"
    - **No LED ever lights up.** Is the second slide switch on `normal`? Is there a clock signal on the pin 2 of `U3`?
    - **One number is wrong.** Check the switches of this block, then look for a missed pad or a reversed diode just above it.
    - **The same LED is wrong all the time.** The problem is not in the blocks, but in something they share: check the resistors R20-27, and the LED itself.
    - **The counting jumps to another number.** The switch 7 must be on somewhere, it turns "show" into "go to".
    - **Still nothing.** Compare the markings on the chips with the table, and look for a leg folded under a chip.
    - **A chip is hot.** Unplug immediately, it is probably reversed.

--8<-- "comments.html"


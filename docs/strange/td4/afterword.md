---
title: Afterword
---

# Afterword

The plan was to solder a tiny computer with my kid, and to show him the basics.
We did it, and it was a fun adventure for both of us.

Programming a computer in machine code is instructive: you see how everything works, down to the last bit.
But for many people it is also a barrier, and python syntax is much more accessible,
and this is why I made this compiler.

I admit, however, that the subroutines are overkill: I slipped, and then I could not stop.
It was so gratifying to me to be able to squeeze it into 16 bytes! What TD4 really lacks is memory.
There is nowhere to put an array, or a second return address, so our functions can not call each other.
If you want to see how it is done when there is enough memory, take a look at my [tinycompiler](../../tinycompiler/index.md).

And yet, I did not expect much from a machine with two variables, four LEDs and 16 bytes of memory.
I thought that we would blink the LEDs for a while, and that would be it.
Instead, it beats us at Nim, it can even play FizzBuzz, and there always seems to be one more trick to discover.
Here is the whole [FizzBuzz](https://en.wikipedia.org/wiki/Fizz_buzz), for example, this program compiles exactly to 16 bytes:

```python
def fizzbuzz():                     # left LEDs: fizz, right LEDs: buzz
    while True:
        A += 1
        if carry:                   # a multiple of 3
            A = 13
            B += 1
            if carry:               # and of 5 as well
                B = 11
                print(0b1111)
            else:
                print(0b1100)
        else:
            B += 1
            if carry:               # a multiple of 5
                B = 11
                print(0b0011)
            else:
                print(0b0000)
```

`A` counts to three, `B` counts to five, and they both do it by overflowing.

Not bad for a Christmas toy!

--8<-- "comments.html"

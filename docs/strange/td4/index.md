---
title: Home
---

# TD4, a complete computer

It all started innocently.
I bought a DIY kit to play with my 12-year-old kid during the Christmas week.
The plan was simple: we solder a tiny computer together, and he learns the basics of computer science along the way.

Well, one of us fell into the rabbit hole, and it was not the kid.

So, this page starts with the basics, just as planned: what a computer is made of, and how it executes a program.
But then things get out of hand, and I will show some crazy programming hacks for grown-ups.
Like, we will discover instructions that are missing from the documentation, and we will actually program this thing in python.
Yes, I wrote an actual optimizing python compiler for it, and despite the very limited abilities of TD4, I was even able to make subroutines work.
So fasten your seat belts!

Here is a teaser, a [game](optimizer.md) for two players: you and the computer.
There are 12 stones on the table, each of you takes one, two or three of them in turn, and the one who takes the last stone wins.

```python
def nim():
    while True:
        B = 12
        while True:
            print(B)            # show the pile
            while True:         # wait for your move
                A = input()
                A -= 1
                if carry:
                    break
            while True:         # wait until the switches are back to 0
                A = input()
                A -= 1
                if not carry:
                    break
            B -= 4              # your move and mine
            A = B
            A -= 1
            if not carry:       # the pile is empty: I win
                break
        print(15)

switches(compiler(nim))
```

And here is this very program, compiled and running on the real hardware:

<video src="optimizer/nim_web.mp4" poster="optimizer/nim.jpg" controls playsinline preload="none" width="100%"></video>

No, there is no python interpreter hidden on the board.
The whole thing compiles to 16 bytes, this is all the memory it has, and I entered them by hand, one switch at a time.

--8<-- "comments.html"


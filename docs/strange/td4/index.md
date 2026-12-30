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

Here is a teaser:

```python
def blink():
    while True:
        print(1)
        print(2)

switches(compiler(blink))
```

And here is this very program, compiled and running on the real hardware:

<video src="kit/blink.mp4" autoplay loop muted playsinline></video>

No, there is no python interpreter hidden on the board.
The whole thing compiles to three bytes, and I entered them by hand, one switch at a time.

--8<-- "comments.html"


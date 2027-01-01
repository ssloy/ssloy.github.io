---
title: Division
---

# Division

Division is the last of the four arithmetic operations, and it has a bad reputation.
In 1994, Intel [had to recall](https://en.wikipedia.org/wiki/Pentium_FDIV_bug) its Pentium processors, because they computed $4195835 / 3145727$ as $1.33374$ instead of $1.33382$.
It cost the company 475 million dollars.
Let us try to do better for less money.

As usual, I use 8-bit floating point in Python, and ignore special values (`NaN`, `Inf`) for now.

## Integer division is not enough

I want to divide $a$ by $b$:

$$
\frac{a}{b} = \frac{a_s \cdot a_m \cdot 2^{a_e - 4}}{b_s \cdot b_m \cdot 2^{b_e - 4}} = (a_s b_s) \cdot \frac{a_m}{b_m} \cdot 2^{(a_e - b_e + 4) - 4}.
$$

So, we need to multiply the signs, divide the mantissas and subtract the exponents.
The mantissas are integers, and integer division gives us the quotient $q$ and the remainder $r$:

$$
\begin{align}
q &:= \left\lfloor \frac{a_m}{b_m} \right\rfloor\\
r &:= a_m \bmod b_m
\end{align}
$$

Let us compute $1/5$:

$$
\begin{align}
a &= 1 = 16 \cdot 2^{0-4}\\
b &= 5 = 20 \cdot 2^{2-4}
\end{align}
$$

Here $q = 0$, i.e. one fifth is equal to zero. Not very impressive.
In fact, if both mantissas are in the $[16\dots 31]$ range, then $q$ can only be $0$ or $1$.
We need five bits, and we have one at best.
All the rest is hidden in the remainder:

$$
\frac{a_m}{b_m} = q + \frac{r}{b_m}.
$$

## Long division

We have already been through [column addition](print.md#column-addition) and [long multiplication](mul.md#back-to-primary-school), so you can guess what comes next.
This is how we learned to compute $22/7$ in primary school:

```
22 / 7 = 3   remainder 1
10 / 7 = 1   remainder 3
30 / 7 = 4   remainder 2
20 / 7 = 2   remainder 6
60 / 7 = 8   remainder 4
```

We multiply the remainder by $10$, divide it by $7$ again, and get one more digit of the answer: $3.1428\dots$
In base 2 it is even simpler: we multiply the remainder by $2$, and the next digit is either $0$ or $1$.

$$
q + \frac{r}{b_m} = \left(2q + \frac{2r}{b_m}\right) \cdot 2^{-1}.
$$

So, every step adds one bit to the quotient and decrements the exponent.
Let us get back to $1/5$. We start with the exponent $0 - 2 + 4 = 2$:

```
16 / 20 = 0   remainder 16   q =  0   exponent =  2
32 / 20 = 1   remainder 12   q =  1   exponent =  1
24 / 20 = 1   remainder  4   q =  3   exponent =  0
 8 / 20 = 0   remainder  8   q =  6   exponent = -1
16 / 20 = 0   remainder 16   q = 12   exponent = -2
32 / 20 = 1   remainder 12   q = 25   exponent = -3
```

Now we have our five bits, and the exact answer is

$$
\frac{1}{5} = \left(25 + \frac{12}{20}\right) \cdot 2^{-3-4}.
$$

## When do we stop?

Look at the remainders: $16, 12, 4, 8$, and then $16, 12$ again.
We are going in circles, this division never ends!
The product of two mantissas was too long, but at least it was finite.
A quotient can have infinitely many bits.

Fortunately, we do not need all of them.
To round the result correctly, we need five bits of the mantissa and three [GRS bits](add.md#guard-round-and-sticky-bits-correct-rounding).
The guard bit and the round bit are simply the next two bits of the quotient:

```
24 / 20 = 1   remainder  4   guard bit = 1
 8 / 20 = 0   remainder  8   round bit = 0
```

The sticky bit is more interesting: it must tell us if there is at least one nonzero bit among the **infinitely many** remaining ones.
It sounds scary, but we already know the answer.
If the remainder is zero, then the division is over, and there is nothing but zeros.
If it is not zero, then there is something else. Here the remainder is $8$, so the sticky bit is set.

The guard bit is set as well, therefore the fractional part is greater than $0.5$, and we round the mantissa up:

$$
\frac{1}{5} \approx 26 \cdot 2^{-3-4} = 0.203125.
$$

Here is the complete class with all four operations, division is in lines 89-110:

??? example "Division"
    ```py linenums="1" hl_lines="89-110"
    --8<-- "div/float8.py"
    ```

* Lines 90-93 compute the first digit of the quotient and the remainder. If we divide by zero, Python raises an exception here.
* Lines 95-99 are the long division. Usually it takes four or five iterations, but we stop earlier if the exponent reaches $-3$. In this case the result is a subnormal number.
* Lines 101-105 compute the GRS bits.
* Line 107 rounds the result, and lines 108-109 take care of the overflow.

Let us test it:

```python
from float8 import *

r = Float8.from_float(1) / \
    Float8.from_float(5)
t = Float8.from_float(1 / 5)
print(f'The quotient is {r.m}*2**({r.e}-4) = {float(r)}, expected {float(t)}')
```

```
The quotient is 26*2**(-3-4) = 0.203125, expected 0.203125
```

I have also checked all $256\cdot 254 = 65024$ possible quotients (there are two zeros we cannot divide by), just like we did [for multiplication](mul.md#correct-multiplication). There are no errors.

### Homework assignment #1

The fractional part of the mantissa is equal to $r/b_m$, so the remainder already knows everything we need for the rounding.
Get rid of the GRS bits, and compare $2r$ with $b_m$ instead. Does it pass the exhaustive test?

??? question "Spoiler alert"
    Yes, it does. If $2r > b_m$, we round the mantissa up, and if $2r = b_m$, then it is a tie.
    However, TinyFloat does not use this trick, and the next homework is about the reason why.

## Real floats

This time I have no bad news.
The remainder is always smaller than $b_m$, so everything fits into 32-bit integers, and the [C++ code](https://github.com/ssloy/tinyfloat/blob/011be705d8ee944d747a4878f5a62f258361177b/tinyfloat.cpp#L228-L270) follows the Python code almost line by line.
There are two differences.

First, the library cannot ignore the special values.
Zero divided by zero is `NaN`, and so is infinity divided by infinity.
Any other number divided by zero is infinity, and any finite number divided by infinity is zero.
Be careful with the order of the tests!
Infinity is stored with a zero mantissa, and it is very easy to mistake it for zero.
For this very reason, in an early version of TinyFloat $1/\infty$ was equal to $\infty$.

The second difference is for you to explain.

### Homework assignment #2

When the GRS bits are ready, the C++ code has a loop that halves the mantissa, just like in multiplication.
Why does `Float8` not need it? And why does the trick from the previous homework fail here?

??? question "Spoiler alert"
    In `Float8`, the exponent of the quotient is at least $-3-3+4 = -2$, so it is never too small.
    For real floats it can be as low as $-126-127+23 = -230$, and we have to deal with the underflow.

    When we halve the mantissa, its last bit goes to the fractional part. This is exactly what the GRS bits are made for.
    If we only have the remainder, then this bit must go to the remainder:

    $$
    \frac{1}{2} \left(q + \frac{r}{b_m}\right) = \left\lfloor\frac{q}{2}\right\rfloor + \frac{\left(r + (q \bmod 2)\cdot b_m\right) / 2}{b_m}.
    $$

    The new remainder is not always an integer. If we truncate it, a number just above the tie can be mistaken for the tie.
    An early version of TinyFloat did exactly this, and `0x1.888c06p-103 / 0x1.888c04p+47` was equal to zero instead of $2^{-149}$.
    This bug is really hard to catch: I ran almost $400$ million random divisions, and not a single one revealed it.

## Numerical errors

Division is the slowest of the four operations, so there is a popular trick to avoid it.
If we need to divide many numbers by the same $y$, we can compute $1/y$ once, and then multiply by it.
For example, this is how vectors are often normalized.

Is it the same thing? Let us divide a number by itself:

```python
from float8 import *

x = Float8.from_float(3.125)
y = Float8.from_float(1) / x
print(float(x / x), float(x * y))
```

```
1.0 0.96875
```

No, it is not. We have two roundings instead of one: $1/3.125 = 0.32$ is rounded to $0.3125$, and then $3.125 \cdot 0.3125 = 0.9765625$ is rounded to $0.96875$.
Real floats are not any better: $41 \cdot (1/41) \approx 0.99999994$.
If you take two random floats $x$ and $y$, then $x \cdot (1/y)$ differs from $x/y$ in $27\%$ of cases.

It is only a matter of the last bit, so most of the time nobody cares.
Nevertheless, compilers do not replace division with multiplication, unless you use the `-ffast-math` flag and give them permission to break the rules.
The only exception is when $y$ is a power of two: in this case $1/y$ is exact, and nothing is lost.

## Conclusion

Now we can add, subtract, multiply and divide, and every single result is the best possible one.
Each operation has its own difficulty:

* in addition, the exponents must be aligned,
* in multiplication, the product is twice as long as the mantissa,
* in division, the quotient can be infinitely long.

And yet, the last step is always the same: five bits of the mantissa (or 24 for real floats), three GRS bits, and one rounding.

By the way, TinyFloat computes $4195835/3145727$ as $1.33382$, and it was much cheaper than 475 million dollars.


--8<-- "comments.html"

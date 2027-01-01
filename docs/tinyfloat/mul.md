---
title: Multiplication
---

# Multiplication

Let us continue discussing the most unoptimized 32-bit software floating-point library [TinyFloat](https://github.com/ssloy/tinyfloat).
In the [previous chapter](add.md) we added two floating-point numbers, and it was surprisingly painful: align the exponents, add the mantissas, normalize, round.

I have good news and bad news.
The good news is that multiplication is simpler: there is nothing to align.
The bad news is that the product of two mantissas is twice as long as the mantissas themselves, and it does not fit into a 32-bit integer.

Just as before, I use 8-bit floating point in Python, and ignore special values (`NaN`, `Inf`).
We will deal with the bad news at the end of the chapter, when we get to the real 32-bit floats.

## Naïve multiplication

I want to multiply two numbers $a$ and $b$, represented by their signs $a_s, b_s$, integer mantissas $a_m, b_m$ and exponents $a_e, b_e$:

$$
\begin{align}
a &= a_s \cdot a_m \cdot 2^{a_e - 4}\\
b &= b_s \cdot b_m \cdot 2^{b_e - 4}
\end{align}
$$

All we need to do is to regroup the factors:

$$
a \cdot b = (a_s b_s) \cdot (a_m b_m) \cdot 2^{(a_e + b_e - 4) - 4}.
$$

And that is it: multiply the signs, multiply the mantissas, add the exponents.
No need to swap the operands, no need to treat different signs separately.

Where does the extra $-4$ in the exponent come from?
Recall that the mantissa is a [Q1.4 fixed-point number](print.md#column-addition), it has 4 bits after the binary point.
The product of two such numbers has 8 bits after the point, while `Float8` expects only 4.

Here is a naïve implementation (lines 30-40):

??? example "Naïve multiplication implementation"
    ```py linenums="1" hl_lines="30-40"
    --8<-- "mul/float8a.py"
    ```

Let us consider an example of $a=2.5$ and $b=3$.
In this case, $a_e = b_e = 1$, $a_m = 20$ and $b_m = 24$:

$$
\begin{align}
a &= 2.5 = 20 \cdot 2^{1-4}\\
b &= 3 = 24 \cdot 2^{1-4}
\end{align}
$$

Then the product can be represented by the exponent $1+1-4 = -2$ and the mantissa $20\cdot 24 = 480$:

$$
a\cdot b = 480 \cdot 2^{-2-4} = 7.5.
$$

The result is correct, but the mantissa must fit into the $[0\dots 31]$ range, and $480$ is way too big.
We already know what to do, it is the good old normalization (lines 35-37): halve the mantissa and increment the exponent until the mantissa fits.

$$
480 \cdot 2^{-2-4} = 240 \cdot 2^{-1-4} = 120 \cdot 2^{0-4} = 60 \cdot 2^{1-4} = 30 \cdot 2^{2-4}.
$$

For the addition, one iteration was always enough.
Here it is not the case: if both $a_m$ and $b_m$ are in the $[16\dots 31]$ range, then their product lies between $16^2 = 256$ and $31^2=961$, so we need to halve it four or five times.

As for the overflow, nothing changes with respect to the previous chapter: we have no infinities here, so if the result is too large, it is replaced by the maximum representable value $15.5$ (line 39).

Let us test our implementation:

```python
from float8 import *

r = Float8.from_float(2.5) * \
    Float8.from_float(3)
t = Float8.from_float(2.5 * 3)
print(f'The product is {r.m}*2**({r.e}-4) = {float(r)}, expected {float(t)}')
```

So far, so good:

```
The product is 30*2**(2-4) = 7.5, expected 7.5
```

As you may have guessed, there is a catch. In fact, there are two of them.

### Catch #1: rounding

In the previous chapter I needed $2.875^2$ to illustrate the [catastrophic cancellation](add.md#catastrophic-cancellation).
We had no multiplication back then, so I cheated and computed it with native Python floats.
Let us do it honestly:

```python
from float8 import *

r = Float8.from_float(2.875) * \
    Float8.from_float(2.875)
t = Float8.from_float(2.875 * 2.875)
print(f'The product is {r.m}*2**({r.e}-4) = {float(r)}, expected {float(t)}')
```

Oops:

```
The product is 16*2**(3-4) = 8.0, expected 8.5
```

The mantissa of $2.875$ is $23$, and $23\cdot 23 = 529$. We halve it five times:

$$
529 \cdot 2^{-2-4} = \frac{529}{2^5} \cdot 2^{3-4} = 16.53125 \cdot 2^{3-4}.
$$

Our naïve implementation truncates $16.53125$ to $16$, whereas it ought to be rounded to $17$.
We had the same problem with the addition, but there the normalization could lose one bit at most.
Here we throw away four or five bits, and we do it for (almost) every product.

### Catch #2: underflow

Now let us multiply two small numbers, $0.125$ and $0.34375$:

```python
from float8 import *

r = Float8.from_float(0.125) * \
    Float8.from_float(0.34375)
t = Float8.from_float(0.125 * 0.34375)
print(f'The product is {r.m}*2**({r.e}-4) = {float(r)}, expected {float(t)}')
```

```
The product is 22*2**(-5-4) = 0.04296875, expected 0.046875
```

Wait, what? It is easy to check that $0.125 \cdot 0.34375$ is **exactly** $0.04296875$.
Our naïve code is right, and the ground truth is wrong?

Look at the exponent: $-5$ does not belong to the $[-3\dots 3]$ range.
This number simply does not exist in `Float8`, there is no way to store it in 8 bits.
The closest number that does exist is $0.046875$.

The addition never had this problem.
All `Float8` numbers are multiples of the smallest subnormal number $\frac{1}{128}$, therefore their sums and differences are multiples of $\frac{1}{128}$ as well.
The product of two multiples of $\frac{1}{128}$, however, is a multiple of $\frac{1}{16384}$, and this grid is way too fine for us.

## Correct multiplication

Both problems have the same cure: we continue to halve the mantissa and to increment the exponent, but this time we do not lose the bits that go off the mantissa.
We already have the tool for that, the [guard, round and sticky bits](add.md#guard-round-and-sticky-bits-correct-rounding).

The rounding is exactly the same as in the addition, so I have moved it to a separate function `round_grs()`.
Here is the complete class with all three operations, the multiplication is in lines 73-87:

??? example "Correct multiplication"
    ```py linenums="1" hl_lines="30-42 73-87"
    --8<-- "mul/float8b.py"
    ```

* As before, I reserve three extra bits of precision (line 76).
* The first loop (lines 78-80) normalizes the mantissa. Nothing new here, just do not forget that the LSB is sticky.
* The second loop (lines 82-84) is the cure for the underflow: if the exponent is still too small, we continue to halve the mantissa until the exponent is back in the range.
  The mantissa may drop below $16$, and it means that the result is a subnormal number.
* Finally, we round the result (line 86).

Let us check by hand both problematic examples. We start with $2.875^2$.
The product of the mantissas is $529 = 1000010001_2$.
The five upper bits form the mantissa, and the five lower bits are squeezed into three GRS bits:

```
529 =  1 0 0 0 0   1   0   0 0 1
       mantissa    g   r   s = 0 or 0 or 1
```

The mantissa is equal to $16$.
Since both the guard bit and the sticky bit are set, the fractional part is greater than $0.5$, and we round the mantissa up:

$$
2.875^2 = 16.53125 \cdot 2^{3-4} \approx 17\cdot 2^{3-4} = 8.5.
$$

Note how important the stickiness is.
If we simply dropped the two last bits of $529$, then we would have $g=1$, $r=0$, $s=0$.
It looks like a tie, and the tie is rounded to even, i.e. down to $16$.
We would be back to the wrong answer!

The second example is $0.125 \cdot 0.34375$:

$$
\begin{align}
a &= 0.125 = 16\cdot 2^{-3-4}\\
b &= 0.34375 = 22\cdot 2^{-2-4}\\
a\cdot b &= 352 \cdot 2^{-9-4}
\end{align}
$$

The smallest exponent we can store is $-3$, therefore we need to halve the mantissa six times:

$$
352 \cdot 2^{-9-4} = \frac{352}{2^6} \cdot 2^{-3-4} = 5.5 \cdot 2^{-3-4} \approx 6 \cdot 2^{-3-4} = 0.046875.
$$

This time it is a real tie, and $5.5$ is rounded to the even number $6$.
This behaviour is called **gradual underflow**: the closer we are to zero, the fewer significant bits we have, and the tiniest products vanish completely.

??? tip "Fun fact"
    In floating point, `x*y == 0` does not mean that `x` or `y` is zero, try to multiply $\frac{1}{128}$ by itself.
    On the other hand, `x-y == 0` does mean that `x == y`. This is precisely what the subnormal numbers are good for:
    without them, the difference of two close numbers could be too small to be represented.

The beauty of 8-bit numbers is that there are only $256 \cdot 256 = 65536$ possible products, so we can afford to check them **all**:

```python
from float8 import *

errors = 0
for i in range(256):
    for j in range(256):
        a, b = Float8.from_uint8(i), Float8.from_uint8(j)
        t = Float8.from_float(float(a) * float(b))
        errors += float(a*b) != float(t)
print(errors, 'errors')
```

Be patient, it takes a few seconds:

```
0 errors
```

Just for reference, the naïve implementation fails $25652$ times.

### Homework assignment #1

In the previous chapter, we needed three extra bits to round a sum correctly.
For the multiplication, two bits are enough: guard and sticky.
Modify the code, run the exhaustive test again, and explain why it works.

??? question "Spoiler alert"
    The addition needs the third bit because the normalization can shift the mantissa *left*: the guard bit becomes a part of the mantissa, and the round bit takes its place.
    Our multiplication shifts the mantissa only to the right, so the guard bit stays where it is.
    It tells us whether the fractional part is at least $0.5$, and the sticky bit tells us whether there is anything else.
    I keep all three bits only to share `round_grs()` with the addition.

## 24-bit mantissas and 32-bit integers

It is time for the bad news.
Python integers are unlimited, so I wrote `self.m * other.m` without a second thought.
A real `float` has a 24-bit mantissa, therefore the product of two mantissas has up to 48 bits.
If we multiply two `uint32_t` variables in C++, the compiler will not even complain.
It will silently drop the 16 upper bits of the product, i.e. the most important ones.

??? question "Why not `uint64_t`?"
    Any sane person would use it here.
    However, the goal of TinyFloat is to be portable to the platforms that have nothing but 32-bit integers, and [my own compiler](../tinycompiler/index.md) is one of them.

### Back to primary school

We have already used the [column addition](print.md#column-addition) to print floats.
Let us continue with the primary school program, the next topic is the long multiplication.
Say, I want to multiply $47$ by $86$:

```
        4 7
      × 8 6
      -----
        4 2     7 * 6
      2 4       4 * 6
      5 6       7 * 8
    3 2         4 * 8
    -------
    4 0 4 2
```

Here I only multiply one-digit numbers, and their products have two digits at most.
Then I put them into the right columns and sum everything up.

Now, imagine that I do not have enough room to store $4042$ in one variable.
Instead, I want to have two variables: the upper half $40$ and the lower half $42$.
To do so, let us cut all the partial products along the same vertical line between the second and the third column: $24$ is split into $2$ and $4$, and $56$ is split into $5$ and $6$.
Everything to the right of the line goes to the lower half, everything to the left goes to the upper half:

$$
\begin{align}
\text{lower half:}\quad & 42 + (4 + 6)\cdot 10 = 142\\
\text{upper half:}\quad & 32 + 2 + 5 = 39
\end{align}
$$

The lower half must have two digits, but it has three. No problem, we keep $42$ and carry $1$ to the upper half.
It gives us $40$ and $42$, as it should.

### Digits in base 4096

TinyFloat does exactly the same thing, only the digits are a bit larger.
We can see a 24-bit mantissa as a number with two digits in base $2^{12} = 4096$.
Let us denote by $h(n)$ and $l(n)$ the upper and the lower digit of a number $n$:

$$
\begin{align}
h(n) &:= \left\lfloor\frac{n}{2^{12}}\right\rfloor \\
l(n) &:= n \bmod 2^{12}
\end{align}
$$

Then our mantissas can be written as

$$
\begin{align}
a_m &=  h(a_m)\cdot 2^{12} + l(a_m) \\
b_m &=  h(b_m)\cdot 2^{12} + l(b_m)
\end{align}
$$

We need four partial products:

$$
\begin{align}
\mathtt{lolo} &:= l(a_m)\cdot l(b_m) \\
\mathtt{hilo} &:= h(a_m)\cdot l(b_m) \\
\mathtt{lohi} &:= l(a_m)\cdot h(b_m) \\
\mathtt{hihi} &:= h(a_m)\cdot h(b_m)
\end{align}
$$

Each of them is a product of two 12-bit numbers, so it has at most 24 bits.
Let us expand the product of the mantissas, and then cut `hilo` and `lohi` in halves, just like we did with $24$ and $56$:

$$
\begin{align}
a_m b_m &= \mathtt{hihi}\cdot 2^{24} + (\mathtt{hilo} + \mathtt{lohi})\cdot 2^{12} + \mathtt{lolo} \\
&= \underbrace{\Big( \mathtt{hihi} + h(\mathtt{hilo}) + h(\mathtt{lohi}) \Big)}_{\text{upper half}} \cdot\, 2^{24} +
\underbrace{\mathtt{lolo} + \Big( l(\mathtt{hilo}) + l(\mathtt{lohi})\Big)\cdot 2^{12}}_{\text{lower half}}
\end{align}
$$

It is easier to see it in a picture, compare it with $47\cdot 86$.
In the code, the upper and the lower halves are called `mantissa` and `mantissa_low`:

![Long multiplication in base 4096: the partial products are cut into the upper and the lower halves of the result](mul/long-multiplication.svg)

You can find the C++ code of the multiplication in the [TinyFloat repository](https://github.com/ssloy/tinyfloat/blob/main/tinyfloat.cpp#L178).

### Homework assignment #2

Compare the C++ code with our `__mul__()`. Two details may look surprising:

* the exponent is computed as `a.exponent + b.exponent + 1`,
* and there is a loop that **doubles** the mantissa, while in Python we only halve it.

Where do they come from?

??? question "Spoiler alert"
    In both cases, the reason is that we keep only the upper half of the product, i.e. we halve the mantissa 24 times at once.
    A real `float` has 23 bits after the binary point, so the exponent of the full product is $a_e+b_e-23$, and 24 halvings turn it into $a_e+b_e-23+24 = a_e+b_e+1$.
    However, 24 halvings can be one too many: $2^{23}\cdot 2^{23} = 2^{46}$, and its upper half $2^{22}$ has only 23 bits.
    The loop makes a step back and recovers the missing bit from `mantissa_low`. Subnormal numbers may require more than one step.

## Numerical errors

### Subtract first, multiply later

In the previous chapter I claimed that $(a+b)(a-b)$ is a better way to compute $a^2-b^2$.
At last we have all the operations to check it in `Float8`:

```python
from float8 import *

a = Float8.from_float(2.875)
b = Float8.from_float(2.75)
print('a*a - b*b:\t',   float(a*a - b*b))
print('(a+b)*(a-b):\t', float((a+b) * (a-b)))
print('True value:\t',  2.875**2 - 2.75**2)
```

```
a*a - b*b:       1.0
(a+b)*(a-b):     0.6875
True value:      0.703125
```

Why is the second formula so much better?
It turns out that multiplication, unlike subtraction, does not blow up errors.
Suppose that instead of $a$ and $b$ we have slightly wrong values $a(1+\varepsilon_a)$ and $b(1+\varepsilon_b)$, where $\varepsilon_a$ and $\varepsilon_b$ are small relative errors. Then

$$
a(1+\varepsilon_a) \cdot b(1+\varepsilon_b) \approx a b\cdot (1 + \varepsilon_a + \varepsilon_b).
$$

The relative errors simply add up.
The rounding of the product adds its own error, but it is at most $\frac{1}{32}\approx 3\%$ for `Float8`, and $2^{-24}\approx 6\cdot 10^{-8}$ for a real `float` (as long as the result is normal).

In the first formula, we round the squares, and then the subtraction blows up these small errors.
In the second formula, we subtract the numbers while they are still exact.
The sum $a+b=5.625$ is rounded to $5.5$, which is a $2\%$ error, and it is still a $2\%$ error after the multiplication.

### Mind the range

The real danger is elsewhere. We add up the exponents, so it is very easy to get out of the range of representable numbers.
Let us multiply $8$, $8$ and $0.125$ in two different ways:

```python
from float8 import *

a = Float8.from_float(8)
b = Float8.from_float(0.125)
print(float((a*a)*b), float(a*(a*b)))
```

```
1.9375 8.0
```

The true answer is $8$.
In the first case, however, the intermediate result $64$ is too large for `Float8`, and it is replaced by the maximum representable value $15.5$.
With real floats it would be infinity.
So, the floating-point multiplication is commutative, but it is not associative.

It is not only a problem of toy numbers.
Let us say that we want to compute the length of a vector $\sqrt{x^2 + y^2}$ for $x = y = 10^{20}$.
The length is a perfectly ordinary `float`, but $x^2 = 10^{40}$ is not: the largest `float` is about $3.4\cdot 10^{38}$.
This is why the standard C library has the `hypot()` function, which takes care of the intermediate results.

## Conclusion

Conceptually, floating-point multiplication is very simple: multiply the signs, multiply the mantissas, add the exponents.
All the difficulties come from the fact that the result does not fit:

* the product is twice as long as a mantissa, so almost every multiplication needs rounding,
* it does not even fit into a 32-bit integer, so we compute it in two halves,
* and the exponent can get out of the range on both sides.

The rest we got for free from the previous chapter.

Next time we will talk about division.
A product is twice as long as its operands, but a quotient can be infinitely long, so we will have to decide when to stop.
Stay tuned!


--8<-- "comments.html"

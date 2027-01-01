class Float8:
    def __init__(self, s, e, m):
        self.s, self.e, self.m = s, e, m

    @classmethod
    def from_uint8(cls, uint8):
        s = 1 if uint8<128 else -1
        e = (uint8 % 128) // 16 - 4
        m = (uint8 % 128) %  16
        if e == -4:
            e += 1  # if subnormal, increment the exponent, the hidden bit = 0
        else:
            m += 16 # if normal, recover the hidden bit = 1
        return cls(s, e, m)

    def __float__(self):
        return self.s * self.m * 2**(self.e-4)

    @classmethod
    def from_float(cls, f):
        dist = [ abs(float(Float8.from_uint8(i)) - abs(f)) for i in range(128) ] # distance from |f| to all non-negative Float8
        i = min(range(128), key=lambda j : dist[j])                              # take the (first) closest
        if i < 127 and dist[i] == dist[i+1]:                                     # if tie
            i += i % 2                                                           # round to even
        return Float8.from_uint8(i + (0 if f>=0 else 128))                       # do not forget to recover the sign

    def copy(self):
        return Float8(**self.__dict__)

    def round_grs(self):                         # get rid of three extra bits of the mantissa
        g = (self.m // 4) % 2                    # guard bit
        r = (self.m // 2) % 2                    # round bit
        s =  self.m % 2                          # sticky bit
        self.m //= 8

        if g and (r or s or self.m % 2):         # round-to-nearest, even-on-ties
            self.m += 1
            if self.m == 32 and self.e < 3:      # renormalize if necessary
                self.m //= 2
                self.e += 1

        self.m = min(self.m, 31)                 # handle overflows (we have no infinities here)

    def __add__(self, other):
        a, b = self.copy(), other.copy()
        if a.e < b.e:
            a, b = b, a

        a.m *= 8                                 # reserve place for GRS bits
        b.m *= 8
        while a.e > b.e:                         # align exponents
            b.m = (b.m // 2) | (b.m % 2)         # LSB is sticky
            b.e += 1

        sum = Float8(a.s if a.m >= b.m else b.s, # sign
                     a.e,                        # exponent
                     abs(a.s*a.m + b.s*b.m))     # mantissa

        while sum.m < 16*8 and sum.e > -3:       # normalize the result
            sum.m *= 2
            sum.e -= 1

        while sum.m >= 32*8 and sum.e < 3:       # can't be more than one iteration
            sum.m = (sum.m // 2) | (sum.m % 2)   # do not forget the sticky bit
            sum.e += 1

        sum.round_grs()
        return sum

    def __sub__(self, other):
        return self + Float8(-other.s, other.e, other.m)

    def __mul__(self, other):
        prod = Float8(self.s * other.s,           # sign
                      self.e + other.e - 4,       # exponent
                      self.m * other.m * 8)       # mantissa, reserve place for GRS bits

        while prod.m >= 32*8 and prod.e < 3:      # normalize the result
            prod.m = (prod.m // 2) | (prod.m % 2) # LSB is sticky
            prod.e += 1

        while prod.e < -3:                        # the exponent is too small, the result is subnormal
            prod.m = (prod.m // 2) | (prod.m % 2)
            prod.e += 1

        prod.round_grs()
        return prod

    def __truediv__(self, other):
        quot = Float8(self.s * other.s,           # sign
                      self.e - other.e + 4,       # exponent
                      self.m // other.m)          # mantissa, the integer part of the quotient
        rem = self.m % other.m                    # remainder

        while quot.m < 16 and quot.e > -3:        # long division, one bit per iteration
            rem *= 2
            quot.m = quot.m * 2 + rem // other.m
            rem = rem % other.m
            quot.e -= 1

        for _ in range(2):                        # two more bits: guard and round
            rem *= 2
            quot.m = quot.m * 2 + rem // other.m
            rem = rem % other.m
        quot.m = quot.m * 2 + (rem > 0)           # sticky bit: is there anything left?

        quot.round_grs()
        if quot.e > 3:                            # handle overflows (we have no infinities here)
            quot.e, quot.m = 3, 31
        return quot

import time


class LCG:
    """Linear congruential generator: our own pseudo-random numbers.

        x(n+1) = (a * x(n) + c) mod m

    The constants are the ones from the book "Numerical Recipes".
    """

    A = 1664525
    C = 1013904223
    M = 2**32

    def __init__(self, seed=None):
        if seed is None:
            seed = int(time.time() * 1000)  # a different game every time
        self.state = seed % self.M

    def next(self):
        """Returns the next number of the sequence, between 0 and M - 1."""
        self.state = (self.A * self.state + self.C) % self.M
        return self.state

    def below(self, n):
        """A number between 0 and n - 1.

        The high bits are used because the low bits of an LCG with
        M = 2^32 repeat very quickly (the lowest bit just alternates 0, 1).
        """
        return (self.next() >> 16) % n

    def choice(self, items):
        """A pseudo-random element of a non-empty list."""
        return items[self.below(len(items))]

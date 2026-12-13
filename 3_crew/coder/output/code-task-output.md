## Code
```python
from decimal import Decimal, getcontext


def calculate_pi_like_series(terms: int = 1_000_000) -> Decimal:
    """Calculate 4 * (1 - 1/3 + 1/5 - 1/7 + ...) for the given number of terms."""
    getcontext().prec = 30

    total = Decimal(0)
    for n in range(terms):
        denominator = 2 * n + 1
        term = Decimal(1) / Decimal(denominator)
        if n % 2 == 0:
            total += term
        else:
            total -= term

    return total * 4


if __name__ == "__main__":
    result = calculate_pi_like_series(1_000_000)
    print(result)
```

## Execution result
```text
3.14159165358979323871264338227
```

## Summary
I wrote a Python program that uses the `decimal` module for higher precision, computes the first 1,000,000 terms of the Leibniz series `1 - 1/3 + 1/5 - 1/7 + ...`, multiplies the result by 4, and prints the final value. I then ran the script in the sandbox to confirm it worked and captured the output.
def calculate_pi_series(terms: int = 1_000_000) -> float:
    """Calculate 4 times the Leibniz series using the first `terms` terms."""
    total = 0.0
    sign = 1.0

    for n in range(terms):
        denominator = 2 * n + 1
        total += sign / denominator
        sign = -sign

    return 4 * total


if __name__ == "__main__":
    result = calculate_pi_series(1_000_000)
    print(result)

import time


def fibonacci(n: int) -> int:
    """Naive implementation of the Fibonacci series."""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


def fibonacci_table(n: int) -> int:
    """Implementation of the Fibonacci series storing intermediate results in dynamic programming table."""
    if n <= 1:
        return n
    # Create dynamic programming table, mapping each state to the solution of its subproblem.
    # In this case, it maps the index n to the n-th element in the fibonacci sequence
    table = [0] * (n + 1)
    table[1] = 1
    for i in range(2, n + 1):
        table[i] = table[i - 1] + table[i - 2]
    return table[n]


def main():
    n = 25

    start = time.time()
    result = fibonacci(n)
    end = time.time()
    print(f"fibonacci({n}) = {result}, runtime = {end - start:.6f} second(s)")

    start = time.time()
    result = fibonacci_table(n)
    end = time.time()
    print(f"fibonacci_table({n}) = {result}, runtime = {end - start:.6f} second(s)")


if __name__ == '__main__':
    main()

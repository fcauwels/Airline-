# Fibonacci Series Example

The Fibonacci series is a sequence of integers such that a given element of the series is the sum of the previous two elements.
The first two elements are 0 and 1.
The following elements are 0 + 1 = 2, 2 + 1 = 3 and so forth.

Computing the $n$-th element of the Fibonacci series $F$ can easily be solved using a dynamic programming technique.
First, we define the initial or base case.

$$F(0) = 0, F(1) = 1$$

The following elements can be defined by the recursion:

$$F(n) = F(n - 1) + F(n - 2), \quad n \ge 2$$

Essentially, solving the problem for $F(n)$ requires solving the subproblems for $F(n-1)$ and $F(n-2)$.

The function `fibonacci` in [main.py](main.py) computes the n-th element in the Fibonacci series using this naive approach.
It illustrates dynamic programming as a method to solve problems by dividing it in subproblems and leveraging their hierarchic structure.
It starts from the end $F(n)$ and expands the subproblem tree until it encounters the start $F(1)$.

However, a notable inefficiency with strategy is that it requires computing the value for an intermediate $F(i)$ many times.
For example, for $n = 5$, the following function calls will occur:
```
fibonacci(5)
fibonacci(4), fibonacci(3)
fibonacci(3), fibonacci(2), fibonacci(2), fibonacci(1)
fibonacci(2), fibonacci(1), fibonacci(1)
fibonacci(1)
```

As you can see, there are redundant calls of `fibonacci` with the same argument, which result in unnecessary repeated calculations.
Instead of 4 function calls there is a total of 11!

A common technique employed in such problems is to compute the solution of a subproblem once and store it, such that every subsequent time this value is needed it is simply retrieved instead of recomputed.
This is known as **memoisation**.

In the context of dynamic programming, it is common to define a dynamic programming table, which associates a state (in this case $n$) with the corresponding solution of its subproblem.
The `fibonacci_table` function shows this idea by storing the computation of each $F(n)$ and using the table at each iteration to compute the next value in the sequence.
Contrastingly with the first approach, this one effectively starts at $F(0)$ and builds its way up to $F(n)$.
Nevertheless, it is still considered a dynamic programming approach.

The `main` function compares the runtime of both functions and shows that for even relatively small $n$ the second approach using memoisation is substantially faster.

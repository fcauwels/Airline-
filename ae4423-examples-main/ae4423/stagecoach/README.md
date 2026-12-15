# Stagecoach Example

This is a code implementation of the Stagecoach Problem presented during Lecture 7.

A traveller starting at a given point has to reach a destination.
At each stage, they are given a choice of which territory to travel through.
The starting and ending points as well as the territories that can be visited on the way are called Stations.
The connections between stations are defined by arcs with an associated cost.
The objective is to determine the minimum cost and corresponding optimal path from start to end stations, given by the sequence of decisions of next stations at each given stage.

The example network is as follows:

![stagecoach-network.png](stagecoach-network.png)

Following a similar approach to the [Fibonacci sequence example](/ae4423/fibonacci/README.md) we start by defining a base case:

$$C^*(\text{end}) = 0$$

The recursion specifying the optimal total cost of reaching the end station from any starting station is given by:
$$C^*(s) = \min C(s, a), a \in S_s = C(s, a^*)$$
, where $D_s$ denotes the subset of arcs which start in station $s$. Additionally,
$$C(s, a) = W_{n} + C(s, a^*)$$

The structure of the network ensures that stations can only have arcs leading to arcs at a later stage.
Therefore, starting from the last stage (end station) and working backwards until the first stage (start station),
processing one stage at a time, ensures that at any given problem, the subproblems it relies on have already been solved in a previous iteration.

The dynamic programming table associates a subproblem with its solution.
In this case, each entry of this table associates a station with
1. the optimal total cost to reach the end station;
2. the next station in the optimal path to the end station.

The table is initialised with an infinite cost for all rows, except that of the end station.
Naturally, the cost of reaching the end station while starting at this station is 0.

## References

[1] Hillier, Frederick S. Introduction to operations research. McGrawHill, 2005. [URL](https://www.academia.edu/download/50899729/695494b434b3711f396bc5f0d3c0a54e-original.pdf).
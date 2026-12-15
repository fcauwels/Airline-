# Multi-Commodity Flow Example

## Mathematical model

### Indices and Sets
- $k \in K$ - set of commodities
- $n \in N$ - set of graph nodes
- $n \in O_k$ - subset of nodes that are an origin (producers) of commodity $k$.  
- $n \in D_k$ - subset of nodes that are a destination (consumers) of commodity $k$.
- $e \in E$ - set of graph edges (arcs)
- $e \in S_n$ - subset of edges starting in node $n$ (outgoing)
- $e \in E_n$ - subset of edges ending in node $n$ (ingoing)

### Decision variables
- $x_{k,e}$ - direct flow of commodity $k$ in edge $e$

### Parameters
- $\text{Cost}_e$ - Cost of flow across edge $e$
- $\text{Capacity}_{e}$ - Total capacity of edge $e$
- $\text{Demand}_{k, n}$ - Demand of commodity $k$ at node $n$

### Objective
- Minimise cost of flow across edges in the graph.
$$\min C = \sum \limits_{k \in K} \sum \limits_{e \in E} x_{k, e} \times \text{Cost}_{e} \tag{O.1}$$

### Constraints
- Balance constraint: for any commodity $k$, the outgoing flow minus the incoming flow in any node $n$ must be equal to
(1) the demand in that node, if the node $n$ is an origin node for commodity $k$,
(2) minus the demand in that node, if the node $n$ is a destination node for commodity $k$ or
(3) zero (0) otherwise. See (C.1).
- Capacity constraint: the flow of a commodity across any edge cannot exceed the respective capacity. See (C.2)

$$
\sum \limits_{e \in S_n} x_{k,e} - \sum \limits_{e \in E_n} x_{k,e} =
\begin{cases}
\text{Demand}_{k,n} &,n \in O_k\\
-\text{Demand}_{k,n} &,n \in D_k\\
0 &,\text{otherwise}
\end{cases},
\quad \forall k \in K, n \in N
\tag{C.1}
$$

$$
\sum \limits_{k \in K} x_{k,e} \leq \text{Capacity}_{e}, \quad \forall e \in E
\tag{C.2}
$$

## Code

The definition of the model is written in [mcf_optimizer.py](mcf_optimizer.py).
The `__init__` method takes information about the graph and commodities.
It creates the Gurobi model, which is split into several functions for clarity.
Once finished, it outputs an `.lp` Gurobi model file, which can be inspected to ensure the model is correct.
Nevertheless, simple automatic checks, like checking the number of decision variables or constraints may allow you to spot problems in the model implementation early on.

A few implementation notes:
- Instead of indexing the decision variables $x$ (`flow`) by its edges, we use the edge's start and end nodes.
- We specify the edge costs as objective function coefficients upon adding of the decision variables to the model.
This means we no longer have to add an objective explicitly.
This only possible because this specific objective function is rather simple. 
- We assume each commodity $k$ has a single origin and single destination nodes, resulting in the subsets $O_k$ and $D_k$ having only one element each.  

Auxiliar classes are created to store information about edges and nodes.
A simple `Graph` class allows us to quickly retrieve the ingoing and outgoing edges for any given node.
The main script [main.py](main.py) can be used to run the full example.

Reading the input data is shown in [read_input.py](read_input.py), either using `openpyxl` directly or indirectly via `pandas`.
Simple tests for these functions are written in [test_read_input.py](/tests/mcf/test_read_input.py).
Ensuring the input data is read correctly will likely save you some time while debugging your Gurobi models.
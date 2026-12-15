# Product Example

This example shows how to implement and solve a small mixed-integer linear program with Gurobi.

A factory has to decide how many units of different products should be produced.
Each product has an associated profit and resource requirements.
The objective is to maximize the total profit across products while respecting resource constraints.

## Mathematical model

### Indices and Sets
- $p \in P$ - set of products

### Decision variables
- $x_p$ - number of units of product $p$ to be produced

### Parameters
- $\text{Profit}_p$ - Profit associated with a unit of product $p$
- $\text{A}$ - Total amount of available units of resource A
- $\text{B}$ - Total amount of available units of resource B
- $\text{A}_p$ - Units of resource A required to produce an instance of product $p$
- $\text{B}_p$ - Units of resource B required to produce an instance of product $p$


### Objective
- Maximise the profit = revenue - cost across products.
$$\max P = \sum \limits_{p \in P} x_p \times \text{Profit}_p$$

### Constraints
- Resource constraints: The production requirements cannot exceed the available resources. See C.A and C.B respectively for resources A and B.  

$$
\sum \limits_p x_p \times A_p \leq A
\tag{C.A}
$$

$$
\sum \limits_p x_p \times B_p \leq B
\tag{C.B}
$$

## Code

The definition of the model is written in [product_optimizer.py](product_optimizer.py).
An equivalent minimal, single-file version is specified in [minimal.py](minimal.py).
However, for larger problems it is preferable to structure the code in a modular fashion, as shown in the complete example.

The example can be run via [main.py](main.py).
It creates a couple of products X and Y, specifying their cost, revenue and resource requirements.
We define the available resources of type A and B in the optimiser directly, although these could easily be exposed as parameters.
The model starts by defining the decision variables, then the objective and finally the constraints.
Finally `model.optimize()` runs the solver and produces the results.

In order to check the model correctness, we write a few simple automated tests in [test_product_optimizer.py](/tests/products/test_product_optimizer.py).
For instance, it is possible to inspect how many decision variables and constraints are created.
These simple checks may save you a lot of time debugging your models.

We resort to an auxiliary `Product` class to store information about the products.
It also has a simple built-in check to ensure the revenue field is a positive number.
Using classes to represent rows in your data allows you to write expressive code and validation logic.
When performance is not a bottleneck, it is preferable than performing non-trivial operations directly on DataFrame tabular objects.
A quick validation test is written in [test_product.py](/tests/products/test_product.py).

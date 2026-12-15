# AE4423 Examples

This repository holds a few code examples for the Airline Planning and Optimisation AE4423 course taught at TU Delft.

It assumes you have already requested and activated your [Gurobi student license], e.g. by saving the gurobi.lic file to [its default location].

## Getting started

- Install `uv`. Read https://docs.astral.sh/uv/getting-started/installation/.
- Clone this repository.
- Open a terminal in the root of the downloaded repository.
- Setup project and dependencies by running `uv sync`.
- Run examples, e.g. `uv run -m ae4423.products.main`. 

## Examples

1. Product Factory - `ae4423.products` module. See [README.md](ae4423/products/README.md)
   1. Minimal, single file implementation
   1. Class, dynamic product list and tests 
1. Multi-Commodity Flow - `ae4423.mcf` module. See [README.md](ae4423/mcf/README.md)
1. Dynamic Programming
   1. Fibonacci series - `ae4423.fibonacci` module. See [README.md](ae4423/fibonacci/README.md)
   1. Stagecoach (reverse dynamic programming) - `ae4423.stagecoach` module. See [README.md](ae4423/stagecoach/README.md)

## Tests

Writing tests for your code allows you to ensure it is working as expected, but perhaps more importantly, that it is _still working as expected_ after you have made some changes to it.

We include an example on how to use [Pytest] to write and run tests for your code.

You can run all the tests with `uv run pytest`.
This will collect and run all the tests under the `tests/` directory.

The structure of the test source files mimics that of the `ae4423` module.
Conventionally `test_foo` should test the functionality of `foo.py`.
Concretely, [test_product_optimizer.py](tests/products/test_product_optimizer.py) has tests for [product_optimizer.py](ae4423/products/product_optimizer.py).

## Good practice

The examples are meant to follow good practice.
To summarise, here is a few recommendations for your own sanity while coding:
- Validate your input.
- Divide your code into functions, classes and modules.
- Write tests for your code.
- Use a package manager to (among many other features) manage dependencies. We use [uv].
- Use type hinting to document data types.
- Document your code.

A few other good practices are not specifically shown in the examples.
These include:
- Follow naming, formatting and other code conventions. See [PEP 8] and [ruff].
- For any coding project larger than a few files, consider using an IDE (Integrated Development Environment) such as Jetbrains' [PyCharm], which has student licenses or Microsoft's [VSCode] with the Python extension.
- Use versioning tool `git` to track changes to your code and platforms like [GitHub] to collaborate with colleagues.

## Jupyter notebooks?

A quick final and personal note on using [Jupyter](https://jupyter.org/) notebooks or similar software: while very useful for quick prototyping and getting some immediate results, they are not as powerful as a proper development environment provided by an IDE.
Common problems arise from using only notebooks such as:
- Writing the entire codebase (e.g. your assignment) in a single notebook file. This makes it basically impossible to structure your code in a modular way.
- Harder to write tests.
- Harder to version: notebook files typically include a lot of metadata and the code output which obscures the actual changes to the logic. 


[GitHub]: https://github.com/
[Gurobi student license]: https://www.gurobi.com/academia/academic-program-and-licenses/
[its default location]: https://support.gurobi.com/hc/en-us/articles/360013417211-Where-do-I-place-the-Gurobi-license-file-gurobi-lic
[PEP 8]: https://peps.python.org/pep-0008/
[PyCharm]: https://www.jetbrains.com/pycharm/
[Pytest]: https://pytest.org/
[ruff]: https://github.com/astral-sh/ruff
[uv]: https://github.com/astral-sh/uv
[VSCode]: https://code.visualstudio.com/

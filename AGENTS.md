# General Project Instructions

This project defines a universal model for representing various constellations of elements relevant to the AEC industry.
For example, with a COMPAS model, you can represent any of the following:

- a building comprised of elements such as columns, beams, walls, floors, ...
- a composite timber wall panel,
- a formwork for concrete casting,
- a scaffolding,
- a 3DCP bridge comprised out of discrete blocks, 
- ...

This project provides the general infrastructure, while specific implementations are contained in separate, dedicated projects.

Related projects are, for example:

- `compas_dem`
- `compas_timber`

## Setup

- Support Python 3.12 and newer. The tested version matrix is defined in the GitHub Actions workflows.
- Use the committed uv lock for the ordinary Python development environment:
  `uv sync --frozen --group dev --group docs`.
- Use `environment.yml` only for the optional COMPAS OCC integration. It
  provisions the native runtime while uv still manages the Python project.

## Commands

- Run tests with: `uv run pytest`
- Run core type checks with: `uv run pyright --project .github/pyright-core.json`
- Check formatting with: `uv run ruff format --check .`
- Run linting with: `uv run ruff check .`
- Build documentation with: `uv run mkdocs build --strict`

## Workflow

Before editing:
- Inspect the related files and local patterns first.
- Explain the intended change briefly.
- Prefer existing COMPAS/COMPAS Model abstractions over new helpers.
- Preserve public API and runtime behavior unless explicitly asked to change it.

After editing:
- Run the narrowest relevant checks first.
- Use `pytest` for behavioral changes, `pyright` for typing changes, and `ruff check` / `ruff format` for touched Python files.
- If a check cannot be run because the environment is missing a tool, report that.
- Summarize changed files, behavior, and remaining risks.

## Design Principles

- Prefer small, explicit data structures and direct control flow over generalized frameworks.
- Implement only behavior required by current use cases and tests; avoid speculative abstractions, metadata, lifecycle states, and extension points.
- Keep initial implementations lean enough to replace, optimize, or reorganize as usage provides better evidence.
- Introduce abstractions incrementally when they remove demonstrated duplication or enforce a required invariant.
- Keep ownership and mutation paths clear, but do not add layers solely to hide simple storage.
- Prefer a narrow compatibility break over permanent complexity when an early API has not yet stabilized.

## Computational Geometry

- Keep mesh and BRep implementations separate unless conversion between representations is explicitly requested.
- Distinguish conservative or broad-phase results from precise results in API names, docstrings, and documentation.
- Define tolerance and boundary-contact semantics explicitly, including whether touching counts as intersection.
- State false-positive and false-negative guarantees for approximate algorithms.
- Prefer established geometry kernels and libraries for precise operations when they provide suitable correctness, robustness, and performance.
- Test overlap, separation, touching, degeneracy, empty and invalid inputs, numerical tolerances, and unsupported geometry combinations where relevant.
- Document the implemented methodology, backend assumptions, numerical behavior, and known limitations of computational geometry algorithms.
- Add primary technical sources and backend documentation to `REFERENCES.md` when they inform an implementation.
- Keep methodology documentation and references synchronized with implementation changes.

## Core and Optional Dependencies

- Keep the core model infrastructure importable and usable without optional computational or visualization dependencies.
- Include fast collision checks and precise BRep collision in the standard installation, with COMPAS OCCT as a required dependency.
- Keep Coal-backed precise mesh collision available through the optional `collision` extra.
- Treat contact computation, sectioning, clipping, and visualization as optional capabilities, even when their convenience methods are exposed directly on `Model` or `Element`.
- Do not import optional third-party packages eagerly from core package, model, element, or interaction module import paths.
- Load optional backends only when the corresponding capability is invoked, and raise a focused `ImportError` that identifies the missing dependency and its supported installation method.
- Keep optional feature state out of core object construction, traversal, hierarchy, interaction graph, collections, serialization, and basic geometry access.
- Check the standard installation in CI by exercising core `Model` and `Element` infrastructure and collision detection with all optional dependency groups absent.
- When adding an optional feature, test both its available-backend behavior and its missing-backend failure behavior.

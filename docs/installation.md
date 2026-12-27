# Installation

COMPAS Model requires Python 3.12 or newer. The project is continuously tested
with Python 3.12, 3.13, and 3.14.

## Standard installation

The standard installation supports fast collision checks and includes COMPAS
OCCT for BRep operations.

```bash
python -m pip install compas_model
```

## Desktop viewer

```bash
python -m pip install "compas_model[viz]"
```

The `viz` extra installs COMPAS Desktop. See
[how to view a model in Desktop](tutorial.md#visualise-in-compas-desktop).

## Grid placements

The `grid` extra installs COMPAS Grid for labelled layouts and element
placement.

```bash
python -m pip install "compas_model[grid]"
```

See
[how to place elements on a grid](tutorial.md#place-elements-on-a-grid).

## Precise mesh collision

Precise mesh-surface collision uses the optional Coal backend. Install the
`collision` extra on Linux or macOS. For native Windows, use the
[conda-forge build](#windows).

```bash
python -m pip install "compas_model[collision]"
```

Choose `precision="precise"` when calling `Model.collisions()` or
`Element.is_collision()`. See the
[collision semantics](background/collision_detection.md#precise-mesh-surface-collision).

## Precise BRep collision

The standard installation includes precise BRep collision through the public
`compas.geometry` API. See the
[BRep collision semantics](background/collision_detection.md#precise-brep-collision).

## Windows

For precise mesh collision on Windows, install Coal from
[conda-forge](https://anaconda.org/channels/conda-forge/packages/coal/files) and
install COMPAS Model into the same environment.

```bash
conda create --name compas-model --override-channels --channel conda-forge python=3.12 "coal>=3.0,<4.0" pip
conda activate compas-model
python -m pip install compas_model
```

## Development

```bash
git clone https://github.com/blockresearchgroup/compas_model.git
cd compas_model
uv sync --frozen --group dev --group docs
```

Add `--group all` to install Desktop and Grid together, plus Coal on Linux and
macOS.

Run the development checks and strict documentation build.

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright --project .github/pyright-core.json
uv run pytest
uv run mkdocs build --strict
```

On Linux and macOS, use the `collision` extra to run the precise mesh collision
tests. Use the `viz` extra to type check the Desktop integration and development
scripts.

```bash
uv run --extra collision pytest
uv run --extra viz pyright
```

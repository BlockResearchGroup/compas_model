# COMPAS Model

This package provides a universal model datastructure for design, analysis, fabrication, and construction of AEC objects.

## Installation

Stable releases can be installed from PyPI.

```bash
pip install compas_model
```

To install the latest version for development with the locked uv environment:

```bash
git clone https://github.com/blockresearchgroup/compas_model.git
cd compas_model
uv sync --frozen --group dev --group docs
```

## COMPAS Desktop

Open a Model in the standard Desktop Viewer using
`Viewer(model_document(model)).show()`, with `model_document` from
`compas_model.desktop`. To place a Model JSON file in an open Desktop document,
use **Data → Import**, select the Model, then use **Data → Add to Scene**.
See the [masonry cross vault example](docs/examples/cross_vault.md).

## Documentation

For further "getting started" instructions, a tutorial, examples, and an API reference,
please check out the online documentation here: [COMPAS Model docs](https://blockresearchgroup.github.io/compas_model)

## Issue Tracker

If you find a bug or if you have a problem with running the code, please file an issue on the [Issue Tracker](https://github.com/BlockResearchGroup/compas_model/issues).

## Development roadmap

Development checks are in [scripts/](scripts/README.md). Planned follow-up work is tracked in [TODO.md](TODO.md).

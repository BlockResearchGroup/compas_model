from invoke import task


@task
def check(ctx):
    """Run all non-mutating local quality checks."""
    ctx.run("uv run ruff check .")
    ctx.run("uv run ruff format --check .")
    ctx.run("uv run pyright --project .github/pyright-core.json")


@task
def lint(ctx):
    """Fix lint violations that Ruff can resolve safely."""
    ctx.run("uv run ruff check --fix .")


@task
def format(ctx):
    """Format Python files with Ruff."""
    ctx.run("uv run ruff format .")


@task
def test(ctx):
    """Run the test suite."""
    ctx.run("uv run pytest")


@task
def docs(ctx):
    """Build the documentation in strict mode."""
    ctx.run("uv run mkdocs build --strict")


@task
def proto(ctx):
    """Generate the Python bindings of the protobuf schema in `src/compas_model/proto`."""
    from compas_pb import PROTOBUF_DEFS
    from compas_pb.invocations import setup_protoc

    protoc, _ = setup_protoc()
    ctx.run(f'"{protoc}" --proto_path=src --proto_path="{PROTOBUF_DEFS}" --python_out=src --pyi_out=src src/compas_model/proto/model.proto')

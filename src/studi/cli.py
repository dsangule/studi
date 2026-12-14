"""CLI entry point for studi."""

import typer

app = typer.Typer(name="studi", help="Studi CS RAG CLI.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """Studi command-line interface."""


@app.command()
def hello() -> None:
    """Print a greeting to verify CLI wiring."""
    typer.echo("Hello from studi!")

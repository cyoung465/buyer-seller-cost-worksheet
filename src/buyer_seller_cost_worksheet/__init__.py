"""Browser-based buyer and seller cost estimate tool."""


def main() -> None:
    """Start the local web application."""
    from .server import main as run

    run()

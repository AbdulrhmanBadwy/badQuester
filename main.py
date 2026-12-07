"""Application entry point for badQuester."""

from src.ui.app import BadQuesterApp


def main() -> None:
    """Initialize and run the badQuester Tkinter application."""
    app = BadQuesterApp()
    app.run()


if __name__ == "__main__":
    main()

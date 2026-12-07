"""Main Tkinter application window and navigation shell for badQuester."""

import tkinter as tk


class BadQuesterApp(tk.Tk):
    """Root Tkinter window for the badQuester desktop application."""

    def __init__(self) -> None:
        super().__init__()
        self.title("badQuester")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(bg="#F5F5F0")

        self._build_initial_shell()

    def _build_initial_shell(self) -> None:
        """Render the basic Phase 1 shell window."""
        container = tk.Frame(
            self,
            bg="#FFE600",
            highlightbackground="#000000",
            highlightthickness=3,
            padx=24,
            pady=16,
        )
        container.place(relx=0.5, rely=0.5, anchor="center")

        title_label = tk.Label(
            container,
            text="badQuester",
            font=("Segoe UI", 24, "bold"),
            bg="#FFE600",
            fg="#000000",
        )
        title_label.pack()

        subtitle_label = tk.Label(
            container,
            text="Phase 1 Setup Complete — Ready for Questing",
            font=("Segoe UI", 11, "bold"),
            bg="#FFE600",
            fg="#000000",
        )
        subtitle_label.pack(pady=(6, 0))

    def run(self) -> None:
        """Start the Tkinter main event loop."""
        self.mainloop()

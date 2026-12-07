COLORS = {
    "background": "#08111F",
    "panel": "#102235",
    "panel_alt": "#162D43",
    "text": "#E8F1F8",
    "muted": "#9FB4C5",
    "accent": "#4FD1C5",
    "warning": "#F0B35B",
    "danger": "#F06B6B",
}

FONT = ("Segoe UI", 11)
TITLE_FONT = ("Segoe UI", 18, "bold")
COMMAND_FONT = ("Consolas", 22, "bold")


def configure_style(style) -> None:
    style.theme_use("clam")
    style.configure(
        "TFrame",
        background=COLORS["background"],
    )
    style.configure(
        "Panel.TFrame",
        background=COLORS["panel"],
    )
    style.configure(
        "TLabel",
        background=COLORS["background"],
        foreground=COLORS["text"],
        font=FONT,
    )
    style.configure(
        "Panel.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["text"],
        font=FONT,
    )
    style.configure(
        "Title.TLabel",
        background=COLORS["background"],
        foreground=COLORS["text"],
        font=TITLE_FONT,
    )
    style.configure(
        "Command.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["accent"],
        font=COMMAND_FONT,
    )
    style.configure(
        "TButton",
        background=COLORS["panel_alt"],
        foreground=COLORS["text"],
        padding=(10, 6),
        font=FONT,
    )
    style.map(
        "TButton",
        background=[("active", COLORS["accent"])],
        foreground=[("active", COLORS["background"])],
    )

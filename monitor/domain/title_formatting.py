def normalize_title(title: str) -> str:
    """Return a single-line title with repeated whitespace collapsed."""
    return " ".join(title.split())

"""Approved source indices in the private, versioned card arrays (zero-based)."""
ACCESS = {"easy": "easy", "medium": "medium", "passion": "hard", "hard": "hard"}

# No fallback content. Older drafts and mirrored duplicates are deliberately absent.
TASKS = {
    "easy": {"male": (0, 15), "female": (0, 18)},
    "medium": {"male": (12, 13, 14, 19), "female": (6, 14, 15, 16)},
    "passion": {"male": (2, 3, 4, 9, 10, 11, 17), "female": (3, 4, 12, 13, 17)},
    "hard": {"male": (5, 6, 7, 8, 16, 18), "female": (5, 7, 8, 9, 10, 11)},
}

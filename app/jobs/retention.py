"""CLI retensi percakapan: python -m app.jobs.retention (hapus > 90 hari)."""
from __future__ import annotations

import sys

from ..services.conversations import purge_older_than


def main(days: int = 90) -> None:
    deleted = purge_older_than(days)
    print(f"purged {deleted} conversations older than {days} days")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 90)

from pathlib import Path


class FileLockStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def acquire(self, target_id: str) -> bool:
        lock_file = self.root / f"{target_id}.lock"
        if lock_file.exists():
            return False
        lock_file.write_text("locked", encoding="utf-8")
        return True

    def release(self, target_id: str) -> None:
        lock_file = self.root / f"{target_id}.lock"
        if lock_file.exists():
            lock_file.unlink()
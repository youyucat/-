from pathlib import Path

from embedded_ai_toolchain.runtime.lock_store import FileLockStore


def test_target_lock_is_exclusive(tmp_path: Path) -> None:
    store = FileLockStore(tmp_path)
    assert store.acquire("board-a") is True
    assert store.acquire("board-a") is False
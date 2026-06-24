from io import StringIO

from embedded_ai_toolchain.tools.serial_capture import capture_stream


class StreamingSerial:
    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = list(chunks)
        self.read_sizes: list[int] = []
        self.writes: list[bytes] = []
        self.closed = False

    @property
    def in_waiting(self) -> int:
        if not self.chunks:
            return 0
        return len(self.chunks[0])

    def read(self, size: int) -> bytes:
        self.read_sizes.append(size)
        if size > 64:
            raise AssertionError(f"unexpected large blocking read: {size}")
        if not self.chunks:
            return b""
        return self.chunks.pop(0)

    def write(self, payload: bytes) -> int:
        self.writes.append(payload)
        return len(payload)

    def close(self) -> None:
        self.closed = True


def test_capture_stream_reads_available_bytes_without_large_blocking_read() -> None:
    serial_port = StreamingSerial([b"BOOT:OK\r\n", b"HEARTBEAT:OK\r\n"])
    stdout = StringIO()
    stderr = StringIO()

    rc = capture_stream(
        serial_port,
        timeout=1.0,
        expect="HEARTBEAT:OK",
        stdout=stdout,
        stderr=stderr,
    )

    assert rc == 0
    assert stdout.getvalue() == "BOOT:OK\r\nHEARTBEAT:OK\r\n"
    assert "--- captured " in stderr.getvalue()
    assert serial_port.read_sizes[:2] == [9, 14]


def test_capture_stream_returns_error_when_expected_pattern_is_missing() -> None:
    serial_port = StreamingSerial([b"BOOT:OK\r\n"])
    stdout = StringIO()
    stderr = StringIO()

    rc = capture_stream(
        serial_port,
        timeout=0.3,
        expect="HEARTBEAT:OK",
        stdout=stdout,
        stderr=stderr,
    )

    assert rc == 1
    assert "pattern not found: HEARTBEAT:OK" in stderr.getvalue()


def test_capture_stream_preserves_passive_behavior_when_request_is_not_provided() -> None:
    serial_port = StreamingSerial([b"BOOT:OK\r\n"])
    stdout = StringIO()
    stderr = StringIO()

    rc = capture_stream(
        serial_port,
        timeout=0.3,
        expect="BOOT:OK",
        stdout=stdout,
        stderr=stderr,
    )

    assert rc == 0
    assert serial_port.writes == []
    assert stdout.getvalue() == "BOOT:OK\r\n"
    assert "--- captured " in stderr.getvalue()

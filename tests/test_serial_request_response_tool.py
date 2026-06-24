from io import StringIO

from embedded_ai_toolchain.tools.serial_capture import capture_stream


class RequestResponseSerial:
    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = list(chunks)
        self.writes: list[bytes] = []

    @property
    def in_waiting(self) -> int:
        if not self.chunks:
            return 0
        return len(self.chunks[0])

    def write(self, payload: bytes) -> int:
        self.writes.append(payload)
        return len(payload)

    def read(self, size: int) -> bytes:
        if not self.chunks:
            return b""
        return self.chunks.pop(0)


def test_capture_stream_writes_request_before_waiting_for_expected_response() -> None:
    serial_port = RequestResponseSerial([b"OK\r\n"])
    stdout = StringIO()
    stderr = StringIO()

    rc = capture_stream(
        serial_port,
        timeout=0.3,
        request="OV",
        expect="OK",
        stdout=stdout,
        stderr=stderr,
    )

    assert rc == 0
    assert serial_port.writes == [b"OV"]
    assert stdout.getvalue() == "OK\r\n"
    assert "--- captured " in stderr.getvalue()

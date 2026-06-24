"""Capture data from a serial port.

Usage: python -m embedded_ai_toolchain.tools.serial_capture --port COM4 --baudrate 115200 [--timeout 3] [--request TEXT] [--expect PATTERN]

Exit codes:
  0 - port opened successfully (data captured or timeout with no data)
  1 - port open failed or expected pattern not found
"""

import argparse
import sys
import time
from typing import TextIO


def _read_size(ser: object) -> int:
    waiting = getattr(ser, "in_waiting", 0)
    if not isinstance(waiting, int) or waiting <= 0:
        return 1
    return min(waiting, 256)


def capture_stream(
    ser: object,
    *,
    timeout: float,
    request: str | None = None,
    expect: str | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    out = stdout or sys.stdout
    err = stderr or sys.stderr
    captured = ""
    deadline = time.monotonic() + timeout

    if request is not None:
        ser.write(request.encode("utf-8"))
        flush = getattr(ser, "flush", None)
        if callable(flush):
            flush()

    while time.monotonic() < deadline:
        chunk = ser.read(_read_size(ser))
        if not chunk:
            time.sleep(0.05)
            continue
        text = chunk.decode("utf-8", errors="replace")
        captured += text
        print(text, end="", flush=True, file=out)
        if expect and expect in captured:
            break

    if captured:
        print(f"\n--- captured {len(captured)} bytes ---", file=err)

    if expect and expect not in captured:
        print(f"pattern not found: {expect}", file=err)
        return 1

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture serial port data")
    parser.add_argument("--port", required=True, help="Serial port (e.g. COM4)")
    parser.add_argument("--baudrate", type=int, default=115200, help="Baud rate")
    parser.add_argument("--timeout", type=float, default=3.0, help="Capture timeout in seconds")
    parser.add_argument("--request", default=None, help="Request to send before capture")
    parser.add_argument("--expect", default=None, help="Expected pattern in captured data")
    args = parser.parse_args()

    try:
        import serial
    except ImportError:
        print("pyserial not installed", file=sys.stderr)
        return 1

    try:
        ser = serial.Serial(port=args.port, baudrate=args.baudrate, timeout=0.2)
    except Exception as exc:
        print(f"failed to open {args.port}: {exc}", file=sys.stderr)
        return 1

    try:
        return capture_stream(
            ser,
            timeout=args.timeout,
            request=args.request,
            expect=args.expect,
            stdout=sys.stdout,
            stderr=sys.stderr,
        )
    except Exception as exc:
        print(f"\nread error: {exc}", file=sys.stderr)
        return 1
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())

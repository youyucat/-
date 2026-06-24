"""Verify TCP connectivity to a target.

Usage: python -m embedded_ai_toolchain.tools.tcp_verify --host 127.0.0.1 --port 9000 [--timeout 3] [--expect PATTERN]

Exit codes:
  0 - connection succeeded (data received or timeout with open connection)
  1 - connection failed or expected pattern not found
"""

import argparse
import socket
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify TCP connectivity")
    parser.add_argument("--host", required=True, help="Target host")
    parser.add_argument("--port", type=int, required=True, help="Target port")
    parser.add_argument("--timeout", type=float, default=3.0, help="Connection/read timeout in seconds")
    parser.add_argument("--expect", default=None, help="Expected pattern in received data")
    args = parser.parse_args()

    try:
        sock = socket.create_connection((args.host, args.port), timeout=args.timeout)
    except Exception as exc:
        print(f"connection failed: {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    captured = ""
    sock.settimeout(1)
    deadline = time.monotonic() + args.timeout
    try:
        while time.monotonic() < deadline:
            try:
                data = sock.recv(4096)
                if not data:
                    break
                text = data.decode("utf-8", errors="replace")
                captured += text
                print(text, end="", flush=True)
            except socket.timeout:
                continue
    except Exception as exc:
        print(f"\nread error: {exc}", file=sys.stderr)
    finally:
        sock.close()

    if captured:
        print(f"\n--- received {len(captured)} bytes ---", file=sys.stderr)
    else:
        print("connection ok, no data received", file=sys.stderr)

    if args.expect and args.expect not in captured:
        print(f"pattern not found: {args.expect}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Run in an ephemeral helper sharing a protected service's network namespace."""
import socket

for dest in ("10.254.73.2", "1.1.1.1"):
    try:
        sock = socket.create_connection((dest, 443), timeout=3)
    except OSError as error:
        print(dest, type(error).__name__, "blocked")
    else:
        sock.close()
        raise SystemExit("Unexpected TCP route to " + dest)

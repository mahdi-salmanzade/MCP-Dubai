"""Start a single-process server. Provider access requires an explicit loopback launch."""

import argparse
import threading
import webbrowser

import uvicorn

from .server import create_app


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", default=8765, type=int)
    cli.add_argument("--local", action="store_true", help="Allow opt-in local model connections")
    cli.add_argument("--open", action="store_true", help="Open the app in your browser")
    args = cli.parse_args()
    if not 1 <= args.port <= 65535:
        cli.error("Invalid port")
    if args.open:
        threading.Timer(1, webbrowser.open, [f"http://127.0.0.1:{args.port}"]).start()
    uvicorn.run(
        create_app(local=args.local),
        host="127.0.0.1",
        port=args.port,
        proxy_headers=False,
        access_log=False,
    )


if __name__ == "__main__":
    main()

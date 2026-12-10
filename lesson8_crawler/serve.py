"""本地测试站点，带人为延迟，用来观察限速和并发效果。

    python serve.py --port 8765 --delay 0.05
"""

import argparse
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class SlowHandler(SimpleHTTPRequestHandler):
    delay: float = 0.05

    def do_GET(self) -> None:
        time.sleep(self.delay)
        super().do_GET()

    def log_message(self, fmt: str, *args: object) -> None:
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--delay", type=float, default=0.05)
    ap.add_argument("--root", type=Path, default=Path(__file__).parent / "site")
    args = ap.parse_args()

    SlowHandler.delay = args.delay
    handler = partial(SlowHandler, directory=str(args.root))
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"serving {args.root} on http://127.0.0.1:{args.port}/ (delay={args.delay}s)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    main()

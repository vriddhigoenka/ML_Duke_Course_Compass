"""Local-only rebuild launcher. AI-generated; legacy python -m src.server unchanged."""

import argparse
import uvicorn
from .api import create_app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8502)
    parser.add_argument("--lexical-only", action="store_true")
    args = parser.parse_args()
    app = create_app(not args.lexical_only)
    app.state.local_review = args.host in ["127.0.0.1", "localhost"]
    uvicorn.run(app, host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()

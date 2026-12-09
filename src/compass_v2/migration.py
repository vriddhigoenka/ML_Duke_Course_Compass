"""Optional legacy-compatible server with a same-origin profile export page.

AI-generated. Uses the unchanged original handler for every original route.
Browser origins include port numbers, so profile copying between 8501 and 8502
must be explicit through a download/import, not silent cross-origin storage.
"""

import argparse
import threading
from http.server import ThreadingHTTPServer
from src.server import Handler, create_context

EXPORT = b"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Export original Course Compass profile</title><body><h1>Export your original Course Compass profile</h1><p>This reads the original profile from this browser and origin only. The original data is left unchanged.</p><button id="export">Download original profile</button><p id="status"></p><p>Return to the new app at port 8502 and choose Import profile.</p><script>document.getElementById('export').onclick=()=>{const raw=localStorage.getItem('duke-course-compass-v1');if(!raw){document.getElementById('status').textContent='No original profile exists in this browser at this exact origin. Use the browser and localhost/127.0.0.1 address where you originally saved it.';return}const url=URL.createObjectURL(new Blob([raw],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='duke-original-profile.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};</script></body></html>"""


class LegacyExportHandler(Handler):
    def do_GET(self):
        if self.path == "/profile-export":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(EXPORT)))
            self.end_headers()
            self.wfile.write(EXPORT)
            return
        return super().do_GET()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8501)
    args = p.parse_args()
    r, rules = create_context()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), LegacyExportHandler)
    server.retriever = r
    server.rules = rules
    server.inference_gate = threading.BoundedSemaphore(1)
    print(
        "Legacy app + explicit profile export: http://127.0.0.1:"
        + str(args.port)
        + "/profile-export",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()

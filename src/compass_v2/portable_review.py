"""Package self-contained independent-review pages; no hosting or sign-in needed.

AI-generated. Source data are escaped as JSON and rendered as text only.
"""

import json
import re
import zipfile
from pathlib import Path
from . import ROOT
from .ingestion import dump
from .review import packet
from .retrieval import SKILLS


def run():
    web = Path(__file__).parent / "web"
    html = (web / "review.html").read_text()
    css = (web / "style.css").read_text()
    js = (web / "review.js").read_text()
    out = ROOT / "output/reviewer-packet"
    out.mkdir(parents=True, exist_ok=True)
    families = []
    for split in ["train", "validation", "test"]:
        p = packet("relevance", split)
        families.extend(
            dict(family=q["family_id"], split=split, goal=q["profile"]["goal_text"])
            for q in p["queries"]
        )
    dump(out / "intent-family-index.json", families)
    for task in ["relevance", "skills"]:
        data = packet(task, "test")
        dump(out / f"{task}-test.packet.json", data)
        # Match HTML elements rather than their whitespace so code formatting
        # cannot accidentally leave the offline packet dependent on the server.
        page = re.sub(
            r'<link\b[^>]*href="/style\.css"[^>]*>',
            lambda match: "<style>" + css + "</style>",
            html,
        )
        page = page.replace('<script src="/review.js" defer></script>', "")
        page = re.sub(
            r'<select id="split">.*?</select>',
            '<select id="split"><option>test</option></select>',
            page,
            flags=re.DOTALL,
        )
        label = (
            "Goal–course relevance" if task == "relevance" else "Course skill labels"
        )
        page = re.sub(
            r'<select id="task">.*?</select>',
            f'<select id="task"><option value="{task}">{label}</option></select>',
            page,
            flags=re.DOTALL,
        )
        page = re.sub(
            r'<button id="import"[^>]*>.*?</button\s*>',
            '<button id="import" hidden disabled>Import disabled in portable packet</button>',
            page,
            flags=re.DOTALL,
        )
        page = page.replace(
            "/api/v2/review/packet?task=relevance&amp;split=test",
            f"{task}-test.packet.json",
        )
        page = page.replace(
            '<p id="progress">',
            '<p><a href="intent-family-index.json">Inspect the intent-family index before attesting to grouping review</a></p><p id="progress">',
        )
        boot = (
            "const OFFLINE_PACKET="
            + json.dumps(data).replace("<", "\\u003c")
            + ";const OFFLINE_SKILLS="
            + json.dumps(SKILLS).replace("<", "\\u003c")
            + ';window.fetch=async path=>({ok:true,json:async()=>structuredClone(String(path).includes("/skills")?OFFLINE_SKILLS:OFFLINE_PACKET)});'
        )
        page = page.replace(
            "</body>",
            "<script>"
            + boot
            + "\n"
            + js.replace("</script", "<\\/script")
            + "</script></body>",
        )
        (out / f"{task}-test-review.html").write_text(page)
    (out / "README.txt").write_text(
        "Open relevance-test-review.html in a browser. Enter your actual name/role. Load the packet, inspect the student goals and catalog descriptions, and supply grades. Unknown is not a negative. Review the family index before attesting. For the test packet, all 576 relevance judgments and independent-review attestation are required before import. Download reviewed JSON and return it to Vriddhi. The separate skills-test-review.html has 46 held-out course opportunities and 24 unknown skill labels each; review only what the source supports. No internet, sign-in or Python is needed. Nothing automatically trains or evaluates models.\n"
    )
    archive = ROOT / "output/compass-independent-review.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in out.iterdir():
            z.write(p, p.name)
    print("Portable independent-review pages and ZIP ready:", archive)


if __name__ == "__main__":
    run()

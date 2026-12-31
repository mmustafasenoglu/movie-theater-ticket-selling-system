"""Render the editable Assignment #5 report and evidence as one PDF.

Run: uv run --with markdown python scripts/build_assignment5_pdf.py
"""

from pathlib import Path
import subprocess
import markdown

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/assignment5/report.md"
OUTPUT = ROOT / "output/pdf/assignment5_final_mvp.pdf"
HTML = ROOT / "tmp/assignment5/report.html"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def appendix(title: str, path: Path) -> str:
    if not path.exists():
        return ""
    return f'<section class="appendix"><h2>{title}</h2><img src="{path.as_uri()}" alt="{title}"></section>'


def build() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    HTML.parent.mkdir(parents=True, exist_ok=True)
    body = markdown.markdown(SOURCE.read_text(), extensions=["tables", "fenced_code"])
    manual_source = (ROOT / "docs/assignment5/user_manual.md").read_text()
    manual_source = "\n".join(line for line in manual_source.splitlines() if not line.startswith("!["))
    manual = '<section class="appendix"><h2>Appendix - Short user manual</h2>' + \
             markdown.markdown(manual_source, extensions=["tables", "fenced_code"]) + '</section>'
    extra = manual + "".join([
        appendix("US1 - Browse movies SSD", ROOT / "docs/diagrams/ssd-us1.png"),
        appendix("US2 - View showtimes SSD", ROOT / "docs/diagrams/ssd-us2.png"),
        appendix("US3 - Inspect seat map SSD", ROOT / "docs/diagrams/ssd-us3.png"),
        appendix("US4 - Select and hold seats SSD", ROOT / "docs/diagrams/ssd-us4.png"),
        appendix("US5 - Create Pending booking SSD", ROOT / "docs/diagrams/ssd-us5.png"),
        appendix("US6 - Demo payment SSD", ROOT / "docs/diagrams/ssd-us6.png"),
        appendix("US7 - Unpaid hold expiry SSD", ROOT / "docs/diagrams/ssd-us7.png"),
        appendix("Final design class diagram", ROOT / "docs/diagrams/design-class-final.png"),
        appendix("Seat map", ROOT / "docs/assignment5/demo/01-seat-map.png"),
        appendix("Pending booking", ROOT / "docs/assignment5/demo/02-pending-booking.png"),
        appendix("Failed demo payment", ROOT / "docs/assignment5/demo/03-payment-failed.png"),
        appendix("Confirmed ticket", ROOT / "docs/assignment5/demo/04-confirmed-ticket.png"),
        appendix("Expired unpaid hold", ROOT / "docs/assignment5/demo/05-expired-hold.png"),
        appendix("Sprint burndown", ROOT / "docs/assignment5/sprint3_burndown.png"),
        appendix("All-sprint velocity", ROOT / "docs/assignment5/velocity.png"),
        appendix("Trello board - last verified status", ROOT / "docs/assignment5/trello-before-release.png"),
    ])
    css = """
    @page { size: A4; margin: 16mm 16mm 18mm 16mm; }
    body { font: 10pt/1.45 Arial, sans-serif; color:#1b2a3c; }
    h1 { font-size:21pt; color:#123057; line-height:1.16; margin:0 0 12pt; }
    h2 { font-size:14pt; color:#123057; border-bottom:1px solid #b4c8dc; padding-bottom:4pt; margin:20pt 0 8pt; break-after:avoid; }
    h3 { color:#123057; break-after:avoid; }
    p { margin:0 0 8pt; }
    table { border-collapse:collapse; width:100%; font-size:8pt; margin:8pt 0 13pt; }
    th,td { border:0.5pt solid #c9d6e2; padding:5pt; vertical-align:top; }
    th { background:#123057; color:white; text-align:left; }
    tr:nth-child(even) td { background:#f2f6fa; }
    tr { break-inside:avoid; }
    code { font-family:Menlo,monospace; font-size:8.5pt; }
    pre { background:#f1f5f9; padding:8pt; white-space:pre-wrap; }
    a { color:#1d5c91; overflow-wrap:anywhere; }
    .appendix { break-before:page; }
    .appendix h2 { margin-top:0; }
    .appendix img { max-width:100%; max-height:230mm; object-fit:contain; }
    """
    HTML.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>'
                    f'<body>{body}{extra}</body></html>')
    subprocess.run([
        str(CHROME), "--headless=new", "--no-sandbox", "--disable-gpu",
        "--no-pdf-header-footer", f"--print-to-pdf={OUTPUT}", HTML.as_uri()
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return OUTPUT


if __name__ == "__main__":
    print(build())

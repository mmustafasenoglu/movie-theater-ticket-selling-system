"""Build the Assignment #3 Sprint 1 PDF from the verified project artifacts.

Run with Python plus reportlab (see README). The web app itself has no extra deps.
"""

from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "assignment3_sprint1.pdf"
DIAGRAMS = ROOT / "docs" / "diagrams"
FONT_DIR = Path("/System/Library/Fonts/Supplemental")
pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "Arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "Arial Bold.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")

NAVY = colors.HexColor("#123057")
BLUE = colors.HexColor("#1d5c91")
LIGHT = colors.HexColor("#edf3f8")
PALE = colors.HexColor("#f7f9fc")
INK = colors.HexColor("#1b2a3c")
MUTED = colors.HexColor("#52657a")
ORANGE = colors.HexColor("#c46d3c")

BODY = ParagraphStyle("body", fontName="Arial", fontSize=9.6, leading=14.2, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.2, leading=11.6)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.2, leading=11)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Arial-Bold", textColor=colors.white)


def p(text: str, style=BODY) -> Paragraph:
    return Paragraph(text, style)


def draw_p(c: canvas.Canvas, text: str, y: float, width: float, style=BODY,
           x: float = 42, gap: float = 9) -> float:
    item = p(text, style)
    _, height = item.wrap(width, 1000)
    item.drawOn(c, x, y - height)
    return y - height - gap


def draw_section(c: canvas.Canvas, title: str, y: float, width: float = A4[0] - 84) -> float:
    c.setFont("Arial-Bold", 14)
    c.setFillColor(NAVY)
    c.drawString(42, y, title)
    c.setStrokeColor(colors.HexColor("#c9d7e4"))
    c.line(42, y - 7, 42 + width, y - 7)
    return y - 24


def draw_table(c: canvas.Canvas, rows: list[list[str]], widths: list[float],
               y: float, x: float = 42, font_size: float = 8.2,
               padding: float = 6) -> float:
    body_style = ParagraphStyle("table_body", parent=CELL, fontSize=font_size,
                                leading=font_size + 2.7)
    head_style = ParagraphStyle("table_head", parent=HEAD, fontSize=font_size,
                                leading=font_size + 2.7)
    wrapped = [
        [p(escape(value), head_style if row_index == 0 else body_style)
         for value in row]
        for row_index, row in enumerate(rows)
    ]
    table = Table(wrapped, colWidths=widths, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d4e0ea")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), padding),
        ("RIGHTPADDING", (0, 0), (-1, -1), padding),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
    ]))
    _, height = table.wrapOn(c, sum(widths), 1000)
    table.drawOn(c, x, y - height)
    return y - height - 14


def header(c: canvas.Canvas, page: int, title: str, size=A4) -> float:
    c.setPageSize(size)
    width, height = size
    c.setFillColor(NAVY)
    c.rect(0, height - 72, width, 72, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Arial-Bold", 10)
    c.drawString(42, height - 28, "CSE305  /  SOFTWARE ENGINEERING")
    c.setFont("Arial", 17)
    c.drawString(42, height - 54, title)
    c.setStrokeColor(colors.HexColor("#c9d7e4"))
    c.line(42, 38, width - 42, 38)
    c.setFont("Arial", 8)
    c.setFillColor(MUTED)
    c.drawString(42, 25, "Movie Theater Ticket Selling System  |  Agile Sprint 1")
    c.drawRightString(width - 42, 25, str(page))
    return height - 98


def callout(c: canvas.Canvas, text: str, y: float, width: float = A4[0] - 84,
            fill=LIGHT) -> float:
    item = p(text, BODY)
    _, height = item.wrap(width - 22, 1000)
    box_height = height + 20
    c.setFillColor(fill)
    c.roundRect(42, y - box_height, width, box_height, 8, fill=1, stroke=0)
    item.drawOn(c, 53, y - height - 10)
    return y - box_height - 14


def diagram_page(c: canvas.Canvas, page: int, title: str, filename: str,
                 size=landscape(A4), note: str = "") -> None:
    width, height = size
    y = header(c, page, title, size)
    if note:
        y = draw_p(c, note, y, width - 84, SMALL)
    image_path = DIAGRAMS / filename
    with Image.open(image_path) as img:
        iw, ih = img.size
    available_width = width - 86
    available_height = y - 74
    scale = min(available_width / iw, available_height / ih)
    draw_width, draw_height = iw * scale, ih * scale
    c.drawImage(ImageReader(str(image_path)), (width - draw_width) / 2,
                47 + (available_height - draw_height) / 2,
                width=draw_width, height=draw_height, preserveAspectRatio=True)
    c.showPage()


def build() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUTPUT), pagesize=A4, pageCompression=1)
    c.setTitle("Movie Theater Ticket Selling System - Assignment #3 Sprint 1")
    c.setAuthor("Muhammet Mustafa Şenoğlu and Süleyman Efe Kazan")

    # Page 1: goal and selected backlog.
    y = header(c, 1, "Assignment #3  /  Agile Process")
    c.setFont("Arial-Bold", 24)
    c.setFillColor(NAVY)
    c.drawString(42, y - 6, "Sprint #1 - Working Increment")
    y -= 32
    y = draw_p(c, "<b>Team:</b> Muhammet Mustafa Şenoğlu (231805041) and Süleyman Efe Kazan (231805054)<br/>"
                 "<b>Updated:</b> 13 December 2026  |  <b>Due:</b> 15 December 2026, 23:59 (Europe/Istanbul)",
               y, A4[0] - 84, SMALL)
    y = callout(c, "This report continues the previously submitted domain model and Agile project plan. "
                "It addresses Option B of Assignment #3. SSDs and a design class diagram are supplied as supplementary artifacts.", y)
    y = draw_section(c, "1. Sprint goal", y)
    y = draw_p(c, "Customers can browse movies with upcoming screenings, see a chosen movie's future showtimes, "
               "and inspect a read-only seat map for a selected screening. The planned two-week sprint was "
               "24 November to 7 December 2026, with a 10-story-point commitment.", y, A4[0] - 84)
    y = draw_section(c, "2. Sprint backlog", y)
    y = draw_table(c, [
        ["ID", "User value", "SP", "Acceptance criteria"],
        ["US1", "View movie list", "2", "Title, duration, and age rating; only movies with future screenings."],
        ["US2", "View screenings of a movie", "3", "Future date/time, cinema, hall, and base price; past screenings hidden."],
        ["US3", "View seat map of a screening", "5", "Seats by row and number; free, held, and taken states distinguished."],
        ["TOTAL", "Sprint 1 commitment", "10", "Read-only movie-to-screening-to-seat-map journey."],
    ], [47, 123, 37, 304], y)
    y = callout(c, "<b>Scope boundary:</b> Seat selection, 10-minute holds, booking, simulated payment, "
                "and ticket issuance are planned for later sprints. Sprint 1 is a read-only customer journey.", y)
    assert y > 50, f"Page 1 overflow: {y}"
    c.showPage()

    # Page 2: tasks and board evidence.
    y = header(c, 2, "Tasks and Trello tracking")
    y = draw_section(c, "3. Tasks and planned owners", y)
    y = draw_table(c, [
        ["Task", "Technical task", "Owner"],
        ["US1-T1", "Create Movie table and sample movie data", "Muhammet Mustafa"],
        ["US1-T2", "Implement GET /movies", "Muhammet Mustafa"],
        ["US1-T3", "Build the Movie List page", "Süleyman Efe"],
        ["US2-T1", "Create Cinema, Auditorium, and Screening tables", "Muhammet Mustafa"],
        ["US2-T2", "Implement GET /movies/{id}/screenings", "Muhammet Mustafa"],
        ["US2-T3", "Show screenings on the movie detail view", "Süleyman Efe"],
        ["US3-T1", "Create Seat table and seed auditorium seats", "Muhammet Mustafa"],
        ["US3-T2", "Implement GET /screenings/{id}/seats", "Muhammet Mustafa"],
        ["US3-T3", "Build the seat-map grid", "Süleyman Efe"],
        ["US3-T4", "Verify held/taken seats display as unavailable", "Süleyman Efe"],
    ], [65, 339, 107], y, font_size=7.8, padding=5)
    y = draw_p(c, "The owner column reproduces the submitted Sprint 1 plan. It does not assert who authored the current files.",
               y, A4[0] - 84, SMALL)
    y -= 12
    y = draw_section(c, "4. Trello tracking", y)
    y = draw_p(c, "<b>Original shared board:</b> <link href='https://trello.com/b/7FKvxjna/movie-theater-ticket-selling-system-sprint-board' color='#1d5c91'>"
               "Movie Theater Ticket Selling System - Sprint Board</link>", y, A4[0] - 84)
    y = draw_table(c, [
        ["Board list", "Status checked on 13 December 2026"],
        ["In Progress", "No Sprint 1 story cards remain"],
        ["Sprint Review & Retrospective", "Review, retrospective, and working-increment/submission handoff cards"],
        ["Sprint 1 Backlog", "No cards currently; US1-US3 moved to Done"],
        ["Done - Sprint 1", "US1 (3/3), US2 (3/3), US3 (4/4); Efe updated EK items and moved the cards"],
    ], [145, 366], y)
    y = draw_p(c, "<b>Evidence:</b> Page 10 shows the current shared board with all three stories in Done "
               "and completed checklists. The live board may require Trello sign-in.",
               y, A4[0] - 84, SMALL)
    assert y > 50, f"Page 2 overflow: {y}"
    c.showPage()

    # Page 3: implemented increment and review.
    y = header(c, 3, "Working increment and review")
    y = draw_section(c, "5. Working increment", y)
    y = draw_p(c, "The local web app uses Python's standard library and SQLite. Its schema preserves the nine "
               "Assignment #1 domain concepts and their associations. Booking and Ticket sample records are used "
               "only to demonstrate read-only seat states in Sprint 1.", y, A4[0] - 84)
    y = draw_table(c, [
        ["Endpoint", "Sprint 1 result"],
        ["GET /movies", "Movies with future screenings, including title, duration, and age rating"],
        ["GET /movies/{id}/screenings", "Future showtimes with date/time, cinema, hall, and base price"],
        ["GET /screenings/{id}/seats", "Read-only seat map with row/number and free, held, taken status"],
    ], [190, 321], y)
    y = callout(c, "<b>Run:</b> <font face='Arial-Bold'>python3 app.py</font> and open http://127.0.0.1:8000. "
                "<b>Verify:</b> <font face='Arial-Bold'>python3 -m unittest discover -s tests -v</font>. "
                "On 12 December 2026, all 5 integration tests passed; the browser flow was visually inspected.", y)
    y = draw_p(c, "<b>Repository:</b> <link href='https://github.com/mmustafasenoglu/movie-theater-ticket-selling-system' color='#1d5c91'>"
               "github.com/mmustafasenoglu/movie-theater-ticket-selling-system</link> (public; runnable code and tests).",
               y, A4[0] - 84, SMALL)
    y -= 12
    y = draw_section(c, "6. Sprint review - observed outcome", y)
    y = draw_p(c, "<b>Planned:</b> US1 (2 SP), US2 (3 SP), and US3 (5 SP) as one integrated browsing increment.",
               y, A4[0] - 84)
    y = draw_p(c, "<b>Observed locally:</b> Future-only movie catalog; future showtimes with location and price; "
               "seat map showing free, held, and taken seats. The expired sample hold returns to free. "
               "Five integration tests passed, and the movie-to-seat-map flow rendered in a browser.",
               y, A4[0] - 84)
    y = draw_p(c, "<b>Board outcome:</b> On 13 December, Efe marked the four EK checklist items complete "
               "and moved US1-US3 to Done. The three cards represent the planned 10 story points. "
               "The retrospective below records evidence-based improvements without claiming an unrecorded meeting.",
               y, A4[0] - 84)
    assert y > 50, f"Page 3 overflow: {y}"
    c.showPage()

    # Page 4: retrospective and interpretation of extra diagrams.
    y = header(c, 4, "Retrospective and next steps")
    y = draw_section(c, "7. Sprint retrospective - observed lessons", y)
    y = draw_p(c, "<b>Worked well:</b> The earlier domain model and backlog gave a clear first-increment scope. "
               "Read-only endpoints made US1-US3 testable before the purchase flow was implemented.", y, A4[0] - 84)
    y = draw_p(c, "<b>Needs improvement:</b> Progress on the original shared Trello board, the GitHub repository, "
               "and demo evidence were recorded late, leaving less time for team review.",
               y, A4[0] - 84)
    y = draw_table(c, [
        ["Action for Sprint 2", "Owner / timing"],
        ["Record technical progress on the original board during the sprint; align criteria with the plan.", "Muhammet Mustafa / Sprint 2"],
        ["Use the shared repository from planning and review every story through a working build before Done.", "Both / start of Sprint 2"],
        ["Add an acceptance check per story and capture demo evidence during the sprint.", "Süleyman Efe / during Sprint 2"],
    ], [352, 159], y)
    y = draw_p(c, "These retrospective observations are based on visible project artifacts and workflow. "
               "No unrecorded team meeting is claimed.", y, A4[0] - 84, SMALL)
    y -= 12
    y = draw_section(c, "8. Supplementary UML diagrams", y)
    y = draw_p(c, "The following pages contain black-box system sequence diagrams for US1-US3 and a "
               "full-project design class diagram. The latter preserves the nine domain classes and multiplicities "
               "from Assignment #1. Booking, ticket, and payment operations are proposed for later sprints, "
               "not presented as completed Sprint 1 code.", y, A4[0] - 84)
    y = callout(c, "<b>Current handoff:</b> Code, tests, editable diagrams, rendered images, and this report are "
                "in the public GitHub repository. The original shared Trello board records Sprint 1 progress. "
                "Trello completion is recorded; the course submission remains open.", y)
    assert y > 50, f"Page 4 overflow: {y}"
    c.showPage()

    diagram_page(c, 5, "SSD 1  /  View movie list", "ssd-us1.png",
                 note="US1: The customer opens the catalog; only movies with future screenings are shown.")
    diagram_page(c, 6, "SSD 2  /  View screenings", "ssd-us2.png",
                 note="US2: The customer selects a movie; the system shows future showtimes or a clear empty/error result.")
    diagram_page(c, 7, "SSD 3  /  View seat map", "ssd-us3.png",
                 note="US3: The customer selects a screening; the read-only map distinguishes free, held, and taken seats.")
    diagram_page(c, 8, "Design class diagram  /  Full project", "design-class.png",
                 size=A3, note="Target design from Assignment #1's nine domain classes. Methods for later sprints are proposed behavior.")
    diagram_page(c, 9, "Working increment  /  Browser demo", "../demo/sprint1-seat-statuses.png",
                 size=landscape(A3),
                 note="Fresh sample database: selected movie, future showtimes, and seat map with 10 free, 1 held, and 1 taken seat.")
    diagram_page(c, 10, "Trello board  /  Completed Sprint 1", "../demo/sprint1-board-complete.png",
                 size=landscape(A3),
                 note="Original shared board on 13 December 2026: US1 3/3, US2 3/3, US3 4/4 in Done; Sprint 1 Backlog and In Progress empty.")

    c.save()
    return OUTPUT


if __name__ == "__main__":
    print(build())

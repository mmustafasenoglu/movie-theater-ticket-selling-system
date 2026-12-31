"""Build the Assignment #4 (Sprint 2) PDF from the project artifacts.

Requires reportlab and pillow. Run scripts/burndown.py first so the chart is current.
Uses Arial on macOS and the metric-compatible Liberation Sans elsewhere.
"""

import json
from datetime import date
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
OUTPUT = ROOT / "output" / "pdf" / "assignment4_sprint2.pdf"
DIAGRAMS = ROOT / "docs" / "diagrams"
BOARD_URL = "https://trello.com/b/7FKvxjna/movie-theater-ticket-selling-system-sprint-board"
REPO_URL = "https://github.com/mmustafasenoglu/movie-theater-ticket-selling-system"
STATUS = json.loads((ROOT / "docs" / "sprint2" / "status.json").read_text(encoding="utf-8"))
GH, BOARD, TESTS = STATUS["github"], STATUS["board"], STATUS["tests"]
MERGED = bool(GH["merged"])
DONE_SP = {"US4": 8, "US5": 5}
COMPLETED_SP = sum(DONE_SP[story] for story in BOARD["done_sprint2"])


def long_date(value: str) -> str:
    day = date.fromisoformat(value)
    return f"{day.day} {day:%B %Y}"

FONT_CANDIDATES = [
    (Path("/System/Library/Fonts/Supplemental/Arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")),
    (Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
     Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")),
]
for regular, bold in FONT_CANDIDATES:
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("Arial", str(regular)))
        pdfmetrics.registerFont(TTFont("Arial-Bold", str(bold)))
        pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold")
        break
else:
    raise SystemExit("Arial or Liberation Sans is required to build the PDF.")

NAVY = colors.HexColor("#123057")
LIGHT = colors.HexColor("#edf3f8")
PALE = colors.HexColor("#f7f9fc")
INK = colors.HexColor("#1b2a3c")
MUTED = colors.HexColor("#52657a")

BODY = ParagraphStyle("body", fontName="Arial", fontSize=9.6, leading=14.2, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.2, leading=11.6)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.2, leading=11)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Arial-Bold", textColor=colors.white)
WIDTH = A4[0] - 84


def p(text: str, style=BODY) -> Paragraph:
    return Paragraph(text, style)


def draw_p(c, text, y, width=WIDTH, style=BODY, x=42, gap=9):
    item = p(text, style)
    _, height = item.wrap(width, 1000)
    item.drawOn(c, x, y - height)
    return y - height - gap


def draw_section(c, title, y, width=WIDTH):
    y -= 6
    c.setFont("Arial-Bold", 14)
    c.setFillColor(NAVY)
    c.drawString(42, y, title)
    c.setStrokeColor(colors.HexColor("#c9d7e4"))
    c.line(42, y - 7, 42 + width, y - 7)
    return y - 24


def draw_table(c, rows, widths, y, x=42, font_size=8.2, padding=6, markup=False):
    body_style = ParagraphStyle("table_body", parent=CELL, fontSize=font_size, leading=font_size + 2.7)
    head_style = ParagraphStyle("table_head", parent=HEAD, fontSize=font_size, leading=font_size + 2.7)
    wrapped = [
        [p(value if markup else escape(value), head_style if row_index == 0 else body_style) for value in row]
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


def header(c, page, title, size=A4):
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
    c.drawString(42, 25, "Movie Theater Ticket Selling System  |  Agile Sprint 2")
    c.drawRightString(width - 42, 25, str(page))
    return height - 98


def callout(c, text, y, width=WIDTH, fill=LIGHT):
    item = p(text, BODY)
    _, height = item.wrap(width - 22, 1000)
    box_height = height + 20
    c.setFillColor(fill)
    c.roundRect(42, y - box_height, width, box_height, 8, fill=1, stroke=0)
    item.drawOn(c, 53, y - height - 10)
    return y - box_height - 14


def draw_image(c, path, y, max_width, max_height, x=42):
    with Image.open(path) as img:
        iw, ih = img.size
    scale = min(max_width / iw, max_height / ih)
    w, h = iw * scale, ih * scale
    c.drawImage(ImageReader(str(path)), x + (max_width - w) / 2, y - h, width=w, height=h)
    return y - h - 10


def image_page(c, page, title, path, size=landscape(A4), note=""):
    width, height = size
    y = header(c, page, title, size)
    if note:
        y = draw_p(c, note, y, width - 84, SMALL)
    with Image.open(path) as img:
        iw, ih = img.size
    available_width, available_height = width - 86, y - 74
    scale = min(available_width / iw, available_height / ih)
    draw_width, draw_height = iw * scale, ih * scale
    c.drawImage(ImageReader(str(path)), (width - draw_width) / 2,
                47 + (available_height - draw_height) / 2,
                width=draw_width, height=draw_height, preserveAspectRatio=True)
    c.showPage()


def link(url, text):
    return f"<link href='{url}' color='#1d5c91'>{text}</link>"


def build() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUTPUT), pagesize=A4, pageCompression=1)
    c.setTitle("Movie Theater Ticket Selling System - Assignment #4 Sprint 2")
    c.setAuthor("Muhammet Mustafa Şenoğlu and Süleyman Efe Kazan")

    # Page 1: backlog refinement and sprint goal.
    y = header(c, 1, "Assignment #4  /  Agile Process")
    c.setFont("Arial-Bold", 24)
    c.setFillColor(NAVY)
    c.drawString(42, y - 6, "Sprint #2 - Seat Holds and Bookings")
    y -= 32
    y = draw_p(c, "<b>Team:</b> Muhammet Mustafa Şenoğlu (231805041) and Süleyman Efe Kazan (231805054)<br/>"
                  f"<b>Updated:</b> {long_date(STATUS['report_date'])}  |  <b>Due:</b> 29 December 2026, 23:59 (Europe/Istanbul)",
               y, style=SMALL)
    y = callout(c, "This report continues the domain model (Assignment #1), the Agile plan (Assignment #2) and the "
                   "Sprint 1 increment (Assignment #3). It addresses Option B of Assignment #4. Updated SSDs for every "
                   "Sprint 1 and Sprint 2 story and a design class diagram of the increment are on pages 6-11.", y)
    y = draw_section(c, "1. Backlog refinement (from the Sprint 1 review)", y)
    y = draw_p(c, "Sprint 1 finished all three stories (US1-US3, 10 SP), so no unfinished story went back to the "
                  "backlog. The refinement re-planned the stories that Assignment #2 had placed in Sprint 2:", y)
    y = draw_table(c, [
        ["Story", "Before", "After", "Why"],
        ["US1-US3", "Sprint 1, 10 SP", "Done", "All acceptance criteria met in Sprint 1."],
        ["US4 Select and hold seats", "8 SP, Sprint 2", "8 SP, Sprint 2", "Kept: first step of the purchase flow."],
        ["US5 Create a booking", "5 SP, Sprint 2", "5 SP, Sprint 2", "Kept: a hold must belong to a customer's booking."],
        ["US6 Pay for a booking", "5 SP, Sprint 2", "5 SP, Sprint 3", "Moved: 21 SP was about twice our velocity."],
        ["US7 Expire unpaid bookings", "3 SP, Sprint 2", "2 SP, Sprint 3", "Re-estimated: US4 already treats an expired hold as free; "
                                                                     "only setting Expired/Released status is left."],
        ["US8-US14", "Sprints 3-4", "Unchanged", "Order re-checked at Sprint 3 planning."],
    ], [118, 78, 78, 237], y, font_size=7.9, padding=5)
    y = draw_p(c, "<b>New priority order:</b> US6, US7, US8, US9, US10, US11, US12, US13, US14. "
                  "The MVP (pay and confirm) now ends with Sprint 3.", y, style=SMALL)
    y -= 4
    y = draw_section(c, "2. Sprint goal", y)
    y = draw_p(c, "A customer can pick free seats on the seat map, hold them for 10 minutes and receive a Pending "
                  "booking with its total price, and two customers can never hold the same seat. "
                  "Sprint 2 runs from 26 to 29 December 2026.", y)
    assert y > 50, f"Page 1 overflow: {y}"
    c.showPage()

    # Page 2: sprint backlog, velocity and tasks.
    y = header(c, 2, "Sprint backlog and tasks")
    y = draw_section(c, "3. Sprint backlog", y)
    y = draw_table(c, [
        ["ID", "User story", "SP", "Acceptance criteria"],
        ["US4", "As a customer, I want to select seats and have them held, so that nobody else takes them while I pay.",
         "8", "Only free seats can be selected; selected seats are held for 10 minutes; a seat already held or sold "
              "for that screening cannot be held again (BR2); if one seat fails, nothing is held; an expired hold frees the seat."],
        ["US5", "As a customer, I want to create a booking with my selected seats, so that I can buy them together.",
         "5", "Booking is Pending, for one screening, with 1-6 tickets (BR1); every seat is in that screening's hall (BR3); "
              "name and valid e-mail required; past screenings rejected; summary shows seats and total price."],
        ["TOTAL", "Sprint 2 commitment", "13", "Hold-and-book flow on top of the Sprint 1 seat map."],
    ], [38, 185, 28, 260], y, font_size=7.9, padding=5)
    y = callout(c, "<b>Velocity:</b> Sprint 1 committed and completed 10 SP. Sprint 2 takes 13 SP: US4 and US5 "
                   "cannot be split usefully, because a hold is stored as a Pending booking with Held tickets. "
                   "The Booking and Ticket tables already existed in Sprint 1, which lowers the risk of the extra 3 SP. "
                   "The original 21 SP plan (US4-US7) was rejected as about twice our velocity.", y)
    y = draw_section(c, "4. Tasks and owners", y)
    y = draw_table(c, [
        ["Task", "Technical task", "Owner"],
        ["US4-T1", "Seat availability check and 10-minute hold in POST /bookings", "Muhammet Mustafa"],
        ["US4-T2", "Write lock so two customers cannot hold the same seat", "Muhammet Mustafa"],
        ["US4-T3", "Clickable seat map with selection and total price", "Süleyman Efe"],
        ["US4-T4", "Acceptance tests: hold, conflict, expiry, race", "Süleyman Efe"],
        ["US4-T5", "Review and merge the sprint2 pull request into main", "Muhammet Mustafa"],
        ["US5-T1", "Booking and customer records, GET /bookings/{id}", "Muhammet Mustafa"],
        ["US5-T2", "Validate BR1, BR3 and customer input", "Muhammet Mustafa"],
        ["US5-T3", "Booking form and booking summary on the page", "Süleyman Efe"],
        ["US5-T4", "Acceptance tests for US5", "Süleyman Efe"],
        ["US5-T5", "Review and merge the sprint2 pull request into main", "Muhammet Mustafa"],
    ], [60, 344, 107], y, font_size=7.8, padding=4.5)
    assert y > 50, f"Page 2 overflow: {y}"
    c.showPage()

    # Page 3: Trello and burndown.
    y = header(c, 3, "Trello tracking and burndown")
    y = draw_section(c, "5. Trello tracking", y)
    y = draw_p(c, f"<b>Board:</b> {link(BOARD_URL, 'Movie Theater Ticket Selling System - Sprint Board')} "
                  "(lists: Product Backlog / Sprint 2 Backlog / In Progress / Done - Sprint 2).", y)
    y = draw_table(c, [
        ["Board list", f"State checked on {BOARD['checked_at']}"],
        ["Product Backlog", "16 cards; US6 and US7 carry refinement comments; US7 re-estimated to 2 SP"],
        ["Sprint 2 Backlog (Dec 26 - Dec 29)", "Empty: US4 and US5 were planned here on 26 Dec, then pulled into In Progress"],
        ["In Progress", "None" if MERGED else f"US4: {BOARD['us4']}; US5: {BOARD['us5']}"],
        ["Done - Sprint 2", ", ".join(BOARD["done_sprint2"]) or "Empty: no story has met the Definition of Done"],
        ["Sprint Review & Retrospective", "Sprint 1 review/retro cards and the Sprint 2 Plan card (goal, velocity, scope)"],
    ], [170, 341], y, font_size=7.9, padding=5)
    y = draw_p(c, "<b>Definition of Done:</b> acceptance tests pass, the pull request is reviewed and merged into main, "
                  "and the card is moved to Done - Sprint 2. A story burns down only at that point. "
                  f"Page 12 shows the board as checked on {BOARD['checked_at']}.", y, style=SMALL)
    y -= 4
    y = draw_section(c, "Sprint burndown", y)
    y = draw_image(c, ROOT / "docs" / "sprint2" / "burndown.png", y, WIDTH, 250)
    y = draw_p(c, "The actual line comes only from days on which the board was checked (docs/sprint2/burndown.csv, "
                  "drawn by scripts/burndown.py). Days after the last check are left blank, not estimated.", y, style=SMALL)
    assert y > 50, f"Page 3 overflow: {y}"
    c.showPage()

    # Page 4: implementation and testing.
    y = header(c, 4, "Implementation and testing")
    y = draw_section(c, "6. Working increment (Sprint 1 + Sprint 2)", y)
    y = draw_p(c, "Sprint 2 extends the same Python and SQLite web app. The schema did not change: a hold is a "
                  "Pending Booking whose Tickets are Held until expiresAt. Business rules BR1-BR3 are checked in one "
                  "write transaction behind a lock, so the seat check and the insert cannot interleave.", y)
    y = draw_table(c, [
        ["Endpoint", "Result"],
        ["GET /movies, GET /movies/{id}/screenings", "Sprint 1 catalog and future showtimes (unchanged)"],
        ["GET /screenings/{id}/seats", "Seat map with free / held / taken; free seats are now selectable"],
        ["POST /bookings", "Holds 1-6 seats for 10 minutes in one Pending booking; 409 if a seat was taken meanwhile, "
                           "422 for BR1/BR3 or invalid input, 404 for an unknown screening"],
        ["GET /bookings/{id}", "Booking summary: customer, screening, seats, ticket status, total price, expiresAt"],
    ], [180, 331], y, font_size=7.9, padding=5)
    y = draw_section(c, "Acceptance tests (tests/test_sprint2.py)", y)
    y = draw_table(c, [
        ["Acceptance criterion", "Test"],
        ["US4: selected seats held for 10 minutes", "test_selected_free_seats_become_held_for_ten_minutes"],
        ["US4: held seat cannot be selected; nothing held on failure (BR2)", "test_seat_held_by_another_customer_cannot_be_selected"],
        ["US4: sold and held seats rejected", "test_sold_and_sample_held_seats_are_rejected"],
        ["US4: expired hold frees the seat", "test_seat_with_expired_hold_can_be_held_again, test_hold_stops_blocking..."],
        ["US4: two customers, one seat", "test_two_customers_racing_for_one_seat_only_one_wins (8 parallel requests)"],
        ["US5: Pending, one screening, total price", "test_booking_is_pending_for_one_screening_with_price_and_customer"],
        ["US5: at least one seat (BR1)", "test_booking_needs_at_least_one_seat"],
        ["US5: seats from the screening's hall (BR3)", "test_seat_from_another_hall_is_rejected"],
        ["US5: invalid input rejected, no seat held", "test_invalid_requests_are_rejected_without_holding_seats"],
        ["US5: booking can be read back; customer matched by e-mail", "test_booking_can_be_read_back, test_returning_customer..."],
    ], [215, 296], y, font_size=7.6, padding=4)
    y = callout(c, "<b>Run:</b> <font face='Arial-Bold'>python3 app.py</font> and open http://127.0.0.1:8000. "
                   "<b>Verify:</b> <font face='Arial-Bold'>python3 -m unittest discover -s tests -v</font>. "
                   f"On {long_date(TESTS['date'])} all {TESTS['passed']} tests passed on the {TESTS['where']} "
                   f"({TESTS['sprint1']} Sprint 1 regression + {TESTS['sprint2']} Sprint 2).", y)
    repo_link = link(REPO_URL, "github.com/mmustafasenoglu/movie-theater-ticket-selling-system")
    if MERGED:
        repo_status = (f"Sprint 2 was merged into main on {long_date(GH['merged_date'])} through "
                       f"{link(GH['pr_url'], 'its pull request')}, reviewed by {GH['reviewed_by']}.")
    elif GH["pr_url"]:
        repo_status = f"Sprint 2 is in {link(GH['pr_url'], 'an open pull request')}; it has not been reviewed or merged yet."
    elif GH["sprint2_pushed"]:
        repo_status = "Branch sprint2 is on GitHub; no pull request has been opened yet."
    else:
        repo_status = (f"<b>Status on {long_date(STATUS['report_date'])}:</b> the Sprint 2 commits are on the local "
                       f"branch sprint2 only. GitHub main is still at the Sprint 1 commit {GH['main_commit']}; "
                       "there is no pull request and no review yet.")
    y = draw_p(c, f"<b>Repository:</b> {repo_link}. {repo_status}", y, style=SMALL)
    assert y > 50, f"Page 4 overflow: {y}"
    c.showPage()

    # Page 5: review and retrospective.
    y = header(c, 5, "Sprint review and retrospective")
    y = draw_section(c, "7. Sprint review", y)
    if MERGED:
        y = draw_p(c, f"<b>Completed:</b> {', '.join(BOARD['done_sprint2'])} met the Definition of Done "
                      f"({COMPLETED_SP} of 13 SP). The Sprint 1 tests still pass.", y)
    else:
        y = draw_p(c, f"<b>Done as of {long_date(STATUS['report_date'])}: 0 of 13 SP.</b> US4 and US5 are implemented, "
                      "integrated with the Sprint 1 seat map and pass their 13 acceptance tests, but they are not Done: "
                      "the code has not been pushed, reviewed or merged (task T5 on both cards).", y)
    y = draw_p(c, "<b>Demo (pages 13-14, local build):</b> the customer opens <i>The Last Orbit</i> and picks A6 and B1. "
                  "A2 (held) and A3 (taken) come from the Sprint 1 sample data; Sprint 2 does not take payments or "
                  "issue tickets. After name and e-mail, the page shows Booking #4, Pending, seats A6 and B1, total "
                  "360 TL and the hold end time; the seat map then shows both seats as held.", y)
    if not MERGED:
        y = draw_p(c, "<b>Still open:</b> push branch sprint2, open the pull request, human review and merge "
                      "(US4-T5, US5-T5), then move both cards to Done - Sprint 2.", y)
    y -= 4
    y = draw_section(c, "8. Sprint retrospective", y)
    y = draw_p(c, "<b>Worked well:</b> Writing each acceptance criterion as a test made BR1-BR3 concrete and caught edge cases (duplicate seats, past screenings). "
                  "Keeping the Sprint 1 schema meant no migration was needed.", y)
    y = draw_p(c, "<b>Needs improvement:</b> Sprint 2 started late and runs only four days. Integration was left to "
                  "the end: the code stayed on one laptop, so the burndown stayed flat and there was no review time.", y)
    y = draw_table(c, [
        ["Action for Sprint 3", "Owner / timing"],
        ["Start Sprint 3 planning (US6, US7) on the first day after this submission.", "Both / Sprint 3 day 1"],
        ["Open a pull request per story as soon as its tests pass, not at the end.", "Muhammet Mustafa / Sprint 3"],
        ["Add a burndown row every sprint day from the board.", "Süleyman Efe / daily"],
    ], [352, 159], y)
    y = draw_section(c, "Were the Sprint 1 actions applied?", y)
    y = draw_table(c, [
        ["Sprint 1 action", "Applied?", "Evidence"],
        ["Record progress on the board during the sprint", "Partly",
         "Planning, tasks and refinement recorded on 26 Dec; status comments on US4/US5 and a burndown check on 27 Dec"],
        ["Use the shared repository from planning; working build before Done",
         "Yes" if MERGED else "No",
         "sprint2 merged into main through a reviewed PR" if MERGED else
         f"sprint2 was not pushed to GitHub by {long_date(STATUS['report_date'])}; Done is held back until review and merge"],
        ["Acceptance check per story; capture demo evidence during the sprint", "Yes",
         "One test class per story; demo screenshots taken on 26 Dec"],
    ], [196, 52, 263], y, font_size=7.9, padding=5)
    assert y > 50, f"Page 5 overflow: {y}"
    c.showPage()

    ssd_notes = [
        ("ssd-us1.png", "SSD 1  /  US1 View movie list", "Sprint 1. Only movies with future screenings are shown."),
        ("ssd-us2.png", "SSD 2  /  US2 View screenings", "Sprint 1. Future showtimes, or an empty / not-found result."),
        ("ssd-us3.png", "SSD 3  /  US3 View seat map", "Sprint 1. The map distinguishes free, held and taken seats."),
        ("ssd-us4.png", "SSD 4  /  US4 Select and hold seats",
         "Sprint 2. holdSeats succeeds only if every selected seat is still free (BR2); otherwise the refreshed map is shown."),
        ("ssd-us5.png", "SSD 5  /  US5 Create a booking",
         "Sprint 2. In the implementation holdSeats and createBooking are one request (POST /bookings)."),
    ]
    page = 6
    for filename, title, note in ssd_notes:
        image_page(c, page, title, DIAGRAMS / filename, note=note)
        page += 1
    image_page(c, page, "Design class diagram  /  Sprint 1 + Sprint 2 increment", DIAGRAMS / "design-class.png",
               size=A3, note="BookingController is the system-operation controller (GRASP Controller). "
                             "Payment, Booking.confirm()/expire() and Ticket.issue()/release() belong to Sprint 3 (US6, US7).")
    page += 1
    image_page(c, page, f"Trello board  /  {BOARD['checked_at']}", ROOT / BOARD["screenshot"],
               size=landscape(A3), note=("US4 and US5 In Progress with 4/5 tasks and a status comment; "
                                         "Done - Sprint 2 is empty; Sprint 1 cards remain in Done - Sprint 1."
                                         if not MERGED else "Board after the Sprint 2 merge."))
    page += 1
    image_page(c, page, "Working increment  /  Seat selection", ROOT / "docs" / "demo" / "sprint2-seat-selection.png",
               size=landscape(A3), note="A6 and B1 selected (orange); A2 held and A3 sold by sample data; total 360 TL.")
    page += 1
    image_page(c, page, "Working increment  /  Booking created", ROOT / "docs" / "demo" / "sprint2-booking-created.png",
               size=landscape(A3), note="Booking #4 is Pending; A6 and B1 now show as held for other customers.")

    c.save()
    return OUTPUT


if __name__ == "__main__":
    print(build())

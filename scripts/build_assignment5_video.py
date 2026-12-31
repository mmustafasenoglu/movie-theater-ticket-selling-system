"""Build a narrated 5-10 minute demo from actual Selenium screenshots and test results.

The video is an edited walkthrough; the UI images were captured by Selenium tests.
Run `mvn test > output/demo/maven_test_run.log 2>&1` first.
"""

from __future__ import annotations

import json
import math
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
TEMP = ROOT / "tmp/assignment5/video"
OUTPUT = ROOT / "output/demo/assignment5_mvp_walkthrough.mp4"
IMAGES = ROOT / "docs/assignment5/demo"
FONT = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
BOLD = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")

# Narration describes verified local behavior. Board and release status remain explicit.
SLIDES = [
    ("Final MVP · Sprint 3", "Single Java application | US1–US7 | No real payment",
     "01-seat-map.png",
     "This is the final movie theater ticket system MVP for C S E three oh five. The customer can browse movies, choose a future screening, inspect available seats, create a ten minute booking hold, and complete a simulated payment. The application then issues a ticket. This video uses screenshots captured by Selenium from the running application, together with output from an actual Maven test run."),
    ("Project continuity", "Sprint 1 browsing → Sprint 2 holds → Sprint 3 checkout",
     "../velocity.png",
     "The project builds on the previous two increments. Sprint one delivered the movie list, future showtimes, and seat map. The supplied Sprint two source implemented seat selection and pending bookings. Sprint three adds demo payment and the expiry of unpaid bookings. The shared Trello board was checked on December thirtieth: Sprint two still had zero Done points. Its thirteen points carry into Sprint three alongside seven new points."),
    ("Browse movies", "Only films with upcoming screenings appear",
     "01-seat-map.png",
     "The first step is the catalog. The sample data includes two films with future screenings and one film with only a past screening. The web page shows only the two upcoming films. The Selenium test checks both the successful case, a visible upcoming film, and the unsuccessful case, the past only film being absent from the catalog."),
    ("Choose a showtime", "Future date, cinema, hall and base price",
     "01-seat-map.png",
     "After selecting The Last Orbit, the customer sees two future showtimes. Each choice shows its date, cinema, auditorium and starting ticket price. A past showtime in the database is excluded. The integrated browser test verifies this positive and negative behavior before moving on to the selected screening's seat map."),
    ("Inspect and select seats", "Free is selectable; Held and Taken are unavailable",
     "01-seat-map.png",
     "The seat map displays each row and seat number. Free seats are buttons; seats already held or taken are shown but cannot be selected. The customer can select from one to six seats. The business rule unit tests cover both boundary values, zero and seven seats, duplicate seats and invalid customer input. A concurrency check sends eight booking requests for one seat; exactly one succeeds."),
    ("Create a Pending booking", "Hold expires after ten minutes",
     "02-pending-booking.png",
     "The customer enters a name and a valid email address, then creates a booking. This example holds seat A six. The booking summary displays Pending status, the selected seat, total price and expiry time. A hold belongs to one screening and its seats must be in that auditorium. If an email address is invalid, the browser displays an error without making a booking."),
    ("Failed demo payment", "Failure is recorded; active hold remains retryable",
     "03-payment-failed.png",
     "For a negative checkout scenario, the demo offers a simulated failure checkbox. When selected, the payment attempt fails and the web page displays a clear error. The booking stays Pending and the active hold remains available for a retry until its ten minute deadline. The payment gateway is replaced by a Mockito test double in unit tests, so no external provider is contacted."),
    ("Successful demo payment", "Booking Confirmed · Tickets Issued · Seat Taken",
     "04-confirmed-ticket.png",
     "The customer can retry the same active booking with a successful demo payment. The booking changes to Confirmed, the held ticket becomes Issued, and the seat map marks that seat Taken. The payment record and booking state change in one SQLite transaction. The user interface shows the seat label and total price. No card information is entered and no real payment is collected."),
    ("Expired unpaid booking", "Late checkout is refused; seats return to Free",
     "05-expired-hold.png",
     "The other important negative path is expiry. Once the ten minute hold reaches its deadline, an unpaid Pending booking changes to Expired and its Held tickets change to Released. The seat becomes Free for another customer. A payment attempt after that time is rejected. The browser test forces the expiry time into the past and verifies the status and refreshed seat map."),
    ("Unit and system testing", "JUnit 5 · Mockito · Selenium WebDriver",
     "TEST_RESULTS",
     "The preceding clip shows actual Chrome frames captured during the Selenium tests. This terminal segment replays the output in arrival order from the same Maven test execution. The suite ran fourteen tests with zero failures and zero errors. J Unit five checks valid, invalid and boundary inputs. Mockito isolates the payment authorization dependency. Selenium checks the customer flow, failed payment, expired hold, input validation, and a markup security case."),
    ("Measured quality checks", "Eight-way seat conflict · p95 response time · markup safety",
     "../sprint3_burndown.png",
     "Beyond functional tests, the eight-way concurrency test verifies that only one customer can hold a contested seat. Thirty local catalog, showtime and seat-map requests produced a ninety fifth percentile response time of two milliseconds in the latest run, under the one second criterion. A Selenium security check enters an HTML image tag as a customer name and confirms its script does not execute."),
    ("Submission status", "PR merged; release prepared",
     "../velocity.png",
     "The runnable Maven application, automated tests, editable diagrams, PDF report and user manual are prepared. The shared Trello board was checked on December thirtieth. Sprint two still had zero Done points and the Sprint three stories were in progress at that check. Pull request one was merged on December thirty first. This assignment was completed by Mustafa; no second developer review is claimed. The report and repository record the verified release status."),
]


def run(*args: str, **kwargs) -> None:
    subprocess.run(args, check=True, **kwargs)


def font(size: int, bold: bool = False):
    return ImageFont.truetype(str(BOLD if bold else FONT), size)


def wrap(draw: ImageDraw.ImageDraw, text: str, face, width: int) -> list[str]:
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=face) > width and current:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def terminal_events() -> list[dict]:
    path = ROOT / "output/demo/maven_test_timeline.json"
    return json.loads(path.read_text())


def terminal_excerpt(elapsed: float | None = None) -> str:
    events = terminal_events()
    lines = [event["line"] for event in events
             if elapsed is None or event["seconds"] <= elapsed]
    selected = [line for line in lines if line.startswith("[INFO] ---") or
                "Running edu.adu" in line or "Tests run:" in line or
                "NFR-PERF" in line or "BUILD SUCCESS" in line or "BUILD FAILURE" in line]
    return "\n".join(["$ mvn test", *selected[-14:]])


def slide(index: int, title: str, subtitle: str, image_name: str, narration: str,
          terminal_elapsed: float | None = None, filename: str | None = None) -> Path:
    canvas = Image.new("RGB", (1280, 720), "#0b1018")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1280, 10), fill="#e9a06e")
    draw.text((52, 36), "CSE305 · MOVIE THEATER MVP", font=font(19, True), fill="#e9a06e")
    draw.text((52, 74), title, font=font(45, True), fill="#edf2f8")
    draw.text((54, 137), subtitle, font=font(22), fill="#aab8c9")
    draw.rounded_rectangle((44, 188, 1236, 660), radius=18, fill="#141e2b", outline="#304356", width=2)
    if image_name == "TEST_RESULTS":
        draw.text((72, 215), "Recorded Maven / Selenium run · 30 Dec 2026", font=font(24, True), fill="#edf2f8")
        if terminal_elapsed is not None:
            draw.text((945, 220), f"source t = {terminal_elapsed:04.1f}s", font=font(16), fill="#aab8c9")
        for row, line in enumerate(terminal_excerpt(terminal_elapsed).splitlines()):
            color = "#8fe1b3" if "BUILD SUCCESS" in line or "Tests run: 14" in line else "#c8d5e4"
            draw.text((72, 260 + row * 25), line[:115], font=font(16), fill=color)
    else:
        path = (IMAGES / image_name).resolve()
        with Image.open(path) as source:
            source = source.convert("RGB")
            shown = ImageOps.contain(source, (720, 410), Image.Resampling.LANCZOS)
            canvas.paste(shown, (65 + (720 - shown.width) // 2, 219 + (410 - shown.height) // 2))
        draw.line((810, 217, 810, 629), fill="#304356", width=2)
        body = narration.split(". ", 1)[-1]
        lines = wrap(draw, body, font(23), 375)
        for row, line in enumerate(lines[:14]):
            draw.text((842, 238 + row * 30), line, font=font(23), fill="#d5e0ea")
    draw.text((52, 683), f"{index + 1:02d} / {len(SLIDES):02d}", font=font(17, True), fill="#aab8c9")
    draw.text((1070, 683), "DEMO · NO REAL PAYMENT", font=font(14, True), fill="#aab8c9")
    target = TEMP / (filename or f"slide-{index:02d}.png")
    canvas.save(target)
    return target


def duration(path: Path) -> float:
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nokey=1:noprint_wrappers=1", str(path)], text=True)
    return float(result.strip())


def build() -> Path:
    TEMP.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    segments = []
    for index, (title, subtitle, image_name, narration) in enumerate(SLIDES):
        image = slide(index, title, subtitle, image_name, narration)
        script = TEMP / f"narration-{index:02d}.txt"
        script.write_text(narration)
        voice = TEMP / f"narration-{index:02d}.aiff"
        run("say", "-v", "Samantha", "-r", "125", "-f", str(script), "-o", str(voice))
        seconds = max(30.0, duration(voice) + 1.5)
        segment = TEMP / f"segment-{index:02d}.mp4"
        if image_name == "TEST_RESULTS":
            source_seconds = terminal_events()[-1]["seconds"]
            count = math.ceil(seconds)
            for second in range(count):
                elapsed = source_seconds * second / max(1, count - 1)
                slide(index, title, subtitle, image_name, narration, elapsed,
                      f"test-frame-{second:03d}.png")
            run("ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i",
                str(TEMP / "test-frame-%03d.png"), "-i", str(voice), "-t", f"{seconds:.3f}",
                "-vf", "fps=24", "-af", "apad", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", str(segment))
        else:
            run("ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "24", "-i", str(image),
                "-i", str(voice), "-t", f"{seconds:.3f}", "-af", "apad", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-b:a", "128k", "-movflags", "+faststart", str(segment))
        segments.append(segment)
        if image_name == "05-expired-hold.png":
            segments.append(ROOT / "output/demo/selenium_browser_execution.mp4")
        print(f"{index+1:02d}/{len(SLIDES)} {title}: {seconds:.1f}s", flush=True)
    listing = TEMP / "segments.txt"
    listing.write_text("".join(f"file '{segment}'\n" for segment in segments))
    run("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
        "-c", "copy", "-movflags", "+faststart", str(OUTPUT))
    print(f"Video duration: {duration(OUTPUT):.1f}s")
    return OUTPUT


if __name__ == "__main__":
    print(build())

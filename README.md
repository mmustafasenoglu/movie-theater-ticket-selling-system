# Movie Theater Ticket Selling System — Sprint 1

This is the read-only Sprint 1 increment for the two-person CSE305 Agile project. It follows the previously submitted domain model and Agile project plan.

## Sprint goal and scope

Customers can browse movies with future screenings (US1, 2 SP), view a selected movie's future showtimes (US2, 3 SP), and inspect the selected screening's auditorium seat map (US3, 5 SP). The seat map distinguishes **free**, **held**, and **taken** seats. Sprint 1 has 10 story points.

Seat selection, ten-minute holds, bookings, payment, and ticket issuance are planned for Sprint 2. The `Booking` and `Ticket` tables here provide read-only sample statuses for the seat map; the app does not offer booking actions.

## Run locally

Requires Python 3.10 or newer. No third-party packages are needed.

```bash
python3 app.py
```

Open <http://127.0.0.1:8000>. On the first run the app creates `data/theater.sqlite3` with sample movies, screenings, halls, seats, and sample ticket statuses. To refresh demo dates later, stop the app, delete only `data/theater.sqlite3`, and restart it.

To change the port or database path:

```bash
PORT=8080 THEATER_DB_PATH=/tmp/theater-demo.sqlite3 python3 app.py
```

## Sprint 1 API

| Endpoint | Result |
| --- | --- |
| `GET /movies` | Movies with at least one future screening; title, duration, age rating |
| `GET /movies/{id}/screenings` | Future showtimes with date/time, cinema, hall, base price |
| `GET /screenings/{id}/seats` | Read-only seat map by row/number and free, held, taken status |

The SQLite schema keeps the earlier domain relationships: Cinema → Auditorium → Seat; Movie and Auditorium → Screening; Customer and Screening → Booking; Booking and Seat → Ticket.

## Assignment #3 artifacts

- [Sprint 1 submission report source](docs/assignment3_sprint1.md)
- [Supplementary SSDs and design class diagram](docs/diagrams/README.md)
- [Demo screenshot showing free, held, and taken seats](docs/demo/sprint1-seat-statuses.png)
- [Current Trello board screenshot with completed Sprint 1 cards](docs/demo/sprint1-board-complete.png)
- [Submission PDF](output/pdf/assignment3_sprint1.pdf)

The Assignment #3 Agile option requires the working increment, sprint review, and retrospective. The diagrams are included as supplementary material from the team's notes. The report records the 13 December Trello completion and the remaining course submission step.

Public GitHub repository: <https://github.com/mmustafasenoglu/movie-theater-ticket-selling-system>.

## Verify

```bash
python3 -m unittest discover -s tests -v
```

The integration tests cover the three Sprint 1 acceptance criteria, the expired sample hold, separate auditoriums, unknown IDs, and the served web page.

The PDF can be rebuilt with `pip install reportlab pillow` followed by `python3 scripts/build_assignment_pdf.py` on macOS. The report content is also available in `docs/assignment3_sprint1.md`; the diagrams are editable Mermaid files in `docs/diagrams/`.

## Planned task ownership and tracking

- The submitted Sprint 1 plan assigns domain data and read-only API endpoints to Muhammet Mustafa Şenoğlu.
- It assigns the movie list, screening list, seat map, and user-facing checks to Süleyman Efe Kazan.
- [Original shared sprint board](https://trello.com/b/7FKvxjna/movie-theater-ticket-selling-system-sprint-board)

The code in this repository is the Sprint 1 working increment. The planned ownership above does not assert who authored the current files. On 13 December 2026, Efe checked the four EK items and moved US1–US3 to Done on the original shared Trello board; all three story checklists are complete.

# Movie Theater Ticket Selling System

**CSE305 Assignment #3 - Agile Process, Sprint #1**

**Team:** Muhammet Mustafa Şenoğlu (231805041), Süleyman Efe Kazan (231805054)
**Submission deadline:** 15 December 2026, 23:59 (Europe/Istanbul)

This report continues the submitted domain model (Assignment #1) and Agile project plan (Assignment #2). It follows **Option B** of Assignment #3. The three SSDs and design class diagram in `docs/diagrams/` are supplementary artifacts from the team's additional notes; they do not replace the Agile deliverables.

## 1. Sprint goal

Enable a customer to browse movies with upcoming screenings, view a chosen movie's future showtimes, and inspect a read-only seat map for a chosen screening. This is a working, integrated Sprint 1 increment and the first step toward the end-to-end ticket-purchase MVP planned for Sprint 2.

The planning baseline was 24 November to 7 December 2026, two weeks, with **10 story points**. The final Assignment #3 due date is 15 December 2026.

## 2. Sprint backlog

| Story | User value | SP | Acceptance criteria |
| --- | --- | ---: | --- |
| US1 - View movie list | Choose what to watch | 2 | Show title, duration, and age rating; list only movies with future screenings. |
| US2 - View screenings of a movie | Pick a suitable showtime | 3 | Show future screenings of the selected movie with date/time, cinema, hall, and base price; hide past screenings. |
| US3 - View seat map of a screening | Understand seat availability | 5 | Show the selected auditorium's seats by row and number; distinguish free, held, and taken seats. |

**Total: 10 SP.** Seat selection, ten-minute holds, booking, and payment remain in later sprints as stated in Assignment #2.

## 3. Tasks and planned ownership

| Story/task | Technical task | Planned owner |
| --- | --- | --- |
| US1-T1 | Create Movie table and sample movie data | Muhammet Mustafa |
| US1-T2 | Implement `GET /movies` | Muhammet Mustafa |
| US1-T3 | Build the Movie List page | Süleyman Efe |
| US2-T1 | Create Cinema, Auditorium, and Screening tables | Muhammet Mustafa |
| US2-T2 | Implement `GET /movies/{id}/screenings` | Muhammet Mustafa |
| US2-T3 | Show screenings on the movie detail view | Süleyman Efe |
| US3-T1 | Create Seat table and seed auditorium seats | Muhammet Mustafa |
| US3-T2 | Implement `GET /screenings/{id}/seats` | Muhammet Mustafa |
| US3-T3 | Build the seat-map grid | Süleyman Efe |
| US3-T4 | Verify held/taken seats are displayed as unavailable | Süleyman Efe |

The table records the **planned assignments from Assignment #2**, not a claim about who authored each current file. Actual code contribution should be confirmed by the team.

## 4. Trello tracking

Original shared board used in the earlier submission: <https://trello.com/b/7FKvxjna/movie-theater-ticket-selling-system-sprint-board>

As checked on 13 December 2026, US1–US3 are all in **Done - Sprint 1** on the original board. Their Tasks checklists show US1 **3/3**, US2 **3/3**, and US3 **4/4** completed. Trello's activity log records Efe Kazan checking the four EK items and moving all three cards from In Progress to Done at about 13:50 (Europe/Istanbul). The **Sprint Review & Retrospective** list contains a factual review draft, a retrospective draft, and the working-increment/submission handoff with the private GitHub link. These board actions record task completion; they do not establish who authored each code file.

## 5. Working increment and evidence

The local web app contains:

- A SQLite schema consistent with the nine domain concepts from Assignment #1: Customer, Movie, Cinema, Auditorium, Seat, Screening, Booking, Ticket, and Payment. `Booking` and `Ticket` sample records support the read-only seat states; customer purchase actions are not part of Sprint 1.
- Three read-only API endpoints matching the Sprint 1 technical plan.
- Movie, screening, and seat-map screens, with sample data and visible free/held/taken states.
- A `README.md` with run and test commands.

Start the app with `python3 app.py` and open <http://127.0.0.1:8000>. Run `python3 -m unittest discover -s tests -v` for the integration checks. On 12 December 2026, **5 of 5 tests passed**. The movie-to-screening-to-seat-map flow was also inspected in a browser. The saved [demo screenshot](demo/sprint1-seat-statuses.png) shows the selected movie, its future showtimes, and free, held, and taken seats. It was captured with a fresh sample database so the temporary hold was still active. The code and artifacts are in the [private GitHub repository](https://github.com/mmustafasenoglu/movie-theater-ticket-selling-system), published on 13 December 2026. Trello completion was recorded on 13 December; the course submission remains open.

## 6. Sprint review - factual draft

**Planned:** US1 (2 SP), US2 (3 SP), and US3 (5 SP), with an integrated read-only browsing increment.

**Observed in the local increment:** The movie list excludes films without future screenings; selecting a movie shows future screening times, cinema, hall, and base price; selecting a screening displays its auditorium's seats and the three required statuses. Five integration tests passed and the browser flow rendered as expected.

**Board outcome:** Efe marked the four EK checklist items complete and moved US1–US3 to Done on 13 December 2026. All 10 planned story points are represented by those three completed cards. The retrospective text below remains a draft for the team to confirm before submission.

## 7. Sprint retrospective - draft for team confirmation

**What worked:** The earlier domain model and backlog gave a clear scope for the first increment. Read-only endpoints let the team validate US1-US3 before implementing purchase flows.

**What needs improvement:** Progress on the original shared Trello board, the GitHub repository, and demo evidence were recorded late, leaving less time for team review.

**Actions for Sprint 2:**

1. Record technical progress on the original shared board during the sprint and keep acceptance criteria aligned with the submitted plan (Muhammet Mustafa, during Sprint 2).
2. Use the shared repository from sprint planning onward and review each story through a working build before moving it to Done (both team members, at the start of Sprint 2).
3. Add a short acceptance check for each new story and record demo evidence during the sprint rather than only near submission (Süleyman Efe, during Sprint 2).

The team should confirm or adjust these retrospective observations before submission. They are based on the current artifacts and workflow, not on an unrecorded team meeting.

## 8. Supplementary diagrams

The diagrams in `docs/diagrams/` include black-box SSDs for US1-US3 and a full-project design class diagram. The class diagram preserves the nine Assignment #1 domain classes and their multiplicities. Operations for booking, ticket, and payment are proposed for later sprints; they are not presented as completed Sprint 1 code.

# Movie Theater Ticket Selling System - Final MVP

CSE305 Agile project, Sprint 1-3. The single runnable Java application serves the movie catalog, future showtimes, seat map, 10-minute seat holds, Pending bookings, demo payment, issued tickets, and expiry of unpaid holds. **No real money or card data is used.**

## Requirements

- JDK 17 or newer and Maven 3.9 or newer
- Google Chrome for Selenium system tests (Selenium Manager supplies the matching driver)

## Build and run

```bash
mvn clean package
java --enable-native-access=ALL-UNNAMED -jar target/movie-theater-1.0.jar
```

Open http://127.0.0.1:8000. Set `PORT=8080` and/or `THEATER_DB_PATH=/path/to/theater.sqlite3` before the `java` command if needed. The default database is `data/theater.sqlite3`. The first run seeds sample movies, screenings, and free/held/taken seats. The existing Sprint 2 SQLite schema is retained and gains a `payment` table. To refresh demo showtimes later, stop the app and delete only the demo database file.

## Test

```bash
mvn test
```

JUnit 5 tests cover booking rules and payment decisions, Mockito isolates the demo gateway, Selenium WebDriver exercises the web UI, and integrated checks cover concurrent seat requests and two non-functional criteria. Tests use temporary databases; they do not modify the demo data.

## Customer flow

1. Choose a movie and future showtime.
2. Select 1-6 free seats and enter a name and e-mail.
3. Create a Pending booking. The seats are held for 10 minutes.
4. Complete the **demo** payment. Success confirms the booking and issues tickets. A simulated failure keeps the active hold for retry. Unpaid expired bookings release seats.

See [the short user manual](docs/assignment5/user_manual.md) for screenshots and error cases.

## API

| Method and path | Result |
| --- | --- |
| `GET /movies` | Movies with future screenings |
| `GET /movies/{id}/screenings` | Future showtimes |
| `GET /screenings/{id}/seats` | Free, held, taken seat map |
| `POST /bookings` | Pending booking with 10-minute hold; body `{screeningId,seatIds,fullName,email}` |
| `GET /bookings/{id}` | Booking status, customer, tickets and total |
| `POST /bookings/{id}/payments` | Demo payment; body `{"method":"demo"}` |

Add `"simulateSuccess":false` to the payment request to exercise a failed attempt. The app never accepts card details.

## Assignment evidence

The Assignment #5 report, test plan, test cases, defect log, traceability matrix, diagrams, charts, Trello screenshot and demo video are under `docs/assignment5/` and `output/`. The video includes actual Chrome frames captured during Selenium execution and a time-ordered display of the Maven test output. The final source release is tagged `v1.0`. Sprint 2 source was imported from the team's submitted ZIP on 30 December 2026; earlier submission artifacts remain in `docs/`.

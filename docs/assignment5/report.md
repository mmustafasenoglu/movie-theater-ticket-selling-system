# Movie Theater Ticket Selling System - Assignment #5 / Agile Sprint #3

**Team:** Muhammet Mustafa Şenoğlu (231805041), Süleyman Efe Kazan (231805054)

**Due:** 12 January 2027, 23:59 (Europe/Istanbul)

**Repository:** https://github.com/mmustafasenoglu/movie-theater-ticket-selling-system

**Merged pull request:** https://github.com/mmustafasenoglu/movie-theater-ticket-selling-system/pull/1

**Board:** https://trello.com/b/7FKvxjna/movie-theater-ticket-selling-system-sprint-board (private; screenshot attached)

**Evidence status:** The integrated Maven build passed 14 tests on 31 December 2026. PR #1 was merged into main on 31 December. A second developer review was not recorded; this submission was completed by Muhammet Mustafa. The board was last verified with four stories In Progress on 30 December; Sprint 3 Done remains unverified until the board is updated. The final `v1.0` release tag identifies the GitHub source.

## 1. Backlog refinement and MVP scope

The submitted Sprint 1 report documents US1-US3 as Done (10 SP). The supplied Sprint 2 source and report show US4 (8 SP) and US5 (5 SP) implemented locally, with tests, but their 27 December board snapshot recorded 0 of 13 SP Done because review and merge remained open. The shared Trello board was checked again on 30 December: US4 and US5 were still In Progress and Done - Sprint 2 was empty. Thus **Sprint 2 has 0 verified Done SP as of 30 December**, while its code is carried into the final increment. The board has no separately recorded 29 December review outcome, so that event is not invented.

The MVP comprises US1-US7: browse movies, choose a showtime, inspect seats, select and hold seats, create a Pending booking, complete a simulated payment with issued tickets, and release unpaid expired holds. US8-US14 remain outside the MVP. Real payment, authentication, cancellation, and administrative screens are excluded; they are not needed to demonstrate a safe classroom purchase flow.

| Story | SP | Scope and current local result |
| --- | ---: | --- |
| US1-US3 | 10 | Sprint 1 browsing, completed in the previous submission |
| US4 | 8 | Seat selection and 10-minute hold; imported Sprint 2 behavior preserved in the final app |
| US5 | 5 | Pending booking for 1-6 same-hall seats; imported Sprint 2 behavior preserved |
| US6 | 5 | Demo payment success/failure, Confirmed booking, Issued tickets; implemented locally |
| US7 | 2 | Expire unpaid holds, release tickets, reject late payment; implemented locally |

**Sprint goal:** deliver one runnable MVP that carries the customer from catalog to issued ticket, handles failed payments without losing an active hold, and automatically releases unpaid expired holds.

**Capacity decision:** US6+US7 add 7 SP of new functionality, under Sprint 1's observed 10 SP. US4+US5 carry 13 SP into Sprint 3 because they were not Done on the checked board. Their code was already implemented in the supplied source, so the remaining work was integration and release. The Sprint 3 board and burndown track **20 SP total** (13 carried + 7 new), without treating the 13 SP as new development effort.

## 2. Sprint backlog and tasks

| Story | Acceptance criteria | Planned technical tasks and owner |
| --- | --- | --- |
| US6 - Pay for a booking (5 SP) | Active Pending booking accepts the demo payment method. Success records payment, changes booking to Confirmed, changes Held tickets to Issued, and shows total and seat labels. Failure records a Failed payment and allows retry before expiry. Expired or already confirmed bookings cannot be paid. | Payment storage, atomic confirmation, demo checkout UI and tests (Muhammet Mustafa). |
| US7 - Expire unpaid bookings (2 SP) | Once `expiresAt` is reached, a Pending booking becomes Expired and its Held tickets become Released. Seats return to free; a late payment is rejected. Confirmed bookings remain confirmed. | Expiry transaction, seat-map refresh, boundary and browser checks (Muhammet Mustafa). |
| Carried review of US4/US5 (13 SP) | Review imported hold/booking behavior, fix defects, publish and merge, and update Trello according to the team's Definition of Done. | Muhammet Mustafa; PR #1 was merged on 31 December, while the board remains a separate record. |

The supplied Sprint 2 implementation came from the earlier team submission. Muhammet Mustafa integrated the final Java MVP, tests and release evidence for this assignment. No second developer review is claimed.

## 3. Final increment and design

The active MVP is a Java 17-compatible Maven application. One server serves the existing Sprint 1-2 web UI, persists data in SQLite, and adds Sprint 3 payment and expiry behavior. It keeps the Sprint 2 API shape for the catalog, showtimes, seats, `POST /bookings`, and `GET /bookings/{id}`. Sprint 3 adds `POST /bookings/{id}/payments` with `{ "method": "demo" }`. Setting `simulateSuccess` to false exercises a failed attempt without a real charge. No card fields or external payment service are used.

The Payment table is added to the existing nine-concept schema. Booking and ticket updates are atomic. A write transaction serializes competing holds, and the HTTP server allows a backlog of 64 connections. Expiry is checked on booking, seat-map and payment access; the previously held seat becomes free even without an external scheduler. The final SSDs for US6-US7 and the updated implementation/domain class diagram are in `docs/diagrams/` beside US1-US5.

**Installation:** JDK 17+, Maven 3.9+, Chrome for Selenium tests. Run `mvn clean package`, then `java --enable-native-access=ALL-UNNAMED -jar target/movie-theater-1.0.jar` and open http://127.0.0.1:8000. Run `mvn test` for unit and system tests. The short user manual is `docs/assignment5/user_manual.md`.

## 4. Test plan

| Item | Plan |
| --- | --- |
| Scope | US1-US7 customer flow, booking/payment/expiry rules, two non-functional requirements |
| Levels | JUnit 5 unit tests; Mockito-isolated payment gateway; integrated HTTP concurrency/performance checks; Selenium Chrome system tests |
| Environment | macOS, JDK 25 running Java 17 target bytecode, Maven 3.9.12, Chrome 158, SQLite temporary databases, loopback HTTP |
| Responsibilities | Muhammet Mustafa - integration, unit, Selenium, performance and security checks. The automated run was executed locally. No second developer review is evidenced. |
| Pass/fail | All automated assertions pass; 8 concurrent holds yield exactly one 201 and seven 409 responses; p95 of 30 local browse requests is below 1000 ms; untrusted name markup executes zero scripts in Chrome. Any failure blocks a claim of a passing build. |

JUnit 5 cases test valid, invalid and boundary values: 1 and 6 seats accepted; 0, 7 and duplicate seats rejected; invalid e-mail/name/type rejected; future screening and hold-expiry boundaries checked. Mockito substitutes the demo payment gateway and confirms it is never called for invalid payment methods or expired holds.

## 5. System test cases and actual results

The tests ran on the integrated Java web app with real browser interactions. `ST-01` to `ST-07` cover both successful and unsuccessful scenarios for every main story; some cases combine closely related steps in one Selenium run.

| ID | Story | Steps and test data | Expected result | Actual result | Status |
| --- | --- | --- | --- | --- | --- |
| ST-01 | US1 | Open catalog; inspect upcoming titles and the past-only movie | Upcoming titles shown; past-only movie absent | Two upcoming movies shown; past-only title absent | Pass |
| ST-02 | US2 | Select The Last Orbit; inspect showtimes | Two future showtimes; past showtime excluded | Two future showtimes shown | Pass |
| ST-03 | US3 | Inspect Hall 1 seat map; compare free, Held, Taken | Free seat selectable; Held/Taken unavailable | Free A6 button shown; Held/Taken rendered as unavailable | Pass |
| ST-04 | US4-US5 | Select A6; enter valid name and e-mail; create booking | Pending booking, Held seat, total, 10-minute expiry | Pending booking and held A6 displayed | Pass |
| ST-05 | US5 | Enter invalid e-mail; submit, then correct it | Validation error without booking; valid retry succeeds | E-mail error shown; corrected submission succeeded | Pass |
| ST-06 | US6 | Simulate failed demo payment, then retry success | Failure keeps Pending hold; retry confirms and issues ticket | Failed message; retry showed Confirmed, Issued, seat Taken | Pass |
| ST-07 | US7 | Set a created hold to an expired time, attempt payment | Expired booking, released seat, late payment refused | Expired displayed, A6 free, checkout refused | Pass |
| ST-08 | Security NFR | Enter `<img src=x onerror=window.__xss=1>` as customer name | Script never executes; name appears as text | `window.__xss` remained undefined | Pass |
| ST-09 | Concurrency | Eight parallel customers request the same seat | One success; seven conflicts | One 201 and seven 409 | Pass |
| ST-10 | Performance NFR | 30 loopback GET requests across catalog/showtimes/seat map | p95 below 1000 ms | p95 = 2 ms on the 31 December local run | Pass |

The Selenium class has five executable tests covering ST-01 to ST-08; ST-09 and ST-10 are integrated JUnit checks. Seven other JUnit tests cover isolated business rules and payment decisions. **14 tests passed** on 31 December 2026. See `target/surefire-reports/` after `mvn test` for machine-readable results. The performance result applies to this local environment, not production load.

## 6. Defect report

| ID | Description | Severity | Steps to reproduce | Status | Fix commit |
| --- | --- | --- | --- | --- | --- |
| DEF-01 | Supplied Sprint 2 Python server's 8-way race check can fail with a BrokenPipe transport error under simultaneous requests. | Medium | In the supplied ZIP, run `python3 -m unittest tests.test_sprint2.US4SelectAndHoldSeatsTests.test_two_customers_racing_for_one_seat_only_one_wins` on this machine. | Fixed in final Java server (connection backlog 64 and serialized booking transaction); eight-way integrated check passes. | `03bbc40` (merged PR #1) |
| DEF-02 | An expired hold could remain labeled Pending in the browser after a rejected checkout. | Medium | Create a hold, set `expires_at` to the past, click demo payment. | Fixed: the browser reloads the booking status and seat map; Selenium ST-07 passes. | `03bbc40` (merged PR #1) |

No defect is marked fixed without a passing regression check. Known product limits: bookings are unauthenticated demo records; payment is simulated; SQLite targets this small classroom workload.

## 7. Traceability matrix

| Story / requirement | Unit or integrated test | Selenium system case |
| --- | --- | --- |
| US1 catalog | Performance browse check | ST-01 |
| US2 showtimes | Performance browse check | ST-02 |
| US3 seat map | Performance browse check | ST-03 |
| US4 hold and no double booking | BookingRulesTest, ConcurrentBookingTest | ST-03, ST-04 |
| US5 Pending booking and validation | BookingRulesTest | ST-04, ST-05 |
| US6 payment and ticket issuance | PaymentServiceTest (Mockito) | ST-06 |
| US7 expiry and release | BookingRulesTest expiry boundary | ST-07 |
| NFR performance | NonFunctionalTest | ST-10 |
| NFR security | - | ST-08 |

## 8. Sprint review and project retrospective (local progress)

**Observed local review:** The Java MVP runs as a single product; Selenium traversed the catalog-to-ticket flow and error paths. The scope completed in code is US1-US7. Real payment, authentication, cancellation and administrative stories are excluded. Source was merged in PR #1 on 31 December. On 30 December the Trello board showed US4-US7 In Progress, 0 SP Done in Sprint 2 and 0 SP Done in Sprint 3. The release is technically complete; the board outcome is reported only as last observed. No Efe review is claimed.

**Whole-project retrospective:** Sprint 1 established a testable browsing baseline. Sprint 2 added hold and booking behavior but, according to the supplied 27 December report, its code remained on one laptop and review/merge was delayed. Sprint 3 adds explicit unit, browser, performance, and security checks, and publishes and merges the full increment in PR #1. Late integration was addressed by the merged build, but independent review was not performed for this submission.

**Sprint 2 improvement actions:** Acceptance checks and browser evidence were prepared locally. Early pull requests and daily burndown updates cannot be claimed from the supplied artifacts. The checked 30 December board state is reflected in the attached burndown and all-sprint velocity charts; later Sprint 3 dates remain blank until observed. The narrated demo includes actual Chrome frames recorded during Selenium execution, plus the time-ordered Maven test output. The browser capture is also provided as a separate clip for inspection.

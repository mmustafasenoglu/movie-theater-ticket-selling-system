# Supplementary UML diagrams

The submitted process model is Agile. The Assignment #3 PDF lists the Sprint 1 goal, backlog, tasks, Trello tracking, working increment, review, and retrospective under Option B. These diagrams are supplementary to that required Agile work, based on the team's additional notes.

## System sequence diagrams

Each SSD treats the whole movie theater system as a **black box**. The messages represent actor/system events, not internal API calls or objects.

- [US1 - View movie list](ssd-us1.png) ([editable source](ssd-us1.mmd))
- [US2 - View future screenings](ssd-us2.png) ([editable source](ssd-us2.mmd))
- [US3 - View seat map](ssd-us3.png) ([editable source](ssd-us3.mmd))
- [US4 - Select and hold seats](ssd-us4.png) ([editable source](ssd-us4.mmd)) — Sprint 2
- [US5 - Create a booking](ssd-us5.png) ([editable source](ssd-us5.mmd)) — Sprint 2
- [US6 - Demo payment and ticket issuance](ssd-us6.png) ([editable source](ssd-us6.mmd)) — Sprint 3
- [US7 - Expire unpaid hold](ssd-us7.png) ([editable source](ssd-us7.mmd)) — Sprint 3

## Design class diagram

- [Design class diagram of the Sprint 1 + Sprint 2 increment](design-class.png) ([editable source](design-class.mmd))
- [Final design class diagram of the Java MVP](design-class-final.png) ([editable source](design-class-final.mmd))

The earlier design class diagram refines the nine classes and multiplicities from Assignment #1. The final diagram updates those concepts for the Java Maven implementation: `TheaterServer` handles HTTP, `TheaterDatabase` owns SQLite transactions, `BookingRules` validates booking and expiry boundaries, and `PaymentService` authorizes the simulated payment. The nine domain concepts and their associations remain visible. Sprint 3 implements payment and unpaid-hold expiry.

Business constraints carried from the domain model:

1. Every ticket in a booking belongs to the booking's one screening.
2. A seat may have at most one active Held or Issued ticket for a screening.
3. A ticket's seat belongs to the auditorium hosting its screening.
4. Booking confirmation follows successful payment; unpaid bookings can expire.

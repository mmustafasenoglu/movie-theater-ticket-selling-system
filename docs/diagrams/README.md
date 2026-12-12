# Supplementary UML diagrams

The submitted process model is Agile. The Assignment #3 PDF lists the Sprint 1 goal, backlog, tasks, Trello tracking, working increment, review, and retrospective under Option B. These diagrams are supplementary to that required Agile work, based on the team's additional notes.

## System sequence diagrams

Each SSD treats the whole movie theater system as a **black box**. The messages represent actor/system events, not internal API calls or objects.

- [US1 - View movie list](ssd-us1.png) ([editable source](ssd-us1.mmd))
- [US2 - View future screenings](ssd-us2.png) ([editable source](ssd-us2.mmd))
- [US3 - View seat map](ssd-us3.png) ([editable source](ssd-us3.mmd))

## Design class diagram

- [Full-project design class diagram](design-class.png) ([editable source](design-class.mmd))

The design class diagram refines the nine classes and multiplicities from Assignment #1. Its operations are proposed design behavior for the full project. Only catalog, showtime, and seat-map reads are implemented in Sprint 1; booking, payment, and ticket state changes are future-sprint behavior.

Business constraints carried from the domain model:

1. Every ticket in a booking belongs to the booking's one screening.
2. A seat may have at most one active Held or Issued ticket for a screening.
3. A ticket's seat belongs to the auditorium hosting its screening.
4. Booking confirmation follows successful payment; unpaid bookings can expire.

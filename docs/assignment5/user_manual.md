# Movie Theater MVP - Short User Manual

## Start

Install JDK 17+ and Maven 3.9+. In the project directory run:

```bash
mvn clean package
java --enable-native-access=ALL-UNNAMED -jar target/movie-theater-1.0.jar
```

Open http://127.0.0.1:8000 in Chrome. The app seeds sample screenings on first run. It is a classroom demo and never accepts real card information.

## Browse and choose seats

1. Choose a movie in **Now showing** and a future time in **Showtimes**.
2. Read the seat legend. Free seats can be clicked; Held and Taken seats cannot.
3. Click 1-6 free seats. The selected labels and total price appear below the map.

![Seat map and selection](demo/01-seat-map.png)

## Create a booking

Enter a full name and a valid e-mail, then click **Hold seats & create booking**. A Pending booking appears with the selected seats, total and expiry time. Its seats are held for ten minutes. Invalid input shows a message; if another customer took a seat first, refresh the map and choose again.

![Pending booking](demo/02-pending-booking.png)

## Complete demo payment

Click **Complete demo payment** before the hold expires. Success changes the booking to Confirmed and the tickets to Issued; the seat map shows them as Taken. To see the failure path, check **Simulate a failed payment** first. The hold remains active for a retry until its expiry time.

![Failed attempt](demo/03-payment-failed.png)

![Confirmed ticket](demo/04-confirmed-ticket.png)

## Expired hold

An unpaid booking becomes Expired after its ten-minute deadline and the seats become Free again. A late payment is rejected.

![Expired hold](demo/05-expired-hold.png)

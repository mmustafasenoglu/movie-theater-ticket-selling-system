package edu.adu.cse305.theater;

import com.fasterxml.jackson.databind.JsonNode;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** SQLite storage shared by the Sprint 1-3 use cases. */
public final class TheaterDatabase {
    private final Path path;
    private final Clock clock;
    private final BookingRules rules;

    public TheaterDatabase(Path path, Clock clock, BookingRules rules) throws Exception {
        this.path = path;
        this.clock = clock;
        this.rules = rules;
        Files.createDirectories(path.toAbsolutePath().getParent());
        initialize();
    }

    private Connection open() throws SQLException {
        Connection db = DriverManager.getConnection("jdbc:sqlite:" + path.toAbsolutePath());
        try (Statement s = db.createStatement()) {
            s.execute("PRAGMA foreign_keys = ON");
            s.execute("PRAGMA busy_timeout = 5000");
        }
        return db;
    }

    private static String time(Instant instant) { return instant.truncatedTo(ChronoUnit.SECONDS).toString(); }
    private static Map<String, Object> map(Object... values) {
        Map<String, Object> result = new LinkedHashMap<>();
        for (int i = 0; i < values.length; i += 2) result.put((String) values[i], values[i + 1]);
        return result;
    }
    private static int lastId(Connection db) throws SQLException {
        try (Statement s = db.createStatement(); ResultSet r = s.executeQuery("SELECT last_insert_rowid()")) {
            return r.getInt(1);
        }
    }
    private static boolean exists(Connection db, String sql, Object... args) throws SQLException {
        try (PreparedStatement p = prepare(db, sql, args); ResultSet r = p.executeQuery()) { return r.next(); }
    }
    private static PreparedStatement prepare(Connection db, String sql, Object... args) throws SQLException {
        PreparedStatement p = db.prepareStatement(sql);
        for (int i = 0; i < args.length; i++) p.setObject(i + 1, args[i]);
        return p;
    }
    private static void execute(Connection db, String sql, Object... args) throws SQLException {
        try (PreparedStatement p = prepare(db, sql, args)) { p.executeUpdate(); }
    }

    private void initialize() throws SQLException {
        String[] schema = {
            "CREATE TABLE IF NOT EXISTS movie (id INTEGER PRIMARY KEY, title TEXT NOT NULL, duration_minutes INTEGER NOT NULL, age_rating TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS cinema (id INTEGER PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS auditorium (id INTEGER PRIMARY KEY, cinema_id INTEGER NOT NULL REFERENCES cinema(id), hall_name TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS seat (id INTEGER PRIMARY KEY, auditorium_id INTEGER NOT NULL REFERENCES auditorium(id), row_label TEXT NOT NULL, seat_number INTEGER NOT NULL, UNIQUE(auditorium_id,row_label,seat_number))",
            "CREATE TABLE IF NOT EXISTS screening (id INTEGER PRIMARY KEY, movie_id INTEGER NOT NULL REFERENCES movie(id), auditorium_id INTEGER NOT NULL REFERENCES auditorium(id), start_datetime TEXT NOT NULL, base_ticket_price REAL NOT NULL)",
            "CREATE TABLE IF NOT EXISTS customer (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE)",
            "CREATE TABLE IF NOT EXISTS booking (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customer(id), screening_id INTEGER NOT NULL REFERENCES screening(id), created_at TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Pending','Confirmed','Expired')))",
            "CREATE TABLE IF NOT EXISTS ticket (id INTEGER PRIMARY KEY, booking_id INTEGER NOT NULL REFERENCES booking(id), seat_id INTEGER NOT NULL REFERENCES seat(id), price REAL NOT NULL, status TEXT NOT NULL CHECK(status IN ('Held','Issued','Released')))",
            "CREATE TABLE IF NOT EXISTS payment (id INTEGER PRIMARY KEY, booking_id INTEGER NOT NULL REFERENCES booking(id), amount REAL NOT NULL, method TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Succeeded','Failed')), processed_at TEXT NOT NULL)"
        };
        try (Connection db = open(); Statement s = db.createStatement()) {
            for (String sql : schema) s.execute(sql);
            if (exists(db, "SELECT 1 FROM movie LIMIT 1")) return;
            db.setAutoCommit(false);
            Instant now = clock.instant();
            try {
                execute(db, "INSERT INTO movie VALUES (1,'The Last Orbit',124,'13+')");
                execute(db, "INSERT INTO movie VALUES (2,'Midnight in the Museum',108,'7+')");
                execute(db, "INSERT INTO movie VALUES (3,'Yesterday''s Premiere',96,'General')");
                execute(db, "INSERT INTO cinema VALUES (1,'Aydın City Cinema','Aydın City Center')");
                execute(db, "INSERT INTO auditorium VALUES (1,1,'Hall 1')");
                execute(db, "INSERT INTO auditorium VALUES (2,1,'Hall 2')");
                for (int hall = 1; hall <= 2; hall++)
                    for (int row = 0; row < 2; row++)
                        for (int number = 1; number <= 6; number++) {
                            int id = (hall - 1) * 12 + row * 6 + number;
                            execute(db, "INSERT INTO seat VALUES (?,?,?,?)", id, hall, row == 0 ? "A" : "B", number);
                        }
                execute(db, "INSERT INTO screening VALUES (1,1,1,?,180)", time(now.plus(30, ChronoUnit.DAYS)));
                execute(db, "INSERT INTO screening VALUES (2,1,1,?,180)", time(now.plus(32, ChronoUnit.DAYS)));
                execute(db, "INSERT INTO screening VALUES (3,2,2,?,150)", time(now.plus(31, ChronoUnit.DAYS)));
                execute(db, "INSERT INTO screening VALUES (4,1,1,?,160)", time(now.minus(2, ChronoUnit.DAYS)));
                execute(db, "INSERT INTO screening VALUES (5,3,2,?,120)", time(now.minus(1, ChronoUnit.DAYS)));
                execute(db, "INSERT INTO customer VALUES (1,'Sample Customer','sample@example.invalid')");
                execute(db, "INSERT INTO booking VALUES (1,1,1,?,?,'Pending')", time(now.minus(1, ChronoUnit.MINUTES)), time(now.plus(9, ChronoUnit.MINUTES)));
                execute(db, "INSERT INTO booking VALUES (2,1,1,?,?,'Confirmed')", time(now.minus(2, ChronoUnit.HOURS)), time(now.minus(1, ChronoUnit.HOURS)));
                execute(db, "INSERT INTO booking VALUES (3,1,1,?,?,'Expired')", time(now.minus(2, ChronoUnit.HOURS)), time(now.minus(1, ChronoUnit.HOURS)));
                execute(db, "INSERT INTO ticket VALUES (1,1,2,180,'Held')");
                execute(db, "INSERT INTO ticket VALUES (2,2,3,180,'Issued')");
                execute(db, "INSERT INTO ticket VALUES (3,3,4,180,'Released')");
                db.commit();
            } catch (Exception error) { db.rollback(); throw error; }
        } catch (Exception error) {
            if (error instanceof SQLException sql) throw sql;
            throw new SQLException(error);
        }
    }

    public List<Map<String, Object>> movies() throws SQLException {
        List<Map<String, Object>> result = new ArrayList<>();
        try (Connection db = open(); PreparedStatement p = prepare(db,
                "SELECT m.id,m.title,m.duration_minutes,m.age_rating FROM movie m WHERE EXISTS (SELECT 1 FROM screening s WHERE s.movie_id=m.id AND s.start_datetime>?) ORDER BY m.title",
                time(clock.instant())); ResultSet r = p.executeQuery()) {
            while (r.next()) result.add(map("movieId", r.getInt(1), "title", r.getString(2),
                    "durationMinutes", r.getInt(3), "ageRating", r.getString(4)));
        }
        return result;
    }

    public List<Map<String, Object>> screenings(int movieId) throws SQLException {
        List<Map<String, Object>> result = new ArrayList<>();
        try (Connection db = open()) {
            if (!exists(db, "SELECT 1 FROM movie WHERE id=?", movieId)) throw new ApiError(404, "Movie not found");
            try (PreparedStatement p = prepare(db,
                    "SELECT s.id,s.start_datetime,s.base_ticket_price,c.name,a.hall_name FROM screening s JOIN auditorium a ON a.id=s.auditorium_id JOIN cinema c ON c.id=a.cinema_id WHERE s.movie_id=? AND s.start_datetime>? ORDER BY s.start_datetime",
                    movieId, time(clock.instant())); ResultSet r = p.executeQuery()) {
                while (r.next()) result.add(map("screeningId", r.getInt(1), "startDateTime", r.getString(2),
                        "baseTicketPrice", r.getDouble(3), "cinema", r.getString(4), "auditorium", r.getString(5)));
            }
        }
        return result;
    }

    private Map<Integer, String> activeSeats(Connection db, int screeningId, Instant now) throws SQLException {
        Map<Integer, String> result = new HashMap<>();
        try (PreparedStatement p = prepare(db,
                "SELECT t.seat_id,t.status,b.status,b.expires_at FROM ticket t JOIN booking b ON b.id=t.booking_id WHERE b.screening_id=?", screeningId);
             ResultSet r = p.executeQuery()) {
            while (r.next()) {
                int seat = r.getInt(1);
                if ("Issued".equals(r.getString(2)) && "Confirmed".equals(r.getString(3))) result.put(seat, "taken");
                else if ("Held".equals(r.getString(2)) && "Pending".equals(r.getString(3))
                        && Instant.parse(r.getString(4)).isAfter(now) && !"taken".equals(result.get(seat)))
                    result.put(seat, "held");
            }
        }
        return result;
    }

    public Map<String, Object> seats(int screeningId) throws SQLException {
        expireDue();
        try (Connection db = open(); PreparedStatement p = prepare(db,
                "SELECT s.auditorium_id,a.hall_name,c.name FROM screening s JOIN auditorium a ON a.id=s.auditorium_id JOIN cinema c ON c.id=a.cinema_id WHERE s.id=?", screeningId);
             ResultSet r = p.executeQuery()) {
            if (!r.next()) throw new ApiError(404, "Screening not found");
            int hallId = r.getInt(1);
            String hall = r.getString(2), cinema = r.getString(3);
            Map<Integer, String> statuses = activeSeats(db, screeningId, clock.instant());
            List<Map<String, Object>> seats = new ArrayList<>();
            try (PreparedStatement sp = prepare(db,
                    "SELECT id,row_label,seat_number FROM seat WHERE auditorium_id=? ORDER BY row_label,seat_number", hallId);
                 ResultSet sr = sp.executeQuery()) {
                while (sr.next()) seats.add(map("seatId", sr.getInt(1), "row", sr.getString(2),
                        "number", sr.getInt(3), "status", statuses.getOrDefault(sr.getInt(1), "free")));
            }
            return map("screeningId", screeningId, "cinema", cinema, "auditorium", hall,
                    "holdMinutes", BookingRules.HOLD_MINUTES, "seats", seats);
        }
    }

    public synchronized void expireDue() throws SQLException {
        try (Connection db = open()) {
            try (Statement s = db.createStatement()) { s.execute("BEGIN IMMEDIATE"); }
            try {
                String now = time(clock.instant());
                execute(db, "UPDATE ticket SET status='Released' WHERE status='Held' AND booking_id IN (SELECT id FROM booking WHERE status='Pending' AND expires_at<=?)", now);
                execute(db, "UPDATE booking SET status='Expired' WHERE status='Pending' AND expires_at<=?", now);
                try (Statement s = db.createStatement()) { s.execute("COMMIT"); }
            } catch (Exception e) {
                try (Statement s = db.createStatement()) { s.execute("ROLLBACK"); }
                if (e instanceof SQLException sql) throw sql;
                if (e instanceof RuntimeException runtime) throw runtime;
                throw new SQLException(e);
            }
        }
    }

    public Map<String, Object> booking(int id) throws SQLException {
        expireDue();
        try (Connection db = open()) { return bookingIn(db, id); }
    }

    private Map<String, Object> bookingIn(Connection db, int id) throws SQLException {
        try (PreparedStatement p = prepare(db,
                "SELECT b.id,b.status,b.created_at,b.expires_at,c.full_name,c.email,s.id,s.start_datetime,m.title,ci.name,a.hall_name FROM booking b JOIN customer c ON c.id=b.customer_id JOIN screening s ON s.id=b.screening_id JOIN movie m ON m.id=s.movie_id JOIN auditorium a ON a.id=s.auditorium_id JOIN cinema ci ON ci.id=a.cinema_id WHERE b.id=?", id);
             ResultSet r = p.executeQuery()) {
            if (!r.next()) throw new ApiError(404, "Booking not found");
            List<Map<String, Object>> tickets = new ArrayList<>();
            double total = 0;
            try (PreparedStatement tp = prepare(db,
                    "SELECT t.id,se.id,se.row_label,se.seat_number,t.price,t.status FROM ticket t JOIN seat se ON se.id=t.seat_id WHERE t.booking_id=? ORDER BY se.row_label,se.seat_number", id);
                 ResultSet tr = tp.executeQuery()) {
                while (tr.next()) {
                    double price = tr.getDouble(5); total += price;
                    tickets.add(map("ticketId", tr.getInt(1), "seatId", tr.getInt(2), "row", tr.getString(3),
                            "number", tr.getInt(4), "price", price, "status", tr.getString(6)));
                }
            }
            Map<String, Object> result = map("bookingId", r.getInt(1), "status", r.getString(2),
                    "createdAt", r.getString(3), "expiresAt", r.getString(4),
                    "customer", map("fullName", r.getString(5), "email", r.getString(6)),
                    "screening", map("screeningId", r.getInt(7), "startDateTime", r.getString(8),
                            "movie", r.getString(9), "cinema", r.getString(10), "auditorium", r.getString(11)),
                    "tickets", tickets, "totalPrice", Math.round(total * 100.0) / 100.0);
            try (PreparedStatement pp = prepare(db, "SELECT status FROM payment WHERE booking_id=? ORDER BY id DESC LIMIT 1", id);
                 ResultSet pr = pp.executeQuery()) {
                if (pr.next()) result.put("paymentStatus", pr.getString(1));
            }
            return result;
        }
    }

    public synchronized Map<String, Object> createBooking(JsonNode body) throws SQLException {
        BookingRules.Request request = rules.validate(body);
        expireDue();
        try (Connection db = open()) {
            try (Statement s = db.createStatement()) { s.execute("BEGIN IMMEDIATE"); }
            try {
                Instant now = clock.instant();
                int hallId; double price; Instant start;
                try (PreparedStatement p = prepare(db, "SELECT auditorium_id,start_datetime,base_ticket_price FROM screening WHERE id=?", request.screeningId());
                     ResultSet r = p.executeQuery()) {
                    if (!r.next()) throw new ApiError(404, "Screening not found.");
                    hallId = r.getInt(1); start = Instant.parse(r.getString(2)); price = r.getDouble(3);
                }
                rules.requireFuture(start, now);
                for (int seatId : request.seatIds()) {
                    if (!exists(db, "SELECT 1 FROM seat WHERE id=? AND auditorium_id=?", seatId, hallId))
                        throw new ApiError(422, "Some seats are not in this screening's hall.");
                }
                Map<Integer, String> active = activeSeats(db, request.screeningId(), now);
                for (int seatId : request.seatIds()) {
                    if (active.containsKey(seatId)) throw new ApiError(409, "Some seats were just held or sold by someone else. Please choose again.");
                }
                int customerId;
                try (PreparedStatement p = prepare(db, "SELECT id FROM customer WHERE email=?", request.email());
                     ResultSet r = p.executeQuery()) {
                    if (r.next()) customerId = r.getInt(1);
                    else {
                        execute(db, "INSERT INTO customer(full_name,email) VALUES (?,?)", request.fullName(), request.email());
                        customerId = lastId(db);
                    }
                }
                execute(db, "INSERT INTO booking(customer_id,screening_id,created_at,expires_at,status) VALUES (?,?,?,?,'Pending')",
                        customerId, request.screeningId(), time(now), time(now.plus(BookingRules.HOLD_MINUTES, ChronoUnit.MINUTES)));
                int bookingId = lastId(db);
                for (int seatId : request.seatIds())
                    execute(db, "INSERT INTO ticket(booking_id,seat_id,price,status) VALUES (?,?,?,'Held')", bookingId, seatId, price);
                Map<String, Object> result = bookingIn(db, bookingId);
                try (Statement s = db.createStatement()) { s.execute("COMMIT"); }
                return result;
            } catch (Exception e) {
                try (Statement s = db.createStatement()) { s.execute("ROLLBACK"); }
                if (e instanceof SQLException sql) throw sql;
                if (e instanceof RuntimeException runtime) throw runtime;
                throw new SQLException(e);
            }
        }
    }

    public synchronized Map<String, Object> pay(int bookingId, JsonNode body) throws SQLException {
        if (body == null || !body.isObject()) throw new ApiError(400, "Request body must be a JSON object.");
        String method = body.path("method").asText("");
        JsonNode flag = body.get("simulateSuccess");
        if (flag != null && !flag.isBoolean()) throw new ApiError(422, "simulateSuccess must be boolean.");
        boolean simulateSuccess = flag == null || flag.booleanValue();
        expireDue();
        try (Connection db = open()) {
            try (Statement s = db.createStatement()) { s.execute("BEGIN IMMEDIATE"); }
            try {
                String status, expires;
                try (PreparedStatement p = prepare(db, "SELECT status,expires_at FROM booking WHERE id=?", bookingId);
                     ResultSet r = p.executeQuery()) {
                    if (!r.next()) throw new ApiError(404, "Booking not found");
                    status = r.getString(1); expires = r.getString(2);
                }
                Instant now = clock.instant();
                PaymentService service = new PaymentService(rules, () -> simulateSuccess);
                boolean approved = service.authorize(status, Instant.parse(expires), now, method);
                double amount;
                try (PreparedStatement p = prepare(db, "SELECT COALESCE(SUM(price),0) FROM ticket WHERE booking_id=?", bookingId);
                     ResultSet r = p.executeQuery()) { amount = r.getDouble(1); }
                execute(db, "INSERT INTO payment(booking_id,amount,method,status,processed_at) VALUES (?,?,'demo',?,?)",
                        bookingId, amount, approved ? "Succeeded" : "Failed", time(now));
                if (approved) {
                    execute(db, "UPDATE booking SET status='Confirmed' WHERE id=?", bookingId);
                    execute(db, "UPDATE ticket SET status='Issued' WHERE booking_id=?", bookingId);
                }
                Map<String, Object> result = bookingIn(db, bookingId);
                try (Statement s = db.createStatement()) { s.execute("COMMIT"); }
                if (!approved) throw new ApiError(402, "Demo payment failed; the hold remains active.");
                return result;
            } catch (Exception e) {
                // A failed payment is committed before its 402 response.
                if (!(e instanceof ApiError api && api.status() == 402)) {
                    try (Statement s = db.createStatement()) { s.execute("ROLLBACK"); }
                }
                if (e instanceof SQLException sql) throw sql;
                if (e instanceof RuntimeException runtime) throw runtime;
                throw new SQLException(e);
            }
        }
    }
}

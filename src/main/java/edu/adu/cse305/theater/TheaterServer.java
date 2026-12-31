package edu.adu.cse305.theater;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.sql.SQLException;
import java.time.Clock;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Single runnable web application for the Sprint 1-3 MVP. */
public final class TheaterServer implements AutoCloseable {
    private static final Pattern SCREENINGS = Pattern.compile("/movies/(\\d+)/screenings");
    private static final Pattern SEATS = Pattern.compile("/screenings/(\\d+)/seats");
    private static final Pattern BOOKINGS = Pattern.compile("/bookings/(\\d+)");
    private static final Pattern PAYMENTS = Pattern.compile("/bookings/(\\d+)/payments");
    private static final ObjectMapper JSON = new ObjectMapper();
    private final HttpServer server;
    private final ExecutorService executor;
    private final TheaterDatabase db;

    public TheaterServer(String host, int port, Path path, Clock clock) throws Exception {
        db = new TheaterDatabase(path, clock, new BookingRules());
        server = HttpServer.create(new InetSocketAddress(host, port), 64);
        executor = Executors.newCachedThreadPool();
        server.setExecutor(executor);
        server.createContext("/", this::handle);
    }

    public int port() { return server.getAddress().getPort(); }
    public void start() { server.start(); }

    private static JsonNode body(HttpExchange exchange) throws IOException {
        byte[] bytes = exchange.getRequestBody().readNBytes(16385);
        if (bytes.length > 16384) throw new ApiError(413, "Request body too large.");
        try { return JSON.readTree(bytes); }
        catch (Exception e) { throw new ApiError(400, "Request body must be valid JSON."); }
    }

    private static void send(HttpExchange exchange, int status, Object value) throws IOException {
        byte[] bytes = JSON.writeValueAsBytes(value);
        exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
        exchange.getResponseHeaders().set("Cache-Control", "no-store");
        exchange.sendResponseHeaders(status, bytes.length);
        try (var output = exchange.getResponseBody()) { output.write(bytes); }
    }

    private static boolean staticFile(HttpExchange exchange, String path) throws IOException {
        String resource;
        String type;
        switch (path) {
            case "/" -> { resource = "static/index.html"; type = "text/html; charset=utf-8"; }
            case "/static/app.js" -> { resource = "static/app.js"; type = "text/javascript; charset=utf-8"; }
            case "/static/styles.css" -> { resource = "static/styles.css"; type = "text/css; charset=utf-8"; }
            default -> { return false; }
        }
        try (InputStream stream = TheaterServer.class.getClassLoader().getResourceAsStream(resource)) {
            if (stream == null) throw new IOException("Missing bundled resource: " + resource);
            byte[] bytes = stream.readAllBytes();
            exchange.getResponseHeaders().set("Content-Type", type);
            exchange.sendResponseHeaders(200, bytes.length);
            try (var output = exchange.getResponseBody()) { output.write(bytes); }
            return true;
        }
    }

    private void handle(HttpExchange exchange) throws IOException {
        try {
            String path = exchange.getRequestURI().getPath();
            String method = exchange.getRequestMethod();
            Matcher match;
            if (method.equals("GET") && path.equals("/movies")) send(exchange, 200, Map.of("movies", db.movies()));
            else if (method.equals("GET") && (match = SCREENINGS.matcher(path)).matches()) {
                int id = Integer.parseInt(match.group(1));
                send(exchange, 200, Map.of("movieId", id, "screenings", db.screenings(id)));
            } else if (method.equals("GET") && (match = SEATS.matcher(path)).matches())
                send(exchange, 200, db.seats(Integer.parseInt(match.group(1))));
            else if (method.equals("GET") && (match = BOOKINGS.matcher(path)).matches())
                send(exchange, 200, db.booking(Integer.parseInt(match.group(1))));
            else if (method.equals("POST") && path.equals("/bookings"))
                send(exchange, 201, db.createBooking(body(exchange)));
            else if (method.equals("POST") && (match = PAYMENTS.matcher(path)).matches())
                send(exchange, 200, db.pay(Integer.parseInt(match.group(1)), body(exchange)));
            else if (method.equals("GET") && staticFile(exchange, path)) { /* served */ }
            else send(exchange, 404, Map.of("error", "Not found"));
        } catch (ApiError error) {
            send(exchange, error.status(), Map.of("error", error.getMessage()));
        } catch (SQLException error) {
            error.printStackTrace();
            send(exchange, 500, Map.of("error", "Database error"));
        } catch (Exception error) {
            error.printStackTrace();
            send(exchange, 500, Map.of("error", "Server error"));
        } finally { exchange.close(); }
    }

    @Override public void close() {
        server.stop(0);
        executor.shutdownNow();
    }

    public static void main(String[] args) throws Exception {
        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "8000"));
        Path path = Path.of(System.getenv().getOrDefault("THEATER_DB_PATH", "data/theater.sqlite3"));
        TheaterServer app = new TheaterServer("127.0.0.1", port, path, Clock.systemUTC());
        Runtime.getRuntime().addShutdownHook(new Thread(app::close));
        app.start();
        System.out.println("Movie theater MVP: http://127.0.0.1:" + app.port());
    }
}

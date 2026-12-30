package edu.adu.cse305.theater;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Path;
import java.time.Clock;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import static org.junit.jupiter.api.Assertions.*;

class ConcurrentBookingTest {
    @TempDir Path temp;

    @Test void eightCustomersRaceForOneSeatOnlyOneSucceeds() throws Exception {
        try (TheaterServer server = new TheaterServer("127.0.0.1", 0,
                temp.resolve("race.sqlite3"), Clock.systemUTC())) {
            server.start();
            HttpClient client = HttpClient.newHttpClient();
            List<CompletableFuture<HttpResponse<String>>> requests = new ArrayList<>();
            for (int i = 0; i < 8; i++) {
                String body = "{\"screeningId\":1,\"seatIds\":[9],\"fullName\":\"Racer\",\"email\":\"racer"
                        + i + "@example.com\"}";
                HttpRequest request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + server.port() + "/bookings"))
                        .header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString(body)).build();
                requests.add(client.sendAsync(request, HttpResponse.BodyHandlers.ofString()));
            }
            CompletableFuture.allOf(requests.toArray(CompletableFuture[]::new)).join();
            List<Integer> statuses = requests.stream().map(future -> future.join().statusCode()).toList();
            assertEquals(1, statuses.stream().filter(code -> code == 201).count());
            assertEquals(7, statuses.stream().filter(code -> code == 409).count());
        }
    }
}

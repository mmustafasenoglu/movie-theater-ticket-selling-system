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
import java.util.Collections;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;

class NonFunctionalTest {
    @TempDir Path temp;

    @Test void catalogAndSeatMapP95ResponseTimeIsBelowOneSecond() throws Exception {
        try (TheaterServer server = new TheaterServer("127.0.0.1", 0,
                temp.resolve("performance.sqlite3"), Clock.systemUTC())) {
            HttpClient client = HttpClient.newHttpClient();
            server.start();
            List<Long> millis = new ArrayList<>();
            String base = "http://127.0.0.1:" + server.port();
            for (int i = 0; i < 30; i++) {
                String path = i % 3 == 0 ? "/movies" : i % 3 == 1 ? "/movies/1/screenings" : "/screenings/1/seats";
                long start = System.nanoTime();
                var response = client.send(HttpRequest.newBuilder(URI.create(base + path)).GET().build(),
                        HttpResponse.BodyHandlers.discarding());
                millis.add((System.nanoTime() - start) / 1_000_000);
                assertEquals(200, response.statusCode());
            }
            Collections.sort(millis);
            long p95 = millis.get(28);
            System.out.println("NFR-PERF p95=" + p95 + " ms / 30 local requests");
            assertTrue(p95 < 1000, "p95 must be below 1000 ms; observed " + p95);
        }
    }
}

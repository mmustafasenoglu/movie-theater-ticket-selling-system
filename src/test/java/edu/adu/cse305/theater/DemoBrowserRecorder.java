package edu.adu.cse305.theater;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.openqa.selenium.chrome.ChromeDriver;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.WebSocket;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Base64;
import java.util.Map;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.atomic.AtomicInteger;

/** Optional recording of actual Chrome compositor frames during the Selenium run. */
final class DemoBrowserRecorder implements AutoCloseable, WebSocket.Listener {
    private final ObjectMapper json = new ObjectMapper();
    private final Path directory;
    private final long start = System.nanoTime();
    private final AtomicInteger sequence = new AtomicInteger();
    private final StringBuilder message = new StringBuilder();
    private WebSocket socket;
    private int frame;
    private volatile Throwable failure;

    DemoBrowserRecorder(ChromeDriver driver, String testName) throws Exception {
        directory = Path.of("tmp/assignment5/browser-recording", testName);
        Files.createDirectories(directory);
        Files.writeString(directory.resolve("frames.jsonl"), "");
        var options = (Map<?, ?>) driver.getCapabilities().getCapability("goog:chromeOptions");
        String address = options.get("debuggerAddress").toString();
        var client = HttpClient.newHttpClient();
        String targets = client.send(HttpRequest.newBuilder(URI.create("http://" + address + "/json/list")).build(),
                HttpResponse.BodyHandlers.ofString()).body();
        String endpoint = null;
        for (JsonNode target : json.readTree(targets))
            if ("page".equals(target.path("type").asText())) { endpoint = target.path("webSocketDebuggerUrl").asText(); break; }
        if (endpoint == null) throw new IllegalStateException("Chrome page target missing");
        socket = client.newWebSocketBuilder().buildAsync(URI.create(endpoint), this).join();
        command("Page.enable", Map.of());
        command("Page.startScreencast", Map.of("format", "jpeg", "quality", 85, "everyNthFrame", 1));
    }

    private void command(String method, Map<String, Object> params) throws Exception {
        socket.sendText(json.writeValueAsString(Map.of("id", sequence.incrementAndGet(), "method", method, "params", params)), true).join();
    }

    @Override public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) {
        message.append(data);
        if (last) {
            try {
                JsonNode event = json.readTree(message.toString());
                if ("Page.screencastFrame".equals(event.path("method").asText())) {
                    JsonNode params = event.get("params");
                    String filename = String.format("frame-%05d.jpg", frame++);
                    Files.write(directory.resolve(filename), Base64.getDecoder().decode(params.get("data").asText()));
                    double elapsed = (System.nanoTime() - start) / 1_000_000_000.0;
                    Files.writeString(directory.resolve("frames.jsonl"), json.writeValueAsString(
                            Map.of("seconds", elapsed, "file", filename)) + "\n", StandardOpenOption.APPEND);
                    ws.sendText(json.writeValueAsString(Map.of("id", sequence.incrementAndGet(),
                            "method", "Page.screencastFrameAck", "params", Map.of("sessionId", params.get("sessionId").asInt()))), true).join();
                }
            } catch (Throwable error) { failure = error; }
            message.setLength(0);
        }
        ws.request(1);
        return null;
    }

    @Override public void close() throws Exception {
        command("Page.stopScreencast", Map.of());
        socket.sendClose(WebSocket.NORMAL_CLOSURE, "recording complete").join();
        if (failure != null) throw new IllegalStateException("Browser recording failed", failure);
        if (frame == 0) throw new IllegalStateException("Browser recording contains no frames");
        System.out.println("DEMO-RECORDING " + directory.getFileName() + ": " + frame + " actual Chrome frames");
    }
}

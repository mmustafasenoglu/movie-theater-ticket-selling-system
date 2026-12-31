package edu.adu.cse305.theater;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.time.Instant;
import static org.junit.jupiter.api.Assertions.*;

class BookingRulesTest {
    private final ObjectMapper json = new ObjectMapper();
    private final BookingRules rules = new BookingRules();

    private BookingRules.Request request(String seats, String name, String email) throws Exception {
        return rules.validate(json.readTree("{\"screeningId\":1,\"seatIds\":" + seats
                + ",\"fullName\":\"" + name + "\",\"email\":\"" + email + "\"}"));
    }

    @Test void acceptsOneAndSixSeatsAtBoundaries() throws Exception {
        assertEquals(1, request("[1]", " Ada ", "Ada@Example.com").seatIds().size());
        assertEquals("ada@example.com", request("[1]", " Ada ", "Ada@Example.com").email());
        assertEquals(6, request("[1,2,3,4,5,6]", "Ada", "ada@example.com").seatIds().size());
    }
    @Test void rejectsZeroSevenAndDuplicateSeats() {
        assertEquals(422, assertThrows(ApiError.class, () -> request("[]", "Ada", "ada@example.com")).status());
        assertEquals(422, assertThrows(ApiError.class, () -> request("[1,2,3,4,5,6,7]", "Ada", "ada@example.com")).status());
        assertEquals(422, assertThrows(ApiError.class, () -> request("[1,1]", "Ada", "ada@example.com")).status());
    }
    @Test void rejectsInvalidCustomerAndType() {
        assertEquals(422, assertThrows(ApiError.class, () -> request("[1]", " ", "ada@example.com")).status());
        assertEquals(422, assertThrows(ApiError.class, () -> request("[1]", "Ada", "broken")).status());
        assertEquals(400, assertThrows(ApiError.class, () -> request("[\"1\"]", "Ada", "ada@example.com")).status());
    }
    @Test void screeningMustBeInFuture() {
        Instant now = Instant.parse("2027-01-01T10:00:00Z");
        assertDoesNotThrow(() -> rules.requireFuture(now.plusSeconds(1), now));
        assertEquals(422, assertThrows(ApiError.class, () -> rules.requireFuture(now, now)).status());
        assertEquals(422, assertThrows(ApiError.class, () -> rules.requireFuture(now.minusSeconds(1), now)).status());
    }
    @Test void holdExpiresAtBoundary() {
        Instant now = Instant.parse("2027-01-01T10:00:00Z");
        assertDoesNotThrow(() -> rules.requireActiveHold("Pending", now.plusSeconds(1), now));
        assertEquals(409, assertThrows(ApiError.class,
                () -> rules.requireActiveHold("Pending", now, now)).status());
        assertEquals(409, assertThrows(ApiError.class,
                () -> rules.requireActiveHold("Confirmed", now.plusSeconds(1), now)).status());
    }
}

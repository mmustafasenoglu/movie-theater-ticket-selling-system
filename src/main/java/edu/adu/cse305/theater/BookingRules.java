package edu.adu.cse305.theater;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.regex.Pattern;

/** Business rules BR1-BR3 and request boundaries, independent of the database. */
public final class BookingRules {
    public static final int MAX_SEATS = 6;
    public static final int HOLD_MINUTES = 10;
    private static final Pattern EMAIL = Pattern.compile("[^@\\s]+@[^@\\s]+\\.[^@\\s]+");

    public record Request(int screeningId, List<Integer> seatIds, String fullName, String email) {}

    public Request validate(JsonNode body) {
        if (body == null || !body.isObject()) throw new ApiError(400, "Request body must be a JSON object.");
        JsonNode screening = body.get("screeningId");
        if (screening == null || !screening.isIntegralNumber())
            throw new ApiError(400, "screeningId must be a number.");
        JsonNode seats = body.get("seatIds");
        if (seats == null || !seats.isArray() || seats.isEmpty())
            throw new ApiError(422, "Select at least one seat.");
        if (seats.size() > MAX_SEATS) throw new ApiError(422, "A booking can hold at most 6 seats.");
        List<Integer> ids = new ArrayList<>();
        for (JsonNode seat : seats) {
            if (!seat.isIntegralNumber() || !seat.canConvertToInt())
                throw new ApiError(400, "seatIds must be a list of numbers.");
            ids.add(seat.intValue());
        }
        if (new HashSet<>(ids).size() != ids.size())
            throw new ApiError(422, "The same seat was selected twice.");
        String name = body.path("fullName").isTextual() ? body.get("fullName").asText().trim() : "";
        String email = body.path("email").isTextual() ? body.get("email").asText().trim().toLowerCase() : "";
        if (name.isEmpty() || name.length() > 100) throw new ApiError(422, "Enter your full name.");
        if (email.length() > 254 || !EMAIL.matcher(email).matches())
            throw new ApiError(422, "Enter a valid e-mail address.");
        return new Request(screening.intValue(), List.copyOf(ids), name, email);
    }

    public void requireFuture(Instant screeningStart, Instant now) {
        if (!screeningStart.isAfter(now)) throw new ApiError(422, "This screening has already started.");
    }

    public void requireActiveHold(String status, Instant expiresAt, Instant now) {
        if (!"Pending".equals(status)) throw new ApiError(409, "Booking is not pending.");
        if (!expiresAt.isAfter(now)) throw new ApiError(409, "The 10-minute hold expired.");
    }
}

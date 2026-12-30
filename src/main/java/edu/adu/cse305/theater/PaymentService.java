package edu.adu.cse305.theater;

import java.time.Instant;

/** Demo payment decision. Never accepts card details or sends a real charge. */
public final class PaymentService {
    public interface Gateway { boolean authorize(); }
    private final BookingRules rules;
    private final Gateway gateway;

    public PaymentService(BookingRules rules, Gateway gateway) {
        this.rules = rules;
        this.gateway = gateway;
    }

    public boolean authorize(String bookingStatus, Instant expiresAt, Instant now, String method) {
        rules.requireActiveHold(bookingStatus, expiresAt, now);
        if (!"demo".equals(method)) throw new ApiError(422, "Use the demo payment method.");
        return gateway.authorize();
    }
}

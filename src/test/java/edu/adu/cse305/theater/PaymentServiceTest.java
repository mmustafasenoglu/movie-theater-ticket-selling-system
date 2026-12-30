package edu.adu.cse305.theater;

import org.junit.jupiter.api.Test;
import java.time.Instant;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class PaymentServiceTest {
    private final Instant now = Instant.parse("2027-01-01T10:00:00Z");

    @Test void successAndFailureAreDistinct() {
        PaymentService.Gateway gateway = mock(PaymentService.Gateway.class);
        PaymentService service = new PaymentService(new BookingRules(), gateway);
        when(gateway.authorize()).thenReturn(true, false);
        assertTrue(service.authorize("Pending", now.plusSeconds(600), now, "demo"));
        assertFalse(service.authorize("Pending", now.plusSeconds(600), now, "demo"));
        verify(gateway, times(2)).authorize();
    }
    @Test void invalidMethodAndExpiredHoldNeverCallGateway() {
        PaymentService.Gateway gateway = mock(PaymentService.Gateway.class);
        PaymentService service = new PaymentService(new BookingRules(), gateway);
        assertEquals(422, assertThrows(ApiError.class,
                () -> service.authorize("Pending", now.plusSeconds(600), now, "card")).status());
        assertEquals(409, assertThrows(ApiError.class,
                () -> service.authorize("Pending", now, now, "demo")).status());
        verifyNoInteractions(gateway);
    }
}

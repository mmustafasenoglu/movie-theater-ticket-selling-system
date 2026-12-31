const movieContainer = document.querySelector("#movies");
const screeningContainer = document.querySelector("#screenings");
const seatContainer = document.querySelector("#seat-map");
const seatContext = document.querySelector("#seat-context");

async function getJson(path) {
  const response = await fetch(path);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load data.");
  return data;
}

function showMessage(container, message) {
  container.replaceChildren();
  const paragraph = document.createElement("p");
  paragraph.className = "message";
  paragraph.textContent = message;
  container.append(paragraph);
}

function formatDate(value) {
  return new Intl.DateTimeFormat("en-GB", {
    weekday: "short", day: "numeric", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit"
  }).format(new Date(value));
}

function formatPrice(value) {
  return new Intl.NumberFormat("tr-TR", {
    style: "currency", currency: "TRY", maximumFractionDigits: 0
  }).format(value);
}

async function loadMovies() {
  showMessage(movieContainer, "Loading movies…");
  try {
    const { movies } = await getJson("/movies");
    if (!movies.length) {
      showMessage(movieContainer, "There are no upcoming movies yet.");
      return;
    }
    movieContainer.replaceChildren();
    for (const movie of movies) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "choice movie-choice";
      button.dataset.movieId = movie.movieId;
      const title = document.createElement("strong");
      title.textContent = movie.title;
      const meta = document.createElement("small");
      meta.textContent = `${movie.durationMinutes} min · ${movie.ageRating}`;
      button.append(title, meta);
      button.addEventListener("click", () => selectMovie(movie));
      movieContainer.append(button);
    }
    movieContainer.firstElementChild.click();
  } catch (error) {
    showMessage(movieContainer, error.message);
  }
}

async function selectMovie(movie) {
  document.querySelectorAll(".movie-choice").forEach((button) => {
    button.classList.toggle("selected", Number(button.dataset.movieId) === movie.movieId);
  });
  showMessage(screeningContainer, "Loading showtimes…");
  showMessage(seatContainer, "Select a screening.");
  seatContext.textContent = "Choose a screening to inspect its auditorium.";
  bookingForm.hidden = true;
  bookingResult.hidden = true;
  paymentPanel.hidden = true;
  try {
    const { screenings } = await getJson(`/movies/${movie.movieId}/screenings`);
    if (!screenings.length) {
      showMessage(screeningContainer, "No upcoming screenings for this movie.");
      return;
    }
    screeningContainer.replaceChildren();
    for (const screening of screenings) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "choice screening-choice";
      button.dataset.screeningId = screening.screeningId;
      const time = document.createElement("strong");
      time.textContent = formatDate(screening.startDateTime);
      const place = document.createElement("small");
      place.textContent = `${screening.cinema} · ${screening.auditorium}`;
      const price = document.createElement("span");
      price.className = "price";
      price.textContent = `From ${formatPrice(screening.baseTicketPrice)}`;
      button.append(time, place, price);
      button.addEventListener("click", () => selectScreening(screening));
      screeningContainer.append(button);
    }
    screeningContainer.firstElementChild.click();
  } catch (error) {
    showMessage(screeningContainer, error.message);
  }
}

const bookingForm = document.querySelector("#booking-form");
const bookButton = document.querySelector("#book-button");
const bookingError = document.querySelector("#booking-error");
const selectionSummary = document.querySelector("#selection-summary");
const bookingResult = document.querySelector("#booking-result");
const paymentPanel = document.querySelector("#payment-panel");
const paymentMessage = document.querySelector("#payment-message");
const payButton = document.querySelector("#pay-button");
let currentBookingId = null;

let currentScreening = null;
let selectedSeats = new Map();

function updateSelection() {
  const labels = [...selectedSeats.values()].map((seat) => `${seat.row}${seat.number}`);
  if (!labels.length) {
    selectionSummary.textContent = "No seats selected. Tap free seats to choose them.";
  } else {
    const total = labels.length * currentScreening.baseTicketPrice;
    selectionSummary.textContent = `Selected: ${labels.join(", ")} · Total ${formatPrice(total)}`;
  }
  bookButton.disabled = labels.length === 0;
}

function toggleSeat(seat, tile) {
  if (selectedSeats.has(seat.seatId)) {
    selectedSeats.delete(seat.seatId);
    tile.classList.remove("selected");
  } else {
    selectedSeats.set(seat.seatId, seat);
    tile.classList.add("selected");
  }
  tile.setAttribute("aria-pressed", String(selectedSeats.has(seat.seatId)));
  bookingError.textContent = "";
  updateSelection();
}

async function selectScreening(screening, keepResult = false) {
  document.querySelectorAll(".screening-choice").forEach((button) => {
    button.classList.toggle("selected", Number(button.dataset.screeningId) === screening.screeningId);
  });
  currentScreening = screening;
  selectedSeats = new Map();
  if (!keepResult) {
    bookingResult.hidden = true;
    paymentPanel.hidden = true;
  }
  showMessage(seatContainer, "Loading seats…");
  try {
    const data = await getJson(`/screenings/${screening.screeningId}/seats`);
    seatContext.textContent = `${data.cinema} · ${data.auditorium} · ${formatDate(screening.startDateTime)}`;
    seatContainer.replaceChildren();
    const screen = document.createElement("div");
    screen.className = "screen";
    screen.textContent = "SCREEN";
    seatContainer.append(screen);
    const rows = new Map();
    for (const seat of data.seats) {
      if (!rows.has(seat.row)) rows.set(seat.row, []);
      rows.get(seat.row).push(seat);
    }
    for (const [label, seats] of rows) {
      const row = document.createElement("div");
      row.className = "seat-row";
      const rowLabel = document.createElement("span");
      rowLabel.className = "row-label";
      rowLabel.textContent = label;
      row.append(rowLabel);
      for (const seat of seats) {
        const description = `Row ${seat.row}, seat ${seat.number}: ${seat.status}`;
        let tile;
        if (seat.status === "free") {
          tile = document.createElement("button");
          tile.type = "button";
          tile.setAttribute("aria-pressed", "false");
          tile.addEventListener("click", () => toggleSeat(seat, tile));
        } else {
          tile = document.createElement("span");
        }
        tile.className = `seat ${seat.status}`;
        tile.textContent = seat.number;
        tile.setAttribute("aria-label", description);
        tile.title = description;
        row.append(tile);
      }
      seatContainer.append(row);
    }
    const note = document.createElement("p");
    note.className = "seat-note";
    note.textContent = `Selected seats are held for ${data.holdMinutes} minutes after you book.`;
    seatContainer.append(note);
    bookingForm.hidden = false;
    bookingError.textContent = "";
    updateSelection();
  } catch (error) {
    bookingForm.hidden = true;
    showMessage(seatContainer, error.message);
  }
}

function showBooking(booking) {
  currentBookingId = booking.bookingId;
  bookingResult.replaceChildren();
  const title = document.createElement("h3");
  title.textContent = `Booking #${booking.bookingId} · ${booking.status}`;
  const seats = booking.tickets.map((ticket) => `${ticket.row}${ticket.number}`).join(", ");
  const lines = [
    `${booking.screening.movie} · ${booking.screening.cinema} · ${booking.screening.auditorium}`,
    `${formatDate(booking.screening.startDateTime)}`,
    `Seats ${seats} · Total ${formatPrice(booking.totalPrice)}`,
    booking.status === "Pending"
      ? `Held for ${booking.customer.fullName} until ${new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" }).format(new Date(booking.expiresAt))}. Complete demo payment before expiry.`
      : booking.status === "Confirmed" ? "Demo payment succeeded. Tickets issued." : "The hold expired; seats were released.",
  ];
  bookingResult.append(title, ...lines.map((text) => {
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    return paragraph;
  }));
  bookingResult.hidden = false;
  paymentPanel.hidden = booking.status !== "Pending";
  paymentMessage.textContent = "";
}

payButton.addEventListener("click", async () => {
  if (!currentBookingId) return;
  payButton.disabled = true;
  paymentMessage.textContent = "Processing demo payment…";
  try {
    const response = await fetch(`/bookings/${currentBookingId}/payments`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({method: "demo", simulateSuccess: !document.querySelector("#simulate-failure").checked}),
    });
    const data = await response.json();
    if (!response.ok) {
      paymentMessage.textContent = data.error || "Payment failed.";
      if (response.status === 409) {
        const latest = await getJson(`/bookings/${currentBookingId}`);
        showBooking(latest);
        await selectScreening(currentScreening, true);
      }
      return;
    }
    showBooking(data);
    await selectScreening(currentScreening, true);
  } catch (error) {
    paymentMessage.textContent = "Network error. Please try again.";
  } finally { payButton.disabled = false; }
});

bookingForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  bookingError.textContent = "";
  const fullName = bookingForm.fullName.value.trim();
  const email = bookingForm.email.value.trim();
  if (!selectedSeats.size) { bookingError.textContent = "Select at least one seat."; return; }
  if (!fullName) { bookingError.textContent = "Enter your full name."; return; }
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { bookingError.textContent = "Enter a valid e-mail address."; return; }
  bookButton.disabled = true;
  try {
    const response = await fetch("/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        screeningId: currentScreening.screeningId,
        seatIds: [...selectedSeats.keys()],
        fullName,
        email,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      bookingError.textContent = data.error || "The booking could not be created.";
      if (response.status === 409) await selectScreening(currentScreening);
      bookingError.textContent = data.error || "The booking could not be created.";
      return;
    }
    showBooking(data);
    await selectScreening(currentScreening, true);
  } catch (error) {
    bookingError.textContent = "Network error. Please try again.";
  } finally {
    updateSelection();
  }
});

for (const input of [bookingForm.fullName, bookingForm.email]) {
  input.addEventListener("input", () => { bookingError.textContent = ""; });
}

loadMovies();

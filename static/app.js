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

async function selectScreening(screening) {
  document.querySelectorAll(".screening-choice").forEach((button) => {
    button.classList.toggle("selected", Number(button.dataset.screeningId) === screening.screeningId);
  });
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
        const tile = document.createElement("span");
        tile.className = `seat ${seat.status}`;
        tile.textContent = seat.number;
        tile.setAttribute("aria-label", `Row ${seat.row}, seat ${seat.number}: ${seat.status}`);
        tile.title = `Row ${seat.row}, seat ${seat.number}: ${seat.status}`;
        row.append(tile);
      }
      seatContainer.append(row);
    }
    const note = document.createElement("p");
    note.className = "read-only-note";
    note.textContent = "Availability preview only. Booking opens in Sprint 2.";
    seatContainer.append(note);
  } catch (error) {
    showMessage(seatContainer, error.message);
  }
}

loadMovies();

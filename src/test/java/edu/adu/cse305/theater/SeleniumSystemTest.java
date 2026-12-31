package edu.adu.cse305.theater;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import java.nio.file.Path;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.sql.DriverManager;
import java.time.Clock;
import java.time.Duration;
import static org.junit.jupiter.api.Assertions.*;

/** Browser-level success and failure scenarios for every main MVP step. */
class SeleniumSystemTest {
    @TempDir Path temp;
    private TheaterServer server;
    private WebDriver browser;
    private WebDriverWait wait;
    private DemoBrowserRecorder recorder;

    @BeforeEach void start(org.junit.jupiter.api.TestInfo testInfo) throws Exception {
        server = new TheaterServer("127.0.0.1", 0, temp.resolve("system.sqlite3"), Clock.systemUTC());
        server.start();
        ChromeOptions options = new ChromeOptions();
        Path macChrome = Path.of("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome");
        if (Files.exists(macChrome)) options.setBinary(macChrome.toFile());
        options.addArguments("--headless=new", "--no-sandbox", "--window-size=1440,1400");
        browser = new ChromeDriver(options);
        if (Boolean.getBoolean("recordDemo"))
            recorder = new DemoBrowserRecorder((ChromeDriver) browser, testInfo.getTestMethod().orElseThrow().getName());
        wait = new WebDriverWait(browser, Duration.ofSeconds(12));
        browser.get("http://127.0.0.1:" + server.port());
        wait.until(ExpectedConditions.numberOfElementsToBeMoreThan(By.cssSelector(".movie-choice"), 1));
    }
    @AfterEach void stop() throws Exception {
        try { if (recorder != null) recorder.close(); }
        finally {
            if (browser != null) browser.quit();
            if (server != null) server.close();
        }
    }
    private WebElement visible(String selector) {
        return wait.until(ExpectedConditions.visibilityOfElementLocated(By.cssSelector(selector)));
    }
    private void capture(String name) {
        if (!Boolean.getBoolean("captureDemo")) return;
        try {
            Path target = Path.of("docs/assignment5/demo", name);
            Files.createDirectories(target.getParent());
            Files.copy(((TakesScreenshot) browser).getScreenshotAs(OutputType.FILE).toPath(), target,
                    StandardCopyOption.REPLACE_EXISTING);
        } catch (Exception error) { throw new RuntimeException(error); }
    }
    private void chooseOrbit() {
        browser.findElements(By.cssSelector(".movie-choice")).stream()
                .filter(element -> element.getText().contains("The Last Orbit")).findFirst().orElseThrow().click();
        wait.until(ExpectedConditions.numberOfElementsToBeMoreThan(By.cssSelector(".screening-choice"), 1));
        visible("button.seat.free[aria-label='Row A, seat 6: free']");
    }
    private int createBooking() {
        chooseOrbit();
        visible("button.seat.free[aria-label='Row A, seat 6: free']").click();
        visible("#full-name").sendKeys("Demo Customer");
        visible("#email").sendKeys("browser@example.com");
        visible("#book-button").click();
        wait.until(d -> d.findElement(By.id("booking-result")).getText().contains("Pending"));
        String title = browser.findElement(By.cssSelector("#booking-result h3")).getText();
        return Integer.parseInt(title.replaceAll("[^0-9]", ""));
    }

    @Test void catalogShowtimesAndSeatMapHavePositiveAndNegativePaths() {
        assertTrue(browser.getPageSource().contains("Midnight in the Museum"));
        assertFalse(browser.getPageSource().contains("Yesterday's Premiere")); // US1: no future showtime
        chooseOrbit();
        assertEquals(2, browser.findElements(By.cssSelector(".screening-choice")).size());
        assertFalse(browser.getPageSource().contains("Past screening")); // US2 excludes old dates
        assertTrue(browser.findElements(By.cssSelector("button.seat.free")).size() > 0);
        assertEquals(0, browser.findElements(By.cssSelector("button.seat.held,button.seat.taken")).size());
        assertTrue(browser.findElement(By.cssSelector(".seat.held")).isDisplayed());
        assertTrue(browser.findElement(By.cssSelector(".seat.taken")).isDisplayed());
        capture("01-seat-map.png");
    }

    @Test void bookingValidAndInvalidCustomerInput() {
        chooseOrbit();
        visible("button.seat.free[aria-label='Row A, seat 6: free']").click();
        visible("#full-name").sendKeys("Demo Customer");
        visible("#email").sendKeys("invalid-email");
        visible("#book-button").click();
        assertTrue(visible("#booking-error").getText().contains("valid e-mail"));
        browser.findElement(By.id("email")).clear();
        browser.findElement(By.id("email")).sendKeys("browser@example.com");
        browser.findElement(By.id("book-button")).click();
        wait.until(d -> d.findElement(By.id("booking-result")).getText().contains("Pending"));
        assertTrue(browser.findElement(By.id("booking-result")).getText().contains("A6"));
    }

    @Test void failedDemoPaymentCanBeRetriedAndIssuesTicketOnSuccess() {
        createBooking();
        capture("02-pending-booking.png");
        visible("#simulate-failure").click();
        visible("#pay-button").click();
        wait.until(d -> d.findElement(By.id("payment-message")).getText().contains("failed"));
        assertTrue(browser.findElement(By.id("booking-result")).getText().contains("Pending"));
        capture("03-payment-failed.png");
        browser.findElement(By.id("simulate-failure")).click();
        browser.findElement(By.id("pay-button")).click();
        wait.until(d -> d.findElement(By.id("booking-result")).getText().contains("Confirmed"));
        assertTrue(browser.findElement(By.id("booking-result")).getText().contains("Tickets issued"));
        visible(".seat.taken[aria-label='Row A, seat 6: taken']");
        capture("04-confirmed-ticket.png");
    }

    @Test void expiredHoldReleasesSeatAndRejectsCheckout() throws Exception {
        int bookingId = createBooking();
        try (var connection = DriverManager.getConnection("jdbc:sqlite:" + temp.resolve("system.sqlite3"));
             var statement = connection.prepareStatement("UPDATE booking SET expires_at='2020-01-01T00:00:00Z' WHERE id=?")) {
            statement.setInt(1, bookingId);
            statement.executeUpdate();
        }
        visible("#pay-button").click();
        wait.until(d -> d.findElement(By.id("booking-result")).getText().contains("Expired"));
        visible("button.seat.free[aria-label='Row A, seat 6: free']");
        capture("05-expired-hold.png");
    }

    @Test void customerNameCannotExecuteMarkupInTheBrowser() {
        chooseOrbit();
        visible("button.seat.free[aria-label='Row A, seat 6: free']").click();
        visible("#full-name").sendKeys("<img src=x onerror=window.__xss=1>");
        visible("#email").sendKeys("safe@example.com");
        visible("#book-button").click();
        wait.until(d -> d.findElement(By.id("booking-result")).getText().contains("Pending"));
        assertEquals(true, ((JavascriptExecutor) browser).executeScript("return window.__xss === undefined"));
        assertTrue(browser.findElement(By.id("booking-result")).getText().contains("<img"));
    }
}

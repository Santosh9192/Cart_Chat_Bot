// End-to-end click-through of the live app in real Chrome.
// Needs: API on http://localhost:8000 with Ollama running, the Vite dev server on http://127.0.0.1:5173
// (or the production server on http://127.0.0.1:8000 with BASE_URL set).
// Run from frontend/: npm run e2e
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";

const BASE = process.env.BASE_URL || "http://127.0.0.1:5173";
const SHOTS = process.env.SHOT_DIR || path.resolve("..", ".e2e_shots");
const EMAIL = process.env.E2E_EMAIL || "admin@brightcart.local";
const PASSWORD = process.env.E2E_PASSWORD || "brightcart-admin";

function check(condition, message) {
  if (!condition) throw new Error(`CHECK FAILED: ${message}`);
  console.log(`PASS: ${message}`);
}

await mkdir(SHOTS, { recursive: true });

const browser = await chromium.launch({ channel: "chrome", headless: true });
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
page.setDefaultTimeout(180000);

try {
  // 0. Login
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.getByPlaceholder("agent@company.com").fill(EMAIL);
  await page.getByPlaceholder("Your password").fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByText("Needs a human").first().waitFor();
  const overviewText = await page.locator("main").innerText();
  check(/Total tickets/i.test(overviewText) && /Recent tickets/i.test(overviewText), "Login opens the Overview page");
  await page.screenshot({ path: path.join(SHOTS, "0_overview.png"), fullPage: true });

  // 1. New Ticket
  await page.goto(`${BASE}/new`, { waitUntil: "networkidle" });
  await page.getByPlaceholder("customer@example.com").fill("customer@example.com");
  const subject = "Order BC-77123 is late by 6 days";
  await page.getByPlaceholder("For example: Refund not received").fill(subject);
  await page
    .getByPlaceholder("Describe the customer's problem...")
    .fill("My order BC-77123 for a smart watch was supposed to arrive 6 days ago. The tracking has not moved. Please tell me where it is.");
  await page.getByRole("button", { name: "Submit ticket" }).click();
  await page.getByText("Draft reply", { exact: true }).waitFor();
  const resultText = await page.locator("main section").nth(1).innerText();
  check(/Categor/i.test(resultText) && /Priorit/i.test(resultText), "New Ticket shows category and priority");
  check(/Needs human|Auto replied|Approved/.test(resultText), "New Ticket shows a status badge");
  check(/Sources/.test(resultText), "New Ticket shows sources");
  console.log("New Ticket result:\n" + resultText.split("\n").slice(0, 22).join(" | "));
  await page.screenshot({ path: path.join(SHOTS, "1_new_ticket.png"), fullPage: true });

  // 2. Agent Dashboard: search, select, edit, approve
  await page.goto(`${BASE}/tickets`, { waitUntil: "networkidle" });
  await page.getByLabel("Search tickets").fill("BC-77123");
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByText(subject).first().click();
  const replyBox = page.getByLabel(/Reply to customer/i);
  await replyBox.waitFor();
  const original = await replyBox.inputValue();
  check(original.length > 0, "Ticket detail shows a draft reply");
  const edited = "Your order BC-77123 is more than 3 business days late. We opened a courier trace. It takes up to 48 hours.";
  await replyBox.fill(edited);
  // Correct the model label and assign the ticket to the admin.
  await page.getByLabel(/Correct category/i).selectOption("billing");
  await page.getByRole("button", { name: /Save correction/i }).click();
  await page.getByText(/Correction saved/i).waitFor();
  check(true, "Agent can correct the predicted category");
  await page.getByRole("button", { name: /Assign to me/i }).click();
  await page.getByText(/Assigned to: admin@brightcart\.local/i).waitFor();
  check(true, "Agent can assign the ticket to themselves");

  await page.getByRole("button", { name: "Approve reply" }).click();
  await page.getByText("Reply approved.").waitFor();
  check((await replyBox.inputValue()) === edited, "Approved reply keeps the edited text");
  const ticketsText = await page.locator("main").innerText();
  check(/reviewed by admin@brightcart\.local/i.test(ticketsText), "Ticket shows the reviewer");
  check(ticketsText.includes("Approved"), "Ticket list shows Approved status");
  await page.screenshot({ path: path.join(SHOTS, "2_tickets_approved.png"), fullPage: true });

  // 3. Analytics
  await page.goto(`${BASE}/analytics`, { waitUntil: "networkidle" });
  await page.getByText("Tickets by category").waitFor();
  const analyticsText = await page.locator("main").innerText();
  const totalMatch = analyticsText.match(/TOTAL TICKETS\s*\n?\s*(\d+)/i) || analyticsText.match(/Total tickets\s*\n?\s*(\d+)/i);
  check(totalMatch && Number(totalMatch[1]) >= 1, `Analytics shows a ticket total (${totalMatch?.[1]})`);
  check(/Tickets in the last 7 days/.test(analyticsText), "Analytics shows the last 7 days chart");
  await page.screenshot({ path: path.join(SHOTS, "3_analytics.png"), fullPage: true });

  // 4. Ask the Docs
  await page.goto(`${BASE}/ask`, { waitUntil: "networkidle" });
  await page.getByPlaceholder("For example: How long does a refund take?").fill("How long does standard delivery take?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await page.getByText("Answer", { exact: true }).waitFor();
  const askText = await page.locator("main").innerText();
  check(/business days/i.test(askText), "Ask the Docs gives an answer with a time limit");
  check(/Sources/.test(askText), "Ask the Docs shows sources");
  console.log("Ask answer:\n" + askText.split("\n").slice(0, 14).join(" | "));
  await page.screenshot({ path: path.join(SHOTS, "4_ask.png"), fullPage: true });

  // 5. Users page (admin only)
  await page.goto(`${BASE}/users`, { waitUntil: "networkidle" });
  await page.getByText("Team members").waitFor();
  const usersText = await page.locator("main").innerText();
  check(usersText.includes(EMAIL), "Users page lists the admin account");
  await page.screenshot({ path: path.join(SHOTS, "5_users.png"), fullPage: true });

  // 6. Sign out returns to login
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("button", { name: "Sign in" }).waitFor();
  check(true, "Sign out returns to the login page");

  console.log("E2E PASSED");
} catch (error) {
  console.error(error.message);
  await page.screenshot({ path: path.join(SHOTS, "error.png"), fullPage: true }).catch(() => {});
  process.exitCode = 1;
} finally {
  await browser.close();
}

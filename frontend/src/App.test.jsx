import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("./services/api.js", () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}));

import App from "./App.jsx";
import api from "./services/api.js";
import { notifyUnauthorized } from "./services/session.js";

const days = Array.from({ length: 14 }, (_, i) => ({ date: `2026-11-${String(i + 10).padStart(2, "0")}`, count: i === 13 ? 4 : 0 }));
const user = { id: 1, email: "ali@example.com", full_name: "Ali", created_at: "2026-11-29T00:00:00Z" };
const provider = { name: "outscraper", label: "Outscraper", configured: true, env_var: "OUTSCRAPER_API_KEY",
  allows_storage: true, allows_export: true, max_results_limit: 200, policy_note: "Check your plan." };
const google = { ...provider, name: "google_places", label: "Google Places API", configured: false,
  env_var: "GOOGLE_PLACES_API_KEY", allows_storage: false, allows_export: false, max_results_limit: 60 };
const lead = (id, name, extra = {}) => ({ id, search_id: 1, provider: "outscraper", name, category: "Cafe",
  phone: "0300", address: "Lahore", website: "https://a.example", maps_url: "javascript:alert(1)", rating: 4.5,
  business_status: null, status: "new", verified: false, collected_at: "2026-11-29T00:00:00Z",
  created_at: "2026-11-29T00:00:00Z", ai_score: null, ai_summary: null, ai_reasons: null, ai_services: null,
  ai_category: null, ai_model: null, analyzed_at: null, website_signals: null, ...extra });
const unauthorized = () => Promise.reject({ response: { status: 401, data: { detail: "Please sign in." } } });

let routes;
beforeEach(() => {
  routes = {
    "/auth/me": user,
    "/auth/config": { registration_open: true },
    "/ai/status": { configured: true, model: "test-model" },
    "/health": { status: "ok", service: "MapLead AI", version: "0.2.0", environment: "development" },
    "/health/db": { status: "ok", database: "sqlite", version: "3.45" },
    "/stats": { total_leads: 7, total_searches: 3, verified_leads: 2, exported_leads: 5,
      recent_activity: [{ type: "search", title: "Cafe in Lahore", detail: "7 results (completed)", at: "2026-11-29T00:00:00Z" }],
      acquisition: days },
    "/providers": [provider, google],
    "/leads": { items: [lead(1, "Alpha Cafe"), lead(2, "Beta Cafe")], total: 2, page: 1, page_size: 25 },
    "/leads/1/notes": [],
    "/searches": [],
    "/exports": [],
  };
  api.get.mockImplementation((url) => {
    const value = routes[url];
    if (value === "401") return unauthorized();
    return url in routes ? Promise.resolve({ data: value, headers: {} }) : Promise.reject(new Error("no route " + url));
  });
  api.post.mockResolvedValue({ data: {} });
  api.patch.mockResolvedValue({ data: {} });
});
afterEach(() => { cleanup(); vi.clearAllMocks(); });

const open = (path) => { window.history.pushState({}, "", path); return render(<App />); };
const type = (label, value) => fireEvent.change(screen.getByLabelText(label), { target: { value } });

describe("signing in", () => {
  it("sends signed-out visitors to the sign-in page", async () => {
    routes["/auth/me"] = "401";
    open("/leads");
    expect(await screen.findByText("Welcome back.")).toBeTruthy();
    expect(window.location.pathname).toBe("/login");
    expect(screen.queryByText("Alpha Cafe")).toBeNull();
  });

  it("signs in and opens the dashboard", async () => {
    routes["/auth/me"] = "401";
    api.post.mockResolvedValue({ data: user });
    open("/login");
    await screen.findByText("Welcome back.");
    type("Email", "ali@example.com");
    type("Password", "correct-horse-battery");
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("heading", { name: "Dashboard" })).toBeTruthy();
    expect(api.post).toHaveBeenCalledWith("/auth/login", { email: "ali@example.com", password: "correct-horse-battery" });
  });

  it("shows the server's message when sign-in fails", async () => {
    routes["/auth/me"] = "401";
    api.post.mockRejectedValue({ response: { status: 401, data: { detail: "Incorrect email or password." } } });
    open("/login");
    await screen.findByText("Welcome back.");
    type("Email", "ali@example.com");
    type("Password", "wrong");
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(screen.getByText("Incorrect email or password.")).toBeTruthy();
  });

  it("checks the password length before registering", async () => {
    routes["/auth/me"] = "401";
    open("/register");
    await screen.findByText("Create your account");
    type("Email", "new@example.com");
    type("Password", "short");
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText(/at least 10 characters/, { selector: "p[role=alert]" })).toBeTruthy();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("shows a closed-registration notice", async () => {
    routes["/auth/me"] = "401";
    routes["/auth/config"] = { registration_open: false };
    open("/register");
    expect(await screen.findByText("Registration is closed")).toBeTruthy();
  });

  it("signs out when the session expires", async () => {
    open("/leads");
    expect(await screen.findByText("Alpha Cafe")).toBeTruthy();
    act(() => notifyUnauthorized());
    expect(await screen.findByText("Welcome back.")).toBeTruthy();
  });

  it("signs out from the sidebar", async () => {
    open("/");
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(await screen.findByText("Welcome back.")).toBeTruthy();
    expect(api.post).toHaveBeenCalledWith("/auth/logout");
  });
});

describe("pages", () => {
  it("dashboard shows stats, activity and system status", async () => {
    open("/");
    expect(await screen.findByText("Cafe in Lahore")).toBeTruthy();
    expect(screen.getByText("7")).toBeTruthy();
    expect(await screen.findByText(/SQLite 3.45/)).toBeTruthy();
    expect(screen.getByText("Ali")).toBeTruthy();
  });

  it("dashboard shows an error state with retry when the backend is down", async () => {
    api.get.mockImplementation((url) => url === "/stats"
      ? Promise.reject({ code: "ERR_NETWORK" }) : Promise.resolve({ data: routes[url], headers: {} }));
    open("/");
    expect(await screen.findByText(/Cannot reach the backend/)).toBeTruthy();
    expect(screen.getByText("Try again")).toBeTruthy();
  });

  it("leads: lists rows, blocks unsafe links, updates status, selects and opens notes", async () => {
    open("/leads");
    expect(await screen.findByText("Alpha Cafe")).toBeTruthy();
    expect(screen.queryAllByText("Map")).toHaveLength(0); // javascript: URL is not rendered as a link
    expect(screen.getAllByText("Website")).toHaveLength(2);

    fireEvent.change(screen.getByLabelText("Status for Alpha Cafe"), { target: { value: "qualified" } });
    await waitFor(() => expect(api.patch).toHaveBeenCalledWith("/leads/1", { status: "qualified" }));

    expect(screen.getByText(/Export selected \(0\)/).closest("button").disabled).toBe(true);
    fireEvent.click(screen.getByLabelText("Select Alpha Cafe"));
    expect(screen.getByText(/Export selected \(1\)/).closest("button").disabled).toBe(false);

    fireEvent.click(screen.getByLabelText("Notes for Alpha Cafe"));
    const dialog = await screen.findByRole("dialog");
    expect(await within(dialog).findByText("No notes yet.")).toBeTruthy();
  });

  it("leads: empty state", async () => {
    routes["/leads"] = { items: [], total: 0, page: 1, page_size: 25 };
    open("/leads");
    expect(await screen.findByText("No leads yet")).toBeTruthy();
  });

  it("new search: validates, then shows results", async () => {
    api.post.mockResolvedValue({ data: {
      search: { id: 9 }, saved: 1, duplicates: 0, storage_allowed: true,
      results: [{ provider: "outscraper", provider_place_id: "x", name: "Gamma Cafe", website: "https://g.example", rating: 4 }] } });
    open("/search");
    await screen.findByRole("option", { name: "Outscraper" });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("Enter a city.")).toBeTruthy();
    expect(api.post).not.toHaveBeenCalled();

    type("City", "Lahore");
    type("Business category", "Cafe");
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("Gamma Cafe")).toBeTruthy();
    expect(api.post.mock.calls[0][1]).toMatchObject({ provider: "outscraper", city: "Lahore", category: "Cafe", max_results: 20 });
  });

  it("new search: shows a setup notice when no provider is configured", async () => {
    routes["/providers"] = [{ ...provider, configured: false }, google];
    open("/search");
    expect(await screen.findByText(/No data source is set up yet/)).toBeTruthy();
  });

  it("history, exports and settings render", async () => {
    routes["/searches"] = [{ id: 1, provider: "outscraper", country: "Pakistan", city: "Lahore", category: "Cafe",
      max_results: 20, status: "failed", results_count: 0, saved_count: 0, duplicate_count: 0,
      error_message: "Provider rate limit", created_at: "2026-11-29T00:00:00Z", completed_at: null }];
    open("/history");
    expect(await screen.findByText("Provider rate limit")).toBeTruthy();
    cleanup();

    open("/exports");
    expect(await screen.findByText("No exports yet")).toBeTruthy();
    cleanup();

    open("/settings");
    expect(await screen.findByText("Google Places API")).toBeTruthy();
    expect(screen.getByText(/Not set up. Add GOOGLE_PLACES_API_KEY/)).toBeTruthy();
    expect(await screen.findByText(/Ready \(model: test-model\)/)).toBeTruthy();
    expect(screen.getByText("Signed in as ali@example.com")).toBeTruthy();
  });

  it("settings: changing the password checks the length and calls the API", async () => {
    open("/settings");
    await screen.findByText("Signed in as ali@example.com");
    type("Current password", "old-password-123");
    type("New password", "short");
    fireEvent.click(screen.getByRole("button", { name: "Change password" }));
    expect(await screen.findByText(/at least 10 characters/, { selector: "p[role=alert]" })).toBeTruthy();
    expect(api.post).not.toHaveBeenCalled();

    type("New password", "a-much-longer-password");
    fireEvent.click(screen.getByRole("button", { name: "Change password" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/auth/change-password",
      { current_password: "old-password-123", new_password: "a-much-longer-password" }));
  });
});

describe("AI analysis", () => {
  const analyzed = lead(1, "Alpha Cafe", {
    ai_score: 72, ai_summary: "A cozy cafe in Lahore.", ai_reasons: ["Has a contact email", "Uses HTTPS"],
    ai_services: ["Coffee"], ai_category: "Cafe", ai_model: "test-model", analyzed_at: "2026-11-29T00:00:00Z",
    website_signals: { https: true, title: "Alpha", emails: ["hi@a.example"], phones: [], has_contact_form: false,
      mobile_friendly_meta: true, social: { x: "javascript:alert(1)", facebook: "https://facebook.com/alpha" } } });

  it("analyzes a lead and labels AI content separately from website facts", async () => {
    api.post.mockImplementation((url) => Promise.resolve({ data: url === "/leads/1/analyze" ? analyzed : {} }));
    open("/leads");
    fireEvent.click(await screen.findByLabelText("Analyze Alpha Cafe"));
    const dialog = await screen.findByRole("dialog");
    expect(api.post).toHaveBeenCalledWith("/leads/1/analyze", null, { timeout: 90000 });
    expect(within(dialog).getByText(/AI-generated estimate/)).toBeTruthy();
    expect(within(dialog).getByText("A cozy cafe in Lahore.")).toBeTruthy();
    expect(within(dialog).getByText("Summary (AI-generated)")).toBeTruthy();
    expect(within(dialog).getByText("Found on the website (read directly, not AI)")).toBeTruthy();
    expect(within(dialog).getByText("hi@a.example")).toBeTruthy();
    expect(within(dialog).getByText("facebook")).toBeTruthy();
    expect(within(dialog).queryByText("x")).toBeNull(); // javascript: link is dropped
  });

  it("shows the score of analyzed leads and opens the details", async () => {
    routes["/leads"] = { items: [analyzed], total: 1, page: 1, page_size: 25 };
    open("/leads");
    fireEvent.click(await screen.findByLabelText(/AI score 72 for Alpha Cafe/));
    expect(await screen.findByText("Why this score (AI-generated)")).toBeTruthy();
  });

  it("explains when AI is not set up", async () => {
    routes["/ai/status"] = { configured: false, model: "m" };
    open("/leads");
    const button = await screen.findByLabelText("Analyze Alpha Cafe");
    await waitFor(() => expect(button.disabled).toBe(true));
    expect(button.title).toMatch(/GROQ_API_KEY/);
  });

  it("filters by AI score", async () => {
    open("/leads");
    await screen.findByText("Alpha Cafe");
    fireEvent.change(screen.getByLabelText("Filter by AI score"), { target: { value: "60" } });
    await waitFor(() => expect(api.get.mock.calls.some(([u, c]) => u === "/leads" && c?.params?.min_score === 60)).toBe(true));
  });
});

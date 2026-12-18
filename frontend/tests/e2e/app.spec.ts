import { expect, test } from "@playwright/test";

test.describe("OneSpace AI End-to-End Flow", () => {
  test("public landing, registration, project creation, provider hub, and IDE navigation", async ({
    page,
  }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Every AI. One Workspace." })).toBeVisible();

    // Navigate to Sign-in / Register
    await page.goto("/signin?mode=register");
    const uniqueEmail = `e2e_${Date.now()}@example.com`;
    await page.getByPlaceholder("Alex Rivera").fill("E2E Tester");
    await page.getByPlaceholder("you@example.com").fill(uniqueEmail);
    await page.getByPlaceholder("Minimum 8 characters").fill("StrongPass123!");
    await page.getByRole("button", { name: "Create Account" }).click();

    // Should land on Dashboard
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();

    // Create a Project
    await page.getByRole("link", { name: "Projects" }).first().click();
    await expect(page).toHaveURL(/\/projects/);
    await page.getByPlaceholder("Project name (e.g. SaaS Billing API)").fill("E2E Project");
    await page.getByRole("button", { name: "Create Project" }).click();
    await expect(page.getByText("E2E Project")).toBeVisible();

    // Navigate to Provider Hub & Models
    await page.getByRole("link", { name: "Provider Hub" }).click();
    await expect(page.getByRole("heading", { name: "Provider Hub" })).toBeVisible();

    await page.getByRole("link", { name: "Models" }).click();
    await expect(page.getByText("GPT-4o")).toBeVisible();
    await expect(page.getByText("Gemini 2.5 Flash")).toBeVisible();

    // Navigate to Usage Analytics & Coding IDE
    await page.getByRole("link", { name: "Usage Analytics" }).click();
    await expect(page.getByRole("heading", { name: "Usage Analytics" })).toBeVisible();

    await page.getByRole("link", { name: "Coding IDE" }).click();
    await expect(page.getByText("AI Code Assistant")).toBeVisible();
  });
});

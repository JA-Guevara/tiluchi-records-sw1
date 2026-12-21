import { expect, test } from "@playwright/test";

test("sin sesión, la web lleva al inicio de sesión", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/iniciar-sesion/);
  await expect(page.getByRole("heading", { name: "Iniciar sesión" })).toBeVisible();
});

const { test, expect } = require('@playwright/test');

test('Streamlit application responds and renders a page', async ({ page }) => {
  const response = await page.goto('/');
  expect(response, 'The browser did not receive an HTTP response').not.toBeNull();
  expect(response.status(), 'The application returned an HTTP error').toBeLessThan(400);
  await expect(page.locator('body')).toBeVisible();
  await expect(page.locator('body')).not.toContainText(/internal server error/i);
  await page.screenshot({ path: 'test-results/application-homepage.png', fullPage: true });
});

test('Application does not show a Streamlit exception on initial load', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText(/an error has occurred/i)).toHaveCount(0);
  await expect(page.getByText(/traceback \(most recent call last\)/i)).toHaveCount(0);
});

test('Browser does not report uncaught page errors during initial load', async ({ page }) => {
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  await page.goto('/');
  await page.waitForTimeout(2000);
  expect(pageErrors, pageErrors.join('\n')).toEqual([]);
});
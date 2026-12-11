const { test, expect } = require('@playwright/test');
const path = require('path');

test('CSV uploader accepts a valid sample file', async ({ page }) => {
  await page.goto('/');
  const fileInput = page.locator('input[type="file"]').first();
  await expect(fileInput, 'No file upload control was found on the current page').toBeAttached();
  await fileInput.setInputFiles(path.join(__dirname, 'fixtures', 'sample_data.csv'));
  await expect(page.getByText('sample_data.csv', { exact: false })).toBeVisible({ timeout: 20000 });
});

test('File upload control is present and enabled', async ({ page }) => {
  await page.goto('/');
  const fileInput = page.locator('input[type="file"]').first();
  await expect(fileInput, 'No file upload control was found on the current page').toBeAttached();
  await expect(fileInput).toBeEnabled();
});
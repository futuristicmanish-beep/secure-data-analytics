const { test, expect } = require('@playwright/test');

const email = process.env.TEST_USER_EMAIL;
const password = process.env.TEST_USER_PASSWORD;
const emailLabel = process.env.LOGIN_EMAIL_LABEL || 'Email';
const passwordLabel = process.env.LOGIN_PASSWORD_LABEL || 'Password';
const loginButton = process.env.LOGIN_BUTTON_NAME || 'Login';

test('Configured test account can sign in', async ({ page }) => {
  test.skip(!email || !password, 'Set TEST_USER_EMAIL and TEST_USER_PASSWORD to enable this test.');
  await page.goto('/');
  await page.getByLabel(emailLabel, { exact: false }).fill(email);
  await page.getByLabel(passwordLabel, { exact: false }).fill(password);
  await page.getByRole('button', { name: loginButton, exact: false }).click();
  await expect(page.getByLabel(emailLabel, { exact: false })).toHaveCount(0, { timeout: 15000 });
});
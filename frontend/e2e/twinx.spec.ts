import { test, expect } from '@playwright/test';

const ADMIN_EMAIL = process.env.E2E_EMAIL || 'admin@twinx.io';
const ADMIN_PASSWORD = process.env.E2E_PASSWORD || '';

test.describe('TWINX End-to-End Platform Workflows', () => {
  test.skip(!ADMIN_PASSWORD, 'Set E2E_PASSWORD and start backend + frontend to execute E2E suite.');

  test('login, navigate simulation, ECU, CAN, AI diagnostics, and reports', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('button', { name: /sign in to twinx/i })).toBeVisible();

    await page.locator('input[type="email"]').fill(ADMIN_EMAIL);
    await page.locator('input[type="password"]').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: /sign in to twinx/i }).click();

    await expect(page.getByText('Command Overview')).toBeVisible();

    // Digital Twin simulation page
    await page.getByRole('link', { name: 'Digital Twin' }).click();
    await expect(page.getByText('Digital Twin Console')).toBeVisible();

    // Virtual ECU Lab
    await page.getByRole('link', { name: 'Virtual ECU Lab' }).click();
    await expect(page.getByText('UDS-Style Diagnostic Console')).toBeVisible();

    // CAN Analyzer
    await page.getByRole('link', { name: 'CAN Analyzer' }).click();
    await expect(page.getByText('CAN Bus Analyzer')).toBeVisible();

    // AI Diagnostics
    await page.getByRole('link', { name: 'AI Diagnostics' }).click();
    await expect(page.getByText('AI & ML Diagnostics')).toBeVisible();

    // Reports
    await page.getByRole('link', { name: 'Reports' }).click();
    await expect(page.getByText('Equipment Health Report')).toBeVisible();
  });
});

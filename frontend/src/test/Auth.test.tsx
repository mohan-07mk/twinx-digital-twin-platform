import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import { LoginPage } from '../pages/LoginPage';
import { StatusBadge, HealthBar, KpiCard } from '../components/ui';
import { api } from '../services/api';

vi.mock('../services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    interceptors: { request: { use: vi.fn() } },
  },
  getWsUrl: vi.fn(() => 'ws://localhost:8000/ws/telemetry'),
  downloadReport: vi.fn().mockResolvedValue(undefined),
}));

describe('Core UI components', () => {
  it('renders StatusBadge with semantic label', () => {
    render(<StatusBadge status="critical" />);
    expect(screen.getByText('critical')).toBeInTheDocument();
  });

  it('renders HealthBar percentage accurately', () => {
    render(<HealthBar score={84.5} />);
    expect(screen.getByText('84.5%')).toBeInTheDocument();
  });

  it('renders KpiCard value and subtitle', () => {
    render(<KpiCard label="Avg Health" value="96.2%" sub="Nominal" accent="lime" />);
    expect(screen.getByText('Avg Health')).toBeInTheDocument();
    expect(screen.getByText('96.2%')).toBeInTheDocument();
    expect(screen.getByText('Nominal')).toBeInTheDocument();
  });
});

describe('Authentication flow', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it('renders empty login form without hardcoded passwords', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );
    const inputs = document.querySelectorAll('input');
    expect(inputs[0]).toHaveValue('');
    expect(inputs[1]).toHaveValue('');
    expect(screen.getByRole('button', { name: /sign in to twinx/i })).toBeInTheDocument();
    expect(screen.queryByText(/TwinxAdmin!2026/i)).not.toBeInTheDocument();
  });

  it('shows API error message on invalid credentials', async () => {
    vi.mocked(api.post).mockRejectedValueOnce({
      response: { data: { detail: 'Invalid email or password' } },
    });
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );
    const inputs = document.querySelectorAll('input');
    await user.type(inputs[0], 'bad@twinx.io');
    await user.type(inputs[1], 'wrongpass');
    await user.click(screen.getByRole('button', { name: /sign in to twinx/i }));

    await waitFor(() => {
      expect(screen.getByText('Invalid email or password')).toBeInTheDocument();
    });
  });

  it('toggles between login and registration modes', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );
    await user.click(screen.getByRole('button', { name: /register engineer profile/i }));
    expect(screen.getByRole('button', { name: /create engineer account/i })).toBeInTheDocument();
  });
});

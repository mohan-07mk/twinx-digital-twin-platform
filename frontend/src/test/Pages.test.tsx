import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { ReportsPage } from '../pages/ReportsPage';
import { AiDiagnosticsPage } from '../pages/AiDiagnosticsPage';
import { VirtualEcuPage } from '../pages/VirtualEcuPage';
import { AutomatedTestingPage } from '../pages/AutomatedTestingPage';
import { CanAnalyzerPage } from '../pages/CanAnalyzerPage';
import { api, downloadReport } from '../services/api';

vi.mock('../services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    interceptors: { request: { use: vi.fn() } },
  },
  getWsUrl: vi.fn(() => 'ws://localhost:8000/ws/telemetry'),
  downloadReport: vi.fn().mockResolvedValue(undefined),
}));

vi.mock('../context/TelemetryContext', () => ({
  useTelemetry: () => ({
    equipment: [
      {
        id: 1,
        equipment_code: 'ELV-001',
        name: 'Tower A Elevator',
        equipment_type: 'industrial_elevator',
        category: 'industrial',
        description: 'Test twin',
        status: 'online',
        health_score: 97.0,
        operating_hours: 120.5,
        current_parameters: { temperature: 48.2, vibration: 1.5, voltage: 400.1, current: 27.5 },
        created_at: '2026-12-24T00:00:00Z',
        updated_at: '2026-12-24T00:00:00Z',
      },
    ],
    simulations: [],
    liveHistory: { 1: [] },
    liveCanFrames: [
      {
        id: 10,
        arbitration_id: 256,
        arbitration_id_hex: '0x100',
        message_name: 'EngineStatus',
        source_node: 'ECU',
        direction: 'TX',
        dlc: 8,
        data_hex: '00 20 80 50 2A 40 00 00',
        decoded_signals: { EngineRPM: 2048, CoolantTemp: 88 },
        bus_mode: 'virtual_internal',
        is_error_frame: false,
        timestamp: '2026-12-24T12:00:00Z',
      },
    ],
    wsConnected: true,
    lastTickAt: '2026-12-24T12:00:00Z',
    refreshEquipment: vi.fn(),
  }),
}));

describe('Major TWINX dashboard pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('ReportsPage triggers PDF and CSV downloads', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ReportsPage />
      </MemoryRouter>
    );
    expect(screen.getByText('Equipment Health Report')).toBeInTheDocument();
    const pdfButtons = screen.getAllByRole('button', { name: /pdf report/i });
    const csvButtons = screen.getAllByRole('button', { name: /csv export/i });
    await user.click(pdfButtons[0]);
    await user.click(csvButtons[0]);
    expect(downloadReport).toHaveBeenCalledWith('health', 'pdf');
    expect(downloadReport).toHaveBeenCalledWith('health', 'csv');
  });

  it('AiDiagnosticsPage displays real metrics and transparency note', async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url === '/ai/model-metrics') {
        return Promise.resolve({
          data: {
            models_loaded: true,
            dataset_rows: 5760,
            test_rows: 1440,
            dataset_note: 'Disjoint simulation trajectories, NOT real fleet data.',
            isolation_forest: { f1_score: 0.8644, precision: 0.9908, recall: 0.7667, confusion_matrix: [[171, 9], [294, 966]] },
            random_forest: { f1_weighted: 1.0, feature_importances: { temp_norm: 0.25 } },
          },
        });
      }
      return Promise.resolve({ data: [] });
    });
    render(<AiDiagnosticsPage />);
    await waitFor(() => {
      expect(screen.getByText('86.4%')).toBeInTheDocument();
      expect(screen.getByText(/Disjoint simulation trajectories/i)).toBeInTheDocument();
    });
  });

  it('VirtualEcuPage loads ECUs, signals, and DTC history', async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url === '/ecu') {
        return Promise.resolve({
          data: [
            {
              id: 1,
              ecu_code: 'ECU-PT-01',
              name: 'Engine Control Unit',
              ecu_type: 'ECU',
              equipment_id: 1,
              status: 'active',
              comm_status: 'online',
              diag_status: 'healthy',
              firmware_version: '2.4.1-sim',
              can_tx_id: '0x100',
              last_heartbeat: '2026-12-24T12:00:00Z',
              active_dtc_count: 0,
            },
          ],
        });
      }
      if (url.includes('/signals')) {
        return Promise.resolve({
          data: [
            { id: 1, ecu_id: 1, signal_name: 'EngineRPM', value: 2400, unit: 'RPM', min_value: 600, max_value: 6200, status: 'valid', updated_at: '2026-12-24T12:00:00Z' },
          ],
        });
      }
      return Promise.resolve({ data: [] });
    });

    render(<VirtualEcuPage />);
    await waitFor(() => {
      expect(screen.getAllByText('ECU-PT-01').length).toBeGreaterThan(0);
      expect(screen.getByText('EngineRPM')).toBeInTheDocument();
    });
  });

  it('AutomatedTestingPage renders suite KPIs and executes tests', async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url === '/tests') {
        return Promise.resolve({
          data: [{ id: 1, suite_code: 'SUITE-ECU-CORE', name: 'Core Suite', description: '', category: 'ecu', test_cases: [{ id: 1 }] }],
        });
      }
      if (url === '/ecu') {
        return Promise.resolve({ data: [{ id: 1, ecu_code: 'ECU-PT-01', ecu_type: 'ECU' }] });
      }
      return Promise.resolve({
        data: [
          {
            id: 1,
            run_id: 'RUN-TEST01',
            test_case_id: 1,
            test_code: 'TC-001',
            test_name: 'ECU Startup',
            category: 'ecu_startup',
            ecu_id: 1,
            status: 'PASS',
            expected_value: '0x7E',
            actual_value: 'SID=0x7E',
            error_details: null,
            duration_ms: 1.25,
            executed_by: 'admin@twinx.io',
            executed_at: '2026-12-24T12:00:00Z',
          },
        ],
      });
    });
    vi.mocked(api.post).mockResolvedValueOnce({ data: [] });

    const user = userEvent.setup();
    render(<AutomatedTestingPage />);
    await waitFor(() => {
      expect(screen.getByText('TC-001')).toBeInTheDocument();
      expect(screen.getByText('100.0%')).toBeInTheDocument();
    });
    await user.click(screen.getByRole('button', { name: /execute test suite/i }));
    expect(api.post).toHaveBeenCalledWith('/tests/execute', { suite_id: 1, ecu_id: 1 });
  });

  it('CanAnalyzerPage displays virtual bus badge and live decoded frame', async () => {
    vi.mocked(api.get).mockResolvedValueOnce({
      data: { bus_mode: 'virtual_internal', dbc_backend: 'pure_python_fallback' },
    });
    render(<CanAnalyzerPage />);
    await waitFor(() => {
      expect(screen.getByText(/virtual_internal/i)).toBeInTheDocument();
      expect(screen.getByText('0x100')).toBeInTheDocument();
      expect(screen.getByText('EngineStatus')).toBeInTheDocument();
    });
  });
});

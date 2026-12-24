import React, { useState } from 'react';
import { Download, FileText } from 'lucide-react';
import { downloadReport } from '../services/api';
import { PageHeader } from '../components/ui';

const REPORTS = [
  { id: 'health', title: 'Equipment Health Report', desc: 'Current status, health index, operating hours, and live sensor snapshot for every digital twin.' },
  { id: 'diagnostics', title: 'Diagnostic Trouble Code (DTC) Report', desc: 'Active and historical DTCs with severity, timestamps, source engine, and descriptions.' },
  { id: 'anomaly', title: 'AI Anomaly Detection Report', desc: 'Isolation Forest & Random Forest anomaly predictions, scores, and parameter explanations.' },
  { id: 'maintenance', title: 'Predictive Maintenance Report', desc: 'Risk ratings, priority tiers, maintenance windows, and engineering recommendations.' },
  { id: 'tests', title: 'Automated ECU Test Report', desc: 'Pass/fail verification matrix, expected vs. actual values, and execution durations.' },
];

export const ReportsPage: React.FC = () => {
  const [downloading, setDownloading] = useState<string | null>(null);

  const handleDownload = async (type: string, format: 'pdf' | 'csv') => {
    const key = `${type}_${format}`;
    setDownloading(key);
    try {
      await downloadReport(type, format);
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Engineering Reports"
        subtitle="Generate downloadable PDF (ReportLab) and CSV exports directly from live database records"
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {REPORTS.map((r) => (
          <div key={r.id} className="twinx-card flex flex-col justify-between p-5">
            <div>
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#00D1FF]/15 text-[#00D1FF]">
                <FileText className="h-4 w-4" />
              </div>
              <h3 className="mt-3 text-sm font-bold text-white">{r.title}</h3>
              <p className="mt-1 text-xs text-[#8B9BB0]">{r.desc}</p>
            </div>
            <div className="mt-4 flex gap-2">
              <button
                onClick={() => handleDownload(r.id, 'pdf')}
                disabled={downloading === `${r.id}_pdf`}
                className="twinx-btn-primary flex-1"
              >
                <Download className="h-3.5 w-3.5" />
                {downloading === `${r.id}_pdf` ? 'Generating...' : 'PDF Report'}
              </button>
              <button
                onClick={() => handleDownload(r.id, 'csv')}
                disabled={downloading === `${r.id}_csv`}
                className="twinx-btn-secondary flex-1"
              >
                <Download className="h-3.5 w-3.5" />
                {downloading === `${r.id}_csv` ? 'Exporting...' : 'CSV Export'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

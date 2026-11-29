import React, { useEffect, useState } from 'react';
import { BarChart3, X } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export const EvalDashboardModal: React.FC<Props> = ({ isOpen, onClose }) => {
  const [report, setReport] = useState<string>('');

  useEffect(() => {
    if (!isOpen) return;
    fetch('/api/v1/plan/llm-eval')
      .then((response) => response.json())
      .then((data) => setReport(data.report || 'No evaluation report is available yet.'));
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60">
      <div className="max-w-3xl w-full max-h-[85vh] overflow-hidden rounded-3xl bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b p-5">
          <div className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-brand-600" />
            <h2 className="text-lg font-bold">LLM Evaluation Dashboard</h2>
          </div>
          <button onClick={onClose} aria-label="Close" className="rounded-lg p-1 text-slate-400">
            <X className="h-5 w-5" />
          </button>
        </div>
        <pre className="max-h-[70vh] overflow-auto whitespace-pre-wrap p-5 text-xs leading-relaxed text-slate-700">
          {report}
        </pre>
      </div>
    </div>
  );
};

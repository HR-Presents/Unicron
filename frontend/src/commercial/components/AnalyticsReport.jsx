import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  FileText,
  Sparkles,
  LoaderCircle,
  Download
} from 'lucide-react';

function Markdown({ children }) {
  return (
    <ReactMarkdown
      skipHtml
      components={{
        img: () => null,
        a: ({ children }) => <span>{children}</span>
      }}
    >
      {children}
    </ReactMarkdown>
  );
}

export default function AnalyticsReport({ digest }) {
  const [report, setReport] = useState('');
  const [interpretation, setInterpretation] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const controller = useRef(null);

  useEffect(() => {
    return () => controller.current?.abort();
  }, []);

  async function generate(kind) {
    if (controller.current || !digest) return;

    const request = new AbortController();
    controller.current = request;

    setBusy(kind);
    setError('');

    try {
      const isAI = kind === 'interpret';

      const response = await fetch(
        `/api/rag/analytics/${encodeURIComponent(digest)}/${kind}`,
        {
          method: isAI ? 'POST' : 'GET',
          signal: request.signal
        }
      );

      if (!response.ok) {
        throw new Error(
          `Report generation failed (${response.status})`
        );
      }

      const result = await response.json();

      if (result.sha256 !== digest) {
        throw new Error('Document identity mismatch');
      }

      if (isAI) {
        setInterpretation(result.interpretation || '');
        if (result.statistical_report) {
          setReport(result.statistical_report);
        }
      } else {
        setReport(result.report || '');
      }

    } catch (err) {
      if (err.name !== 'AbortError') {
        setError(err.message);
      }
    } finally {
      controller.current = null;
      if (!request.signal.aborted) setBusy('');
    }
  }

  function download() {
    const content = [
      '# UNICRON Analytical Report',
      '',
      report,
      interpretation
        ? '\n# AI commentary — unverified\n\n' + interpretation
        : ''
    ].join('\n');

    const url = URL.createObjectURL(
      new Blob([content], { type: 'text/markdown' })
    );

    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'UNICRON-report.md';
    anchor.click();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <section className="an-section an-report">
      <h3>Analytical intelligence</h3>

      <p className="an-note">
        Generate calculated findings or request an optional
        AI interpretation of the dataset.
      </p>

      <div className="an-report-actions">
        <button
          className="an-export"
          disabled={!!busy || !digest}
          onClick={() => generate('report')}
        >
          {busy === 'report'
            ? <LoaderCircle size={15} className="spinner" />
            : <FileText size={15} />}
          Statistical report
        </button>

        <button
          className="an-export"
          disabled={!!busy || !digest}
          onClick={() => generate('interpret')}
        >
          {busy === 'interpret'
            ? <LoaderCircle size={15} className="spinner" />
            : <Sparkles size={15} />}
          AI interpretation
        </button>

        {!!(report || interpretation) && (
          <button
            className="an-export"
            onClick={download}
          >
            <Download size={15} />
            Download
          </button>
        )}
      </div>

      {error && (
        <p role="alert" className="an-warning">
          {error}
        </p>
      )}

      {report && (
        <div className="an-report-content">
          <div className="an-report-label">
            Calculated statistical findings
          </div>
          <Markdown>{report}</Markdown>
        </div>
      )}

      {interpretation && (
        <details className="an-ai-commentary">
          <summary>AI commentary · Unverified</summary>

          <p className="an-note">
            AI-generated observations may contain errors.
            Refer to the calculated statistical findings
            for numerical results.
          </p>

          <Markdown>{interpretation}</Markdown>
        </details>
      )}
    </section>
  );
}

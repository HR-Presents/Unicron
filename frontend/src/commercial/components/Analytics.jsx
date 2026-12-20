import AnalyticsReport from './AnalyticsReport.jsx';
import React, { useState } from 'react';
import {
  ChartNoAxesCombined,
  Download,
  Database,
  ShieldCheck
} from 'lucide-react';

const format = value =>
  typeof value === 'number' && Number.isFinite(value)
    ? value.toLocaleString(undefined, {
        maximumFractionDigits: 2
      })
    : '—';

function Metric({ label, value, detail }) {
  return (
    <div className="an-metric">
      <span>{label}</span>
      <strong>{value}</strong>
      {detail && <small>{detail}</small>}
    </div>
  );
}

function TrendChart({ data }) {
  const valid = data.filter(
    item => Number.isFinite(item.value)
  );

  if (!valid.length) {
    return <p>No numerical observations.</p>;
  }

  const width = 680;
  const height = 240;
  const left = 80;
  const right = 660;
  const top = 20;
  const bottom = 205;

  const min = Math.min(0, ...valid.map(d => d.value));
  const max = Math.max(0, ...valid.map(d => d.value));
  const range = max - min || 1;

  const first = data[0].row;
  const last = data[data.length - 1].row;

  const x = row =>
    left + (row - first) /
      (last - first || 1) * (right - left);

  const y = value =>
    bottom - (value - min) /
      range * (bottom - top);

  let path = '';
  let connected = false;

  for (const point of data) {
    if (!Number.isFinite(point.value)) {
      connected = false;
      continue;
    }

    path += `${connected ? 'L' : 'M'} ${
      x(point.row)
    } ${y(point.value)} `;

    connected = true;
  }

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="an-chart"
      role="img"
      aria-label="Numerical values in original row order"
    >
      {Array.from({ length: 5 }, (_, i) => {
        const value = min + range * i / 4;
        const position = y(value);

        return (
          <g key={i}>
            <line
              x1={left}
              x2={right}
              y1={position}
              y2={position}
              stroke="currentColor"
              opacity=".09"
            />
            <text
              x={left - 10}
              y={position + 4}
              textAnchor="end"
              fill="currentColor"
              fontSize="10"
              opacity=".65"
            >
              {format(value)}
            </text>
          </g>
        );
      })}

      <path
        d={path}
        fill="none"
        stroke="#8daac9"
        strokeWidth="2.5"
        strokeLinejoin="round"
        strokeLinecap="round"
      />

      {valid.map(point => (
        <circle
          key={point.row}
          cx={x(point.row)}
          cy={y(point.value)}
          r={valid.length > 50 ? 2 : 4}
          fill="#8daac9"
        >
          <title>
            Row {point.row}: {format(point.value)}
          </title>
        </circle>
      ))}

      <text
        x={left}
        y="228"
        fontSize="10"
        fill="currentColor"
      >
        Row {first}
      </text>

      <text
        x={right}
        y="228"
        fontSize="10"
        textAnchor="end"
        fill="currentColor"
      >
        Row {last}
      </text>
    </svg>
  );
}

function Distribution({ bins }) {
  const maximum = Math.max(
    1,
    ...bins.map(bin => bin.count)
  );

  return (
    <div className="an-distribution">
      {bins.map((bin, i) => (
        <div className="an-bar-row" key={i}>
          <div>
            <span>
              {format(bin.lower)} – {format(bin.upper)}
            </span>
            <strong>{bin.count}</strong>
          </div>
          <div className="an-track">
            <i style={{
              width: `${bin.count / maximum * 100}%`
            }} />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function Analytics({ data }) {
  const numeric = data.numeric_analysis || {};
  const columns = Object.keys(numeric);

  const [selected, setSelected] = useState(
    columns[0] || ''
  );

  const [view, setView] = useState('Trend');

  const column = columns.includes(selected)
    ? selected
    : columns[0];

  const stats = numeric[column] || {};
  const trend = data.trends?.[column] || {};
  const quality = data.quality || {};

  function exportReport() {
    const blob = new Blob(
      [JSON.stringify(data, null, 2)],
      { type: 'application/json' }
    );

    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');

    anchor.href = url;
    anchor.download = 'UNICRON-analysis.json';
    anchor.click();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <article className="an-panel">

      <header className="an-header">
        <div className="an-heading">
          <ChartNoAxesCombined size={21} />
          <div>
            <h2>Dataset intelligence</h2>
            <p>{data.document}</p>
          </div>
        </div>

        <button
          className="an-export"
          onClick={exportReport}
          title="Export analytical report"
        >
          <Download size={15} />
          Export
        </button>
      </header>

      <div className="an-grid">
        <Metric
          label="Records"
          value={format(data.rows)}
          detail={`${data.columns} columns`}
        />

        <Metric
          label="Completeness"
          value={
            quality.completeness_percent == null
              ? '—'
              : `${format(quality.completeness_percent)}%`
          }
        />

        <Metric
          label="Duplicate rows"
          value={format(quality.duplicate_rows)}
        />
      </div>

      {!!columns.length && (
        <section className="an-section">

          <div className="an-section-header">
            <h3>Data explorer</h3>

            <select
              value={column}
              aria-label="Numerical column"
              onChange={e => setSelected(e.target.value)}
            >
              {columns.map(name => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </div>

          <div className="an-grid">
            <Metric
              label="Total"
              value={format(stats.sum)}
            />
            <Metric
              label="Average"
              value={format(stats.mean)}
            />
            <Metric
              label="First-to-last change"
              value={
                trend.percentage_change == null
                  ? '—'
                  : `${format(trend.percentage_change)}%`
              }
              detail="Original row order"
            />
          </div>

          <div className="an-tabs">
            {['Trend', 'Distribution', 'Statistics'].map(
              name => (
                <button
                  key={name}
                  aria-pressed={view === name}
                  className={view === name ? 'active' : ''}
                  onClick={() => setView(name)}
                >
                  {name}
                </button>
              )
            )}
          </div>

          {view === 'Trend' && (
            <>
              <TrendChart
                data={data.chart_data?.[column] || []}
              />
              <p className="an-note">
                Original row order · Up to 200 sampled
                observations
              </p>
            </>
          )}

          {view === 'Distribution' && (
            <Distribution
              bins={data.distributions?.[column] || []}
            />
          )}

          {view === 'Statistics' && (
            <div className="an-statistics">
              {Object.entries(stats).map(([key, value]) => (
                <div key={key}>
                  <span>{key.replaceAll('_', ' ')}</span>
                  <strong>{format(value)}</strong>
                </div>
              ))}
            </div>
          )}

        </section>
      )}

      <section className="an-section">
        <h3>Data quality</h3>

        <div className="an-statistics">
          <div>
            <span>Missing cells</span>
            <strong>{format(quality.missing_cells)}</strong>
          </div>
          <div>
            <span>Unique rows</span>
            <strong>{format(quality.unique_rows)}</strong>
          </div>
          <div>
            <span>Potential outliers in selected column</span>
            <strong>{format(stats.potential_outliers)}</strong>
          </div>
        </div>

        {(data.warnings || []).map((warning, i) => (
          <p className="an-warning" key={i}>{warning}</p>
        ))}
      </section>

      {!!data.correlations?.length && (
        <section className="an-section">
          <h3>Numerical relationships</h3>

          {data.correlations.slice(0, 8).map((item, i) => (
            <div className="an-correlation" key={i}>
              <span>{item.first} / {item.second}</span>
              <strong>{item.correlation.toFixed(4)}</strong>
            </div>
          ))}

          <p className="an-note">
            Pearson correlation does not establish causation.
          </p>
        </section>
      )}

      {!!Object.keys(data.categorical_analysis || {}).length && (
        <section className="an-section">
          <h3>Categorical profiles</h3>

          {Object.entries(data.categorical_analysis).map(
            ([name, values]) => (
              <details className="an-category" key={name}>
                <summary>{name}</summary>
                {values.map((item, i) => (
                  <div className="an-correlation" key={i}>
                    <span>{item.category}</span>
                    <strong>{format(item.count)}</strong>
                  </div>
                ))}
              </details>
            )
          )}
        </section>
      )}

      <AnalyticsReport
        key={data.sha256 || data.document}
        digest={data.sha256}
      />

      <footer className="an-footer">
        <ShieldCheck size={14} />
        Deterministic analysis
        <Database size={14} />
        Local processing
      </footer>

    </article>
  );
}

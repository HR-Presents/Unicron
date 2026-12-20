import React from 'react';

export default function VoiceMeter({
  level = 0,
  active = false
}) {
  const amplitude = active
    ? Math.max(0, Math.min(1, level))
    : 0;

  return (
    <div
      className="voice-meter"
      role="meter"
      aria-label="Microphone input level"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(amplitude * 100)}
    >
      {Array.from({ length: 31 }, (_, i) => {
        const distance = Math.abs(i - 15) / 15;
        const envelope = Math.pow(1 - distance, 1.4);

        const variation =
          0.45 + 0.55 * Math.abs(Math.sin(i * 1.7));

        const height =
          3 + amplitude * envelope * variation * 52;

        return (
          <span
            key={i}
            style={{
              height: `${height}px`,
              opacity: active
                ? 0.3 + envelope * 0.7
                : 0.2
            }}
          />
        );
      })}
    </div>
  );
}

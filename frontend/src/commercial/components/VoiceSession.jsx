import React, { useState, useRef, useEffect } from 'react';
import { Mic, Square, X, AudioLines } from 'lucide-react';
import VoiceMeter from './VoiceMeter.jsx';
import { startRecording } from '../services/recorder.js';
import { api } from '../services/api.js';

export default function VoiceSession({ onClose, onQuestion, onCancelQuestion }) {
  const [phase, setPhase] = useState('ready');
  const [level, setLevel] = useState(0);
  const [transcript, setTranscript] = useState('');
  const [answer, setAnswer] = useState('');
  const [error, setError] = useState('');

  const session = useRef(0);
  const running = useRef(false);
  const recorder = useRef(null);
  const playback = useRef(null);
  const request = useRef(null);
  const release = useRef(null);
  const questionHandler = useRef(onQuestion);
  const cancelHandler = useRef(onCancelQuestion);
  const questionPending = useRef(false);
  cancelHandler.current = onCancelQuestion;

  questionHandler.current = onQuestion;

  function stopPlayback() {
    const current = playback.current;
    playback.current = null;

    if (current) {
      current.audio.pause();
      URL.revokeObjectURL(current.url);
      current.resolve();
    }
  }

  function stop() {
    session.current += 1;
    running.current = false;

    if (questionPending.current) {
      questionPending.current = false;
      cancelHandler.current?.();
    }
    request.current?.abort();
    request.current = null;

    release.current?.();
    release.current = null;

    const current = recorder.current;
    recorder.current = null;

    if (current) {
      current.cancel().catch(() => {});
    }

    stopPlayback();
  }

  useEffect(() => {
    return () => stop();
  }, []);

  async function speak(text, id) {
    const controller = new AbortController();
    request.current = controller;

    const response = await fetch('/api/rag/voice/speak', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text
          .replace(/\[S\d+\]/g, '')
          .replace(/[#*`]/g, '')
          .slice(0, 6000)
      }),
      signal: controller.signal
    });

    if (!response.ok) {
      throw new Error('Speech synthesis failed');
    }

    const blob = await response.blob();

    if (session.current !== id) return;

    request.current = null;

    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);

    await new Promise((resolve, reject) => {
      playback.current = { audio, url, resolve };

      audio.onended = stopPlayback;

      audio.onerror = () => {
        reject(new Error('Audio playback failed'));
        stopPlayback();
      };

      audio.play().catch(error => {
        reject(error);
        stopPlayback();
      });
    });
  }

  async function start() {
    if (running.current) return;

    running.current = true;
    const id = ++session.current;

    const valid = () => session.current === id;

    setError('');

    try {
      while (valid()) {
        setPhase('opening');
        setLevel(0);

        let finishTurn;

        const completed = new Promise(resolve => {
          finishTurn = resolve;
        });

        release.current = finishTurn;

        const current = await startRecording({
          autoStop: true,
          silenceMs: 1400,
          maxSeconds: 30,
          threshold: 0.018,

          onLevel: value => {
            if (valid()) setLevel(value);
          },

          onSpeech: () => {
            if (valid()) setPhase('hearing');
          },

          onSilence: finishTurn,
          onLimit: finishTurn
        });

        if (!valid()) {
          await current.cancel();
          return;
        }

        recorder.current = current;
        setPhase('listening');

        await completed;

        if (!valid()) return;

        release.current = null;
        recorder.current = null;

        if (!current.hasSpeech) {
          await current.cancel();

          if (valid()) {
            setPhase('ready');
            setError('No speech detected. Start again when ready.');
          }

          break;
        }

        setPhase('transcribing');

        const blob = await current.stop();

        if (!valid()) return;

        const controller = new AbortController();
        request.current = controller;
        const result = await api.transcribe(blob, controller.signal);
        if (request.current === controller) request.current = null;

        if (!valid()) return;

        const text = result.text?.trim();

        if (!text || text.length < 3) continue;

        setTranscript(text);
        setAnswer('');
        setPhase('thinking');

        questionPending.current = true;
        let generated;
        try { generated = await questionHandler.current(text.slice(0, 2000)); }
        finally { questionPending.current = false; }

        if (!valid()) return;

        if (!generated?.answer) {
          throw new Error('No intelligence response received');
        }

        setAnswer(generated.answer);
        setPhase('speaking');

        await speak(generated.answer, id);

        if (!valid()) return;
      }
    } catch (err) {
      if (valid()) {
        setError(err.message);
        setPhase('ready');
      }
    } finally {
      if (valid()) {
        stop();
        setLevel(0);
        setPhase('ready');
      }
    }
  }

  function endSession() {
    stop();
    setLevel(0);
    setPhase('ready');
    onClose();
  }

  const labels = {
    ready: 'Ready when you are.',
    opening: 'Opening microphone.',
    listening: 'I’m listening.',
    hearing: 'I hear you.',
    transcribing: 'Understanding your words.',
    thinking: 'Exploring your knowledge.',
    speaking: 'Responding.'
  };

  return (
    <div
      className="voice-session"
      role="dialog"
      aria-modal="true"
      aria-label="UNICRON voice session"
    >
      <header className="vs-header">
        <span>UNICRON / VOICE</span>

        <button
          className="vs-control"
          aria-label="Close voice session"
          onClick={endSession}
        >
          <X size={20} />
        </button>
      </header>

      <div className="vs-center">
        <div className="vs-eyebrow">
          PRIVATE INTELLIGENCE
        </div>

        <h1 aria-live="polite">
          {labels[phase]}
        </h1>

        <p className="vs-description">
          Your voice. Your knowledge. Your intelligence.
        </p>

        <VoiceMeter
          level={level}
          active={
            phase === 'listening' ||
            phase === 'hearing'
          }
        />

        <div className="vs-transcript">
          {transcript && (
            <p className="vs-user">{transcript}</p>
          )}

          {answer && (
            <p className="vs-answer">{answer}</p>
          )}

          {error && (
            <p role="alert" className="vs-error">
              {error}
            </p>
          )}
        </div>

        <div className="vs-actions">
          {phase === 'ready' ? (
            <button
              className="vs-primary"
              aria-label="Start voice conversation"
              onClick={start}
            >
              <Mic size={25} />
            </button>
          ) : (
            <button
              className="vs-primary"
              aria-label="Stop voice conversation"
              onClick={() => {
                stop();
                setLevel(0);
                setPhase('ready');
              }}
            >
              <Square size={20} />
            </button>
          )}

          {phase === 'speaking' && (
            <button
              className="vs-control"
              aria-label="Skip spoken response"
              onClick={stopPlayback}
            >
              <AudioLines size={20} />
            </button>
          )}
        </div>

        <span className="vs-hint">
          {phase === 'ready'
            ? 'Tap to begin'
            : 'Tap stop to end the conversation'}
        </span>
      </div>

      <footer className="vs-footer">
        <i />
        Local processing · Private conversation
      </footer>
    </div>
  );
}

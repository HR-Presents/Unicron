import React, {
  useState, useEffect, useRef
} from 'react';

import { createRoot } from 'react-dom/client';
import ReactMarkdown from 'react-markdown';
import { motion, AnimatePresence } from 'motion/react';

import {
  PanelLeft, Plus, Layers, Mic, AudioLines,
  ArrowUp, Lock, Settings2, X, FileText,
  MessageSquare, Trash2, Square, Volume2,
  ChartNoAxesCombined, Check, LoaderCircle
} from 'lucide-react';

import { api } from './services/api.js';
import Analytics from './components/Analytics.jsx';
import { streamQuestion } from './services/stream.js';
import { startRecording } from './services/recorder.js';
import VoiceSession from './components/VoiceSession.jsx';
import './styles/signature.css';

async function memory(path = '', method = 'GET', body) {
  const response = await fetch(
    '/api/rag/conversations' + path,
    {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined
    }
  );

  if (!response.ok) {
    throw new Error(`Conversation request failed (${response.status})`);
  }

  return response.json();
}

function IconButton({ icon: Icon, label, active, ...props }) {
  return (
    <button
      className={'icon-button ' + (active ? 'active' : '')}
      title={label}
      aria-label={label}
      {...props}
    >
      <Icon size={19} strokeWidth={1.6} />
    </button>
  );
}

const EXTERNAL_MODES = new Set([
  'cloud', 'research', 'deep_research'
]);

const RESEARCH_MODES = new Set([
  'research', 'deep_research'
]);

function safeSourceURL(value) {
  try {
    const url = new URL(value);
    return ['http:', 'https:'].includes(url.protocol)
      ? url.href : null;
  } catch {
    return null;
  }
}

function App() {
  const [documents, setDocuments] = useState([]);
  const [knowledgeSearch, setKnowledgeSearch] = useState('');
  const [dragging, setDragging] = useState(false);
  const dragDepth = useRef(0);
  const composerInput = useRef(null);
  const [conversations, setConversations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [active, setActive] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState('');
  const [mode, setMode] = useState('auto');
  const [researchProvider, setResearchProvider] =
    useState('gemini');
  const [externalConsent, setExternalConsent] =
    useState(false);

  const externalMode = EXTERNAL_MODES.has(mode);
  const researchMode = RESEARCH_MODES.has(mode);
  const [panel, setPanel] = useState(null);
  const [busy, setBusy] = useState(false);
  const [activity, setActivity] = useState('');
  const [online, setOnline] = useState(false);
  const [error, setError] = useState('');
  const [recording, setRecording] = useState(false);
  const [voiceSession, setVoiceSession] = useState(false);
  const [autoVoice, setAutoVoice] = useState(false);
  const [analytics, setAnalytics] = useState(null);
  const [theme, setTheme] = useState(
    localStorage.getItem('unicron-theme') || 'obsidian'
  );

  const input = useRef(null);
  const recorder = useRef(null);
  const audio = useRef(null);
  const audioURL = useRef(null);
  const bottom = useRef(null);
  const running = useRef(false);
  const pendingQuestion = useRef(null);
  const [canCancel, setCanCancel] = useState(false);

  async function refresh() {
    try {
      const [docs, history] = await Promise.all([
        api.documents(),
        memory()
      ]);

      setDocuments(docs.documents);
      setConversations(history.conversations);
      setOnline(true);
    } catch {
      setOnline(false);
    }
  }

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 15000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    bottom.current?.scrollIntoView({
      behavior: busy ? 'instant' : 'smooth',
      block: 'end'
    });
  }, [messages, busy]);

  useEffect(() => {
    localStorage.setItem('unicron-theme', theme);
  }, [theme]);

  useEffect(() => {
    function escape(event) {
      if (event.key === 'Escape') setPanel(null);

      if ((event.ctrlKey || event.metaKey) &&
          event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setPanel(null);
        composerInput.current?.focus();
      }

      if ((event.ctrlKey || event.metaKey) &&
          event.shiftKey &&
          event.key.toLowerCase() === 'o') {
        event.preventDefault();
        setPanel(value =>
          value === 'workspace' ? null : 'workspace'
        );
      }
    }

    window.addEventListener('keydown', escape);
    return () => window.removeEventListener('keydown', escape);
  }, []);

  async function perform(label, action) {
    if (running.current) return;

    running.current = true;
    setBusy(true);
    setActivity(label);
    setError('');

    try {
      return await action();
    } catch (e) {
      setError(e.message);
    } finally {
      running.current = false;
      setBusy(false);
      setActivity('');
    }
  }

  function stopAudio() {
    audio.current?.pause();

    if (audioURL.current) {
      URL.revokeObjectURL(audioURL.current);
      audioURL.current = null;
    }

    audio.current = null;
  }

  async function speak(text) {
    stopAudio();

    const blob = await api.speak(text.slice(0, 6000));

    audioURL.current = URL.createObjectURL(blob);
    audio.current = new Audio(audioURL.current);
    audio.current.onended = stopAudio;

    await audio.current.play();
  }

  function newConversation() {
    if (busy || recording) return;

    stopAudio();
    setActive(null);
    setSelected(null);
    setMessages([]);
    setAnalytics(null);
    setQuestion('');
    setExternalConsent(false);
    setError('');
    setPanel(null);
  }

  function openConversation(id) {
    perform('Opening conversation', async () => {
      const data = await memory('/' + id);

      stopAudio();
      setActive(id);
      setExternalConsent(false);
      setMessages(data.messages);
      const last = [...data.messages].reverse().find(m => m.role === 'assistant');
      const scoped = last?.metadata?.document_ids;
      setSelected(Array.isArray(scoped) ? [...scoped] : null);
      setMode('auto');
      setAnalytics(null);
      setPanel(null);
    });
  }

  function send(voiceText = null) {
    const fromVoice = typeof voiceText === 'string';

    const text = (
      fromVoice ? voiceText : question
    ).trim();

    if (text.length < 3 || recording || busy) return;

    if (externalMode && !externalConsent) {
      setError('Authorize external processing before sending.');
      return;
    }

    const consent = externalMode && externalConsent;

    setExternalConsent(false);

    return perform(
      researchMode ? 'Starting research'
        : mode === 'cloud' ? 'Connecting to Gemini'
        : 'Processing locally',
      async () => {
      let id = active;

      if (!id) {
        const created = await memory('', 'POST', {
          title: 'New conversation'
        });

        id = created.id;
        setActive(id);
      }

      setQuestion('');
      setAnalytics(null);

      setMessages(previous => [
        ...previous,
        { role: 'user', content: text }
      ]);

      const controller = new AbortController();
      pendingQuestion.current = controller;
      setCanCancel(true);
      try {
        setMessages(previous => [
          ...previous,
          {
            role: 'assistant',
            content: '',
            provisional: true
          }
        ]);

        const result = await streamQuestion({
          question: text,
          conversation_id: id,
          mode,
          research_provider: researchProvider,
          external_consent: consent,
          document_ids: externalMode ||
            ['general', 'local'].includes(mode)
            ? null
            : selected
        }, event => {

          if (event.type === 'status') {
            const stages = {
              retrieving: 'Retrieving evidence',
              correcting: 'Checking evidence',
              researching: 'Searching and analyzing webpages',
              generating: 'Generating response'
            };

            setActivity(
              stages[event.stage] || 'Processing request'
            );
          }

          if (event.type === 'delta') {
            setMessages(previous => {
              const next = [...previous];
              const last = next[next.length - 1];

              if (last?.provisional) {
                next[next.length - 1] = {
                  ...last,
                  content: last.content + event.text
                };
              }

              return next;
            });
          }
        }, controller.signal);

        setMessages(previous => [
          ...previous.filter(message => !message.provisional),
          {
            role: 'assistant',
            content: result.answer,
            metadata: result,
            provisional: false
          }
        ]);

        setCanCancel(false);
        await refresh();

        if (autoVoice && !fromVoice) {
          try {
            await speak(result.answer);
          } catch (e) {
            setError('Voice playback: ' + e.message);
          }
        }

        return result;

      } catch (e) {
        setQuestion(text);

        try {
          const history = await memory('/' + id);
          setMessages(history.messages);
        } catch {
          setMessages(previous =>
            previous
              .filter(message => !message.provisional)
              .slice(0, -1)
          );
        }

        if (e.name !== "AbortError") throw e;
        setError("Request stopped in the browser. An in-progress provider operation may still finish.");
      } finally {
        pendingQuestion.current = null;
        setCanCancel(false);
      }
    });
  }

  function upload(files) {
    perform('Indexing documents', async () => {
      try {
        for (const file of files) {
          await api.upload(file);
        }
      } finally {
        await refresh();
      }
    });
  }

  function toggleDocument(id) {
    setSelected(previous =>
      (previous || []).includes(id)
        ? previous.filter(value => value !== id)
        : [...(previous || []), id]
    );
  }

  function removeDocument(document) {
    if (!confirm(`Remove ${document.document}? Past conversation answers and excerpts may still contain this document.`)) return;

    perform('Removing document', async () => {
      await api.remove(document.sha256);

      setSelected(previous =>
        previous === null ? null : previous.filter(id => id !== document.sha256)
      );

      await refresh();
    });
  }

  function analyze(document) {
    perform('Analyzing dataset', async () => {
      const result = await api.analyze(document.sha256);

      setAnalytics({
        ...result,
        document: document.document
      });

      setPanel(null);
    });
  }

  function toggleMicrophone() {
    if (busy) return;

    if (!recording) {
      perform('Opening microphone', async () => {
        stopAudio();
        recorder.current = await startRecording();
        setRecording(true);
      });

      return;
    }

    perform('Transcribing speech', async () => {
      const current = recorder.current;
      recorder.current = null;
      setRecording(false);

      const blob = await current.stop();
      const result = await api.transcribe(blob);

      if (!result.text?.trim()) {
        throw new Error('No speech detected');
      }

      setQuestion(result.text.slice(0, 2000));
    });
  }

  function togglePanel(name) {
    setPanel(previous => previous === name ? null : name);
  }

  const welcome = !messages.length && !analytics;

  return (
    <div
      className="signature"
      data-theme={theme}
      onDragEnter={event => {
        if (!event.dataTransfer.types.includes('Files')) return;
        event.preventDefault();
        dragDepth.current++;
        if (!busy && !recording) setDragging(true);
      }}
      onDragOver={event => {
        if (event.dataTransfer.types.includes('Files')) {
          event.preventDefault();
        }
      }}
      onDragLeave={event => {
        if (!event.dataTransfer.types.includes('Files')) return;
        dragDepth.current = Math.max(0, dragDepth.current - 1);
        if (!dragDepth.current) setDragging(false);
      }}
      onDrop={event => {
        event.preventDefault();
        dragDepth.current = 0;
        setDragging(false);

        if (busy || recording) return;

        const files = Array.from(event.dataTransfer.files);

        if (files.length) upload(files);
      }}
      onPointerMove={event => {
        event.currentTarget.style.setProperty(
          '--pointer-x',
          `${event.clientX / window.innerWidth * 100}%`
        );

        event.currentTarget.style.setProperty(
          '--pointer-y',
          `${event.clientY / window.innerHeight * 100}%`
        );
      }}
    >
      {dragging && (
        <div className="drag-overlay">
          Drop files into your knowledge
        </div>
      )}

      <header className="topbar">
        <div className="header-group">
          <IconButton
            icon={PanelLeft}
            label="Workspace"
            active={panel === 'workspace'}
            onClick={() => togglePanel('workspace')}
          />

          <svg className="brand-mark"
      viewBox="0 0 32 32"
      fill="none"
      aria-hidden="true">
      <path d="M5 6v12c0 6 4 9 11 9s11-3 11-9V6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"/>
      <path d="M11 6v12c0 3 2 4 5 4s5-1 5-4V6"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"/>
      <path d="M16 3v10"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"/>
    </svg>
    <span className="wordmark">UNICRON</span>
        </div>

        <div className="header-group">
          <span className="connection">
            <i className={online ? 'online' : ''} />
            {online ? 'System online' : 'Offline'}
          </span>

          <IconButton
            icon={Settings2}
            label="Settings"
            onClick={() => togglePanel('settings')}
          />
        </div>
      </header>

      <AnimatePresence>
        {panel && (
          <>
            <motion.div
              className="scrim"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setPanel(null)}
            />

            <motion.aside
              className="drawer"
              initial={{ x: -340, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: -340, opacity: 0 }}
              transition={{
                type: 'spring',
                stiffness: 320,
                damping: 34
              }}
            >
              <div className="drawer-heading">
                <h2>
                  {panel === 'settings'
                    ? 'Settings'
                    : 'Workspace'}
                </h2>

                <IconButton
                  icon={X}
                  label="Close"
                  onClick={() => setPanel(null)}
                />
              </div>

              {panel === 'settings' ? (
                <div className="settings-content">
                  <label>Appearance</label>

                  {['obsidian', 'graphite', 'light'].map(value => (
                    <button
                      key={value}
                      className="setting-row"
                      onClick={() => setTheme(value)}
                    >
                      {value}
                      {theme === value && <Check size={16} />}
                    </button>
                  ))}

                  <label>Voice</label>

                  <button
                    className="setting-row"
                    onClick={() => setAutoVoice(value => !value)}
                  >
                    Automatic speech
                    {autoVoice ? 'On' : 'Off'}
                  </button>
                </div>
              ) : (
                <>
                  <button
                    className="new-chat"
                    disabled={busy || recording}
                    onClick={newConversation}
                  >
                    <Plus size={17} />
                    New conversation
                  </button>

                  <div className="section-label">
                    Knowledge
                    <span>{documents.length}</span>
                  </div>

                  <button
                    className="setting-row"
                    disabled={busy || recording}
                    onClick={() => input.current.click()}
                  >
                    <Plus size={16} />
                    Upload documents
                  </button>

                  <button
                    className="setting-row"
                    onClick={() => setSelected(null)}
                    disabled={busy}
                  >
                    Use all documents
                    {selected === null && <Check size={15} />}
                  </button>

                  <input
      className="knowledge-search"
      aria-label="Search documents"
      placeholder="Search knowledge..."
      value={knowledgeSearch}
      onChange={event =>
        setKnowledgeSearch(event.target.value)
      }
    />

    {documents.filter(document =>
      document.document.toLowerCase().includes(
        knowledgeSearch.toLowerCase()
      )
    ).map(document => (
                    <div
                      className="document-row"
                      key={document.sha256}
                    >
                      <button
                        className="document-name"
                        disabled={busy}
                        onClick={() =>
                          toggleDocument(document.sha256)
                        }
                      >
                        {selected?.includes(document.sha256)
                          ? <Check size={15} />
                          : <FileText size={15} />}

                        <span>{document.document}</span>
                      </button>

                      {/\.(csv|xlsx|json)$/i.test(
                        document.document
                      ) && (
                        <IconButton
                          icon={ChartNoAxesCombined}
                          label="Analyze dataset"
                          disabled={busy || recording}
                          onClick={() => analyze(document)}
                        />
                      )}

                      <IconButton
                        icon={Trash2}
                        label="Remove document"
                        disabled={busy || recording}
                        onClick={() => removeDocument(document)}
                      />
                    </div>
                  ))}

                  <div className="section-label">
                    Conversations
                  </div>

                  {conversations.map(conversation => (
                    <div
                      className="document-row"
                      key={conversation.id}
                    >
                      <button
                        className="document-name"
                        disabled={busy || recording}
                        onClick={() =>
                          openConversation(conversation.id)
                        }
                      >
                        <MessageSquare size={15} />
                        <span>{conversation.title}</span>
                      </button>

                      <IconButton
                        icon={Trash2}
                        label="Delete conversation"
                        disabled={busy || recording}
                        onClick={() => {
                          if (!confirm('Delete conversation?')) return;

                          perform('Deleting conversation', async () => {
                            await memory(
                              '/' + conversation.id,
                              'DELETE'
                            );

                            if (active === conversation.id) {
                              setActive(null);
                              setMessages([]);
                              setAnalytics(null);
                            }

                            await refresh();
                          });
                        }}
                      />
                    </div>
                  ))}
                </>
              )}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      <input
        type="file"
        ref={input}
        hidden
        multiple
        accept=".pdf,.docx,.xlsx,.csv,.json,.txt,.md,.log"
        onChange={event => {
          upload(Array.from(event.target.files));
          event.target.value = '';
        }}
      />

      <main className={'stage ' + (welcome ? 'welcome' : 'chat')}>

        {welcome ? (
          <motion.div
            className="welcome-copy"
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65 }}
          >
            <h1>What are we exploring today?</h1>
            <p>Your knowledge. Your intelligence.</p>
          </motion.div>
        ) : (
          <section className="conversation">
            {messages.map((message, index) => (
              <motion.article
                key={message.id || index}
                className={'message ' + message.role}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
              >
                <div className="message-label">
                  {message.role === 'user' ? 'You' : 'UNICRON'}
                </div>

                <ReactMarkdown
                  skipHtml
                  components={{
                    img: () => null,
                    a: ({ children }) => <span>{children}</span>
                  }}
                >
                  {message.content}
                </ReactMarkdown>

                {message.provisional && (
                  <div className="stream-indicator" role="status">
                    <span className="stream-dot" />
                    {activity || 'Processing'} · Awaiting final response
                  </div>
                )}

                {message.role === 'assistant' &&
                 !message.provisional && (
                  <>
                    <IconButton
                      icon={Volume2}
                      label="Listen to response"
                      disabled={busy || recording}
                      onClick={() =>
                        perform('Preparing speech', () =>
                          speak(message.content)
                        )
                      }
                    />

                    {message.metadata?.provider && (
                      <div className="provider-information">
                        Provider: {
                          message.metadata.actual_provider ||
                          message.metadata.provider
                        }
                        {message.metadata.fallback_used
                          ? ' · Fallback used' : ''}
                      </div>
                    )}

                    {message.metadata?.status === 'evidence_only' && (
                      <div className="research-warning" role="status">
                        Synthesis could not be sufficiently supported.
                        Showing retrieved evidence, not verified conclusions.
                      </div>
                    )}

                    {message.metadata?.semantic_verification === false &&
                     message.metadata?.status !== 'evidence_only' && (
                      <div className="provider-information">Evidence linked · not independently verified</div>
                    )}

                    {!!message.metadata?.sources?.length && (
                      <details className="evidence">
                        <summary>
                          Evidence · {message.metadata.sources.length} passages
                          {!!message.metadata.sources.some(s => s.url) &&
                            ` · ${new Set(message.metadata.sources
                              .map(s => s.url).filter(Boolean)).size} webpages`}
                        </summary>

                        {message.metadata.sources.map((source, i) => (
                          <div className="source" key={i}>
                            <strong>
                              {source.citation || source.id || 'Retrieved'}
                              {' · '}
                              {source.title || source.document || 'Evidence'}
                            </strong>
                            {safeSourceURL(source.url) && (
                              <a
                                className="source-link"
                                href={safeSourceURL(source.url)}
                                target="_blank"
                                rel="noopener noreferrer"
                              >
                                Open source ↗
                              </a>
                            )}
                            <small>{source.location || source.url}</small>
                            <p>{source.text || source.snippet}</p>
                          </div>
                        ))}
                      </details>
                    )}
                  </>
                )}
              </motion.article>
            ))}

            {analytics && (
              <Analytics
                key={analytics.sha256 || analytics.document}
                data={analytics}
              />
            )}

            <div ref={bottom} />
          </section>
        )}

        {voiceSession && (
          <VoiceSession
            onClose={() => setVoiceSession(false)}
            onQuestion={send}
            onCancelQuestion={() => pendingQuestion.current?.abort()}
          />
        )}

        <div className="composer-area">
          {error && (
            <div role="alert" className="error">
              {error}
              <IconButton
                icon={X}
                label="Dismiss error"
                onClick={() => setError('')}
              />
            </div>
          )}

          {(busy || recording) && (
            <div className="activity" role="status">
              {busy
                ? <LoaderCircle size={15} className="spinner" />
                : <i className="record-dot" />}

              {recording && !busy ? 'Listening' : activity}
            </div>
          )}

          <div className="composer">
            {externalMode && (
              <div className="external-consent">
                <label>
                  <input
                    type="checkbox"
                    checked={externalConsent}
                    disabled={busy || recording}
                    onChange={event =>
                      setExternalConsent(event.target.checked)
                    }
                  />
                  Allow external processing for this request
                </label>
                <small>
                  Your query may leave this device.
                  {researchMode && researchProvider === 'gemini'
                    ? ' Retrieved web evidence is also sent to Gemini.'
                    : ''}
                  {' '}Private library documents and conversation
                  history are not automatically shared.
                </small>
              </div>
            )}
            <textarea
              ref={composerInput}
              value={question}
              maxLength={2000}
              rows={2}
              placeholder={
                researchMode
                  ? 'What would you like to research?'
                  : mode === 'cloud'
                    ? 'Ask Gemini through UNICRON...'
                    : mode === 'knowledge'
                      ? 'Ask about your private knowledge...'
                      : 'Ask, explore, or analyze...'
              }
              aria-label="Ask UNICRON"
              onChange={event => setQuestion(event.target.value)}
              onKeyDown={event => {
                if (
                  event.key === 'Enter' &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();
                  send();
                }
              }}
            />

            <div className="toolbar">
              <div className="header-group">
                <IconButton
                  icon={Plus}
                  label="Attach documents"
                  disabled={busy || recording}
                  onClick={() => input.current.click()}
                />

                <select
                  className="intelligence-mode"
                  aria-label="Intelligence mode"
                  value={mode}
                  disabled={busy || recording || voiceSession}
                  onChange={event => {
                    setMode(event.target.value);
                    setExternalConsent(false);
                  }}
                >
                  <option value="auto">Automatic</option>
                  <option value="local">Local</option>
                  <option value="knowledge">Private Knowledge</option>
                  <option value="cloud">Cloud</option>
                  <option value="research">Web Research</option>
                  <option value="deep_research">Deep Research</option>
                </select>

                {researchMode && (
                  <select
                    className="intelligence-mode"
                    aria-label="Research provider"
                    value={researchProvider}
                    disabled={busy || recording || voiceSession}
                    onChange={event => {
                      setResearchProvider(event.target.value);
                      setExternalConsent(false);
                    }}
                  >
                    <option value="gemini">Gemini</option>
                    <option value="local">Local Qwen</option>
                  </select>
                )}

                <button
                  disabled={externalMode}
                  className="knowledge-button"
                  onClick={() => togglePanel('workspace')}
                >
                  <Layers size={16} strokeWidth={1.6} />
                  {selected === null
                    ? 'Knowledge'
                    : selected.length
                      ? `${selected.length} selected`
                      : 'No documents selected'}
                </button>
              </div>

              <div className="header-group">
                <IconButton
                  icon={recording ? Square : Mic}
                  label={recording ? 'Stop recording' : 'Microphone'}
                  active={recording}
                  disabled={busy}
                  onClick={toggleMicrophone}
                />

                <IconButton
                  icon={AudioLines}
                  label={externalMode
                    ? 'Use microphone dictation for external requests'
                    : 'Start voice conversation'}
                  active={voiceSession}
                  disabled={busy || recording || externalMode}
                  onClick={() => {
                    stopAudio();
                    setVoiceSession(true);
                  }}
                />

                {canCancel && (
                  <IconButton icon={Square} label="Stop response" onClick={() => pendingQuestion.current?.abort()} />
                )}
                <button
                  className="send-button"
                  aria-label="Send question"
                  disabled={
                    busy || recording ||
                    question.trim().length < 3 ||
                    (externalMode && !externalConsent)
                  }
                  onClick={send}
                >
                  <ArrowUp size={21} strokeWidth={1.8} />
                </button>
              </div>
            </div>
          </div>

          {welcome && (
            <div className="quick-actions">
              <button onClick={() => setPanel('workspace')}>
                <FileText size={15} />
                Explore documents
              </button>

              <button onClick={() => setPanel('workspace')}>
                <ChartNoAxesCombined size={15} />
                Analyze data
              </button>
            </div>
          )}
        </div>
      </main>

      <footer>
        <Lock size={12} />
        {externalMode
          ? 'External intelligence · Explicit consent required'
          : 'Local intelligence · Private knowledge'}
      </footer>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);

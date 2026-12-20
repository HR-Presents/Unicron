import React, { useState, useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import ReactMarkdown from 'react-markdown';
import { api } from './api.js';
import { startRecording } from './recorder.js';
import './style.css';

async function memory(path = '', method = 'GET', body) {
  const response = await fetch('/api/rag/conversations' + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined
  });

  if (!response.ok) {
    throw new Error(await response.text());
  }

  return response.json();
}

function App() {
  const [documents, setDocuments] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [active, setActive] = useState(null);
  const [messages, setMessages] = useState([]);
  const [selected, setSelected] = useState([]);
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);
  const [online, setOnline] = useState(false);
  const [error, setError] = useState('');
  const [activity, setActivity] = useState('Ready');
  const [autoVoice, setAutoVoice] = useState(false);
  const [analytics, setAnalytics] = useState(null);

  const fileInput = useRef(null);
  const bottom = useRef(null);
  const audio = useRef(null);
  const recorder = useRef(null);
  const [recording, setRecording] = useState(false);
  const [micStarting, setMicStarting] = useState(false);

  async function refresh() {
    const [library, history] = await Promise.all([
      api.documents(),
      memory()
    ]);

    setDocuments(library.documents);
    setConversations(history.conversations);
    setOnline(true);
  }

  useEffect(() => {
    refresh().catch(e => setError(e.message));
  }, []);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, busy]);

  async function perform(label, action) {
    if (busy) return;

    setBusy(true);
    setError('');
    setActivity(label);

    try {
      await action();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
      setActivity('Ready');
    }
  }

  function openConversation(id) {
    perform('Loading conversation', async () => {
      const result = await memory('/' + id);
      setActive(id);
      setMessages(result.messages);
      setAnalytics(null);
    });
  }

  function newConversation() {
    audio.current?.pause();
    setActive(null);
    setMessages([]);
    setAnalytics(null);
    setQuestion('');
    setError('');
  }

  function toggleDocument(id) {
    setSelected(previous =>
      previous.includes(id)
        ? previous.filter(item => item !== id)
        : [...previous, id]
    );
  }

  async function playVoice(text) {
    const blob = await api.speak(text.slice(0, 6000));

    if (audio.current) {
      audio.current.pause();
      URL.revokeObjectURL(audio.current.src);
    }

    const url = URL.createObjectURL(blob);
    const player = new Audio(url);

    player.onended = () => URL.revokeObjectURL(url);
    audio.current = player;

    await player.play();
  }

  async function toggleMicrophone() {
    if (busy || micStarting) return;

    setError('');

    if (!recording) {
      setMicStarting(true);

      try {
        audio.current?.pause();
        recorder.current = await startRecording();
        setRecording(true);
        setActivity('Listening');
      } catch (e) {
        setError('Microphone: ' + e.message);
      } finally {
        setMicStarting(false);
      }

      return;
    }

    setRecording(false);

    perform('Transcribing speech', async () => {
      const current = recorder.current;
      recorder.current = null;

      const blob = await current.stop();

      if (blob.size <= 44) {
        throw new Error('No audio recorded');
      }

      const result = await api.transcribe(blob);
      const transcript = result.text?.trim();

      if (!transcript) {
        throw new Error('No speech detected');
      }

      setQuestion(transcript.slice(0, 2000));
    });
  }

  function send() {
    const text = question.trim();

    if (text.length < 3 || busy || recording || micStarting) return;

    perform('Analyzing knowledge', async () => {
      let id = active;

      if (!id) {
        const conversation = await memory('', 'POST', {
          title: 'New conversation'
        });

        id = conversation.id;
        setActive(id);
      }

      setQuestion('');

      setMessages(previous => [
        ...previous,
        { role: 'user', content: text }
      ]);

      try {
        const response = await fetch('/api/rag/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            question: text,
            conversation_id: id,
            document_ids: selected.length ? selected : null
          })
        });

        if (!response.ok) {
          throw new Error(await response.text());
        }

        const result = await response.json();

        setMessages(previous => [
          ...previous,
          {
            role: 'assistant',
            content: result.answer,
            metadata: result
          }
        ]);

        await refresh();

        if (autoVoice) {
          try {
            await playVoice(result.answer);
          } catch (e) {
            setError('Voice playback: ' + e.message);
          }
        }
      } catch (e) {
        const history = await memory('/' + id);
        setMessages(history.messages);
        setQuestion(text);
        throw e;
      }
    });
  }

  function upload(event) {
    const files = Array.from(event.target.files || []);
    event.target.value = '';

    if (!files.length) return;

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

  function removeDocument(document) {
    if (!window.confirm('Delete ' + document.document + '?')) return;

    perform('Removing document', async () => {
      await api.remove(document.sha256);

      setSelected(previous =>
        previous.filter(id => id !== document.sha256)
      );

      await refresh();
    });
  }

  function analyze(document) {
    perform('Computing dataset statistics', async () => {
      const result = await api.analyze(document.sha256);

      setAnalytics({
        ...result,
        document: document.document
      });
    });
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-icon">◈</span>
          <div>
            <strong>UNICRON</strong>
            <small>PRIVATE INTELLIGENCE</small>
          </div>
        </div>

        <button className="primary" disabled={busy}
          onClick={newConversation}>
          + New conversation
        </button>

        <div className="section-label">KNOWLEDGE BASE</div>

        <input ref={fileInput} type="file" multiple hidden
          accept=".pdf,.docx,.xlsx,.csv,.json,.txt,.md,.log"
          onChange={upload} />

        <button disabled={busy}
          onClick={() => fileInput.current.click()}>
          ↑ Upload documents
        </button>

        <div className="library">
          {documents.map(document => (
            <div className="document" key={document.sha256}>
              <label>
                <input type="checkbox"
                  disabled={busy}
                  checked={selected.includes(document.sha256)}
                  onChange={() => toggleDocument(document.sha256)} />
                <span title={document.document}>
                  {document.document}
                  <small>{document.chunks} indexed chunks</small>
                </span>
              </label>

              <div className="document-actions">
                {/\.(csv|xlsx|json)$/i.test(document.document) &&
                  <button disabled={busy}
                    onClick={() => analyze(document)}>
                    Analyze
                  </button>
                }

                <button disabled={busy}
                  onClick={() => removeDocument(document)}>
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>

        <div className="section-label">CONVERSATIONS</div>

        <div className="history">
          {conversations.map(conversation => (
            <div className="history-row" key={conversation.id}>
              <button disabled={busy}
                className={active === conversation.id ? 'active' : ''}
                onClick={() => openConversation(conversation.id)}>
                {conversation.title}
              </button>

              <button disabled={busy} title="Delete conversation"
                onClick={() => {
                  if (!window.confirm('Delete this conversation?')) return;

                  perform('Deleting conversation', async () => {
                    await memory('/' + conversation.id, 'DELETE');

                    if (active === conversation.id) {
                      newConversation();
                    }

                    await refresh();
                  });
                }}>
                ×
              </button>
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          <span className={online ? 'dot online' : 'dot'} />
          {online ? 'Local knowledge engine connected' : 'Connecting'}
        </div>
      </aside>

      <main>
        <header>
          <div>
            <strong>Intelligence Workspace</strong>
            <small>LOCAL / DOCUMENT-GROUNDED</small>
          </div>

          <span className="status">{activity}</span>
        </header>

        <div className="workspace">
          {!messages.length && (
            <div className="welcome">
              <div className={'orb ' + (busy ? 'working' : '')}>
                <i /><i /><i />
                <span />
              </div>

              <div className="eyebrow">UNICRON INTELLIGENCE SYSTEM</div>

              <h1>Your knowledge.<br />Your intelligence.</h1>

              <p>Explore, understand and analyze your private documents.</p>

              <div className="suggestions">
                {[
                  'Summarize the selected documents',
                  'Identify important findings',
                  'Compare the available evidence',
                  'Explain the key concepts'
                ].map(text => (
                  <button key={text} disabled={busy}
                    onClick={() => setQuestion(text)}>
                    {text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <article key={index} className={'message ' + message.role}>
              <div className="message-label">
                {message.role === 'user' ? 'YOU' : 'UNICRON'}
              </div>

              <ReactMarkdown>{message.content}</ReactMarkdown>

              {message.role === 'assistant' && (
                <>
                  <button disabled={busy}
                    onClick={() => perform('Generating speech',
                      () => playVoice(message.content))}>
                    ▶ Listen
                  </button>

                  {message.metadata?.sources?.length > 0 && (
                    <details className="sources">
                      <summary>
                        Evidence · {message.metadata.sources.length} sources
                      </summary>

                      {message.metadata.sources.map((source, i) => (
                        <div className="source" key={i}>
                          <strong>
                            [{source.citation || `S${i + 1}`}] {source.document}
                          </strong>
                          <small>{source.location}</small>
                          <p>{source.text}</p>
                        </div>
                      ))}
                    </details>
                  )}
                </>
              )}
            </article>
          ))}

          {analytics && (
            <section className="analytics">
              <div className="analytics-heading">
                <h2>{analytics.document}</h2>
                <button onClick={() => setAnalytics(null)}>Close</button>
              </div>

              <p>
                {analytics.rows} rows · {analytics.columns} columns ·
                {' '}{analytics.duplicate_rows} duplicate rows
              </p>

              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Column</th>
                      <th>Sum</th>
                      <th>Mean</th>
                      <th>Min</th>
                      <th>Max</th>
                      <th>Outliers</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(analytics.numeric_analysis).map(
                      ([name, values]) => (
                        <tr key={name}>
                          <td>{name}</td>
                          {['sum', 'mean', 'minimum', 'maximum',
                            'potential_outliers'].map(key => (
                            <td key={key}>
                              {values[key]?.toLocaleString() ?? '—'}
                            </td>
                          ))}
                        </tr>
                      )
                    )}
                  </tbody>
                </table>
              </div>

              <details>
                <summary>Complete analytical results</summary>
                <pre>{JSON.stringify(analytics, null, 2)}</pre>
              </details>
            </section>
          )}

          {busy && <div className="processing">◈ {activity}...</div>}
          {error && <div className="error">{error}</div>}
          <div ref={bottom} />
        </div>

        <div className="composer">
          <div className="scope">
            {selected.length
              ? `${selected.length} selected documents`
              : 'All indexed documents'}
          </div>

          <textarea value={question} disabled={busy}
            maxLength={2000}
            placeholder="Ask your private knowledge base..."
            onChange={event => setQuestion(event.target.value)}
            onKeyDown={event => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                send();
              }
            }} />

          <div className="composer-actions">
            <button
              className={recording ? 'mic-recording' : 'mic'}
              disabled={busy || micStarting}
              onClick={toggleMicrophone}>
              {recording ? '■ Stop recording' : '● Microphone'}
            </button>
            <label>
              <input type="checkbox" checked={autoVoice}
                onChange={event => setAutoVoice(event.target.checked)} />
              Auto voice
            </label>

            <button onClick={() => audio.current?.pause()}>
              Stop audio
            </button>

            <button className="primary send"
              disabled={busy || recording || micStarting || question.trim().length < 3}
              onClick={send}>
              Send ↑
            </button>
          </div>
        </div>

        <footer>PRIVATE KNOWLEDGE · LOCAL INFERENCE · EVIDENCE-BASED</footer>
      </main>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);

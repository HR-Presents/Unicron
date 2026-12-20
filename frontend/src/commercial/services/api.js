const BASE = '/api/rag';

async function request(path, options = {}) {
  const response = await fetch(
    `${BASE}${path}`,
    options
  );

  if (!response.ok) {
    const error = await response.text();

    throw new Error(
      `Request failed (${response.status}): ${error}`
    );
  }

  return response;
}

async function json(path, options = {}) {
  const response = await request(path, options);
  return response.json();
}

function post(data) {
  return {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(data)
  };
}

export const api = {
  status() {
    return json('/status');
  },

  documents() {
    return json('/documents');
  },

  upload(file) {
    const body = new FormData();
    body.append('file', file);

    return json('/upload', {
      method: 'POST',
      body
    });
  },

  remove(digest) {
    return json(
      `/documents/${encodeURIComponent(digest)}`,
      { method: 'DELETE' }
    );
  },

  ask(question, documentIds = null) {
    return json('/ask', post({
      question,
      document_ids: documentIds
    }));
  },

  search(question, documentIds = null) {
    return json('/search', post({
      question,
      document_ids: documentIds
    }));
  },

  analyze(digest) {
    return json(
      `/analytics/${encodeURIComponent(digest)}`
    );
  },

  async speak(text) {
    const response = await request(
      '/voice/speak',
      post({ text })
    );

    return response.blob();
  },

  transcribe(audio, signal) {
    const body = new FormData();

    body.append(
      'file',
      audio,
      'recording.wav'
    );

    return json('/voice/transcribe', {
      signal,
      method: 'POST',
      body
    });
  }
};

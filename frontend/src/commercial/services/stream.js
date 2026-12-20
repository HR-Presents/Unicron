export async function streamQuestion(payload, onEvent, signal) {
  const response = await fetch('/api/rag/ask/stream', {
    method: 'POST',
    signal,
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error(
      `Intelligence request failed (${response.status})`
    );
  }

  if (!response.body) {
    throw new Error('Streaming is unavailable');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = '';
  let final = null;

  function processLine(line) {
    if (!line.trim()) return;

    const event = JSON.parse(line);

    if (event.type === 'error') {
      throw new Error(event.message);
    }

    if (event.type === 'final') {
      final = event.result;
    }

    onEvent?.(event);
  }

  try {
    while (true) {
      const { done, value } = await reader.read();

      if (done) break;

      buffer += decoder.decode(value, {
        stream: true
      });

      let newline;

      while ((newline = buffer.indexOf('\n')) !== -1) {
        const line = buffer.slice(0, newline);

        buffer = buffer.slice(newline + 1);

        processLine(line);
      }
    }

    buffer += decoder.decode();

    if (buffer.trim()) {
      processLine(buffer);
    }

    if (!final) {
      throw new Error(
        'The response ended before validation completed'
      );
    }

    return final;

  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export async function startRecording() {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      channelCount: 1,
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true
    }
  });

  let context;

  try {
    context = new AudioContext();
    await context.resume();

    const source = context.createMediaStreamSource(stream);
    const processor = context.createScriptProcessor(4096, 1, 1);
    const silence = context.createGain();

    silence.gain.value = 0;

    const chunks = [];
    let samples = 0;
    let stopped = false;

    processor.onaudioprocess = event => {
      const input = event.inputBuffer.getChannelData(0);

      if (samples + input.length <= context.sampleRate * 120) {
        chunks.push(new Float32Array(input));
        samples += input.length;
      }
    };

    source.connect(processor);
    processor.connect(silence);
    silence.connect(context.destination);

    return {
      async stop() {
        if (stopped) throw new Error('Recording already stopped');
        stopped = true;

        processor.onaudioprocess = null;
        source.disconnect();
        processor.disconnect();
        silence.disconnect();

        stream.getTracks().forEach(track => track.stop());

        const sampleRate = context.sampleRate;
        await context.close();

        const buffer = new ArrayBuffer(44 + samples * 2);
        const view = new DataView(buffer);

        function write(offset, value) {
          for (let i = 0; i < value.length; i++) {
            view.setUint8(offset + i, value.charCodeAt(i));
          }
        }

        write(0, 'RIFF');
        view.setUint32(4, 36 + samples * 2, true);
        write(8, 'WAVE');
        write(12, 'fmt ');
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true);
        view.setUint16(22, 1, true);
        view.setUint32(24, sampleRate, true);
        view.setUint32(28, sampleRate * 2, true);
        view.setUint16(32, 2, true);
        view.setUint16(34, 16, true);
        write(36, 'data');
        view.setUint32(40, samples * 2, true);

        let offset = 44;

        for (const chunk of chunks) {
          for (const value of chunk) {
            const sample = Math.max(-1, Math.min(1, value));

            view.setInt16(
              offset,
              sample < 0 ? sample * 32768 : sample * 32767,
              true
            );

            offset += 2;
          }
        }

        return new Blob([buffer], { type: 'audio/wav' });
      }
    };
  } catch (error) {
    stream.getTracks().forEach(track => track.stop());

    if (context && context.state !== 'closed') {
      await context.close();
    }

    throw error;
  }
}

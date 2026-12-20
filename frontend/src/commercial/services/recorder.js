export async function startRecording(options = {}) {
  const {
    onLevel = () => {},
    onSpeech = () => {},
    onSilence = () => {},
    onLimit = () => {},
    autoStop = false,
    silenceMs = 1500,
    threshold = 0.018,
    maxSeconds = 120
  } = options;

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
    const sampleRate = context.sampleRate;
    const maxSamples = Math.floor(
      sampleRate * Math.min(120, Math.max(1, maxSeconds))
    );

    let samples = 0;
    let stopped = false;
    let speechDetected = false;
    let quietDuration = 0;
    let voicedDuration = 0;
    let notified = false;
    let smoothedLevel = 0;

    processor.onaudioprocess = event => {
      if (stopped || notified) return;

      const input = event.inputBuffer.getChannelData(0);
      const remaining = maxSamples - samples;
      const count = Math.min(input.length, remaining);

      if (count <= 0) return;

      const frame = new Float32Array(
        input.subarray(0, count)
      );

      chunks.push(frame);
      samples += count;

      let energy = 0;

      for (const value of frame) {
        energy += value * value;
      }

      const rms = Math.sqrt(energy / frame.length);

      smoothedLevel =
        smoothedLevel * 0.65 + rms * 0.35;

      onLevel(
        Math.min(1, smoothedLevel * 5)
      );

      const duration = frame.length / sampleRate * 1000;

      if (rms >= threshold) {
        voicedDuration += duration;
        quietDuration = 0;

        if (!speechDetected && voicedDuration >= 250) {
          speechDetected = true;
          onSpeech();
        }
      } else {
        if (!speechDetected) voicedDuration = 0;

        if (speechDetected) {
          quietDuration += duration;
        }
      }

      if (
        autoStop &&
        speechDetected &&
        quietDuration >= silenceMs
      ) {
        notified = true;
        onSilence();
      } else if (samples >= maxSamples) {
        notified = true;
        onLimit();
      }
    };

    source.connect(processor);
    processor.connect(silence);
    silence.connect(context.destination);

    async function cleanup() {
      if (stopped) return;

      stopped = true;
      processor.onaudioprocess = null;

      source.disconnect();
      processor.disconnect();
      silence.disconnect();

      stream.getTracks().forEach(track => track.stop());

      if (context.state !== 'closed') {
        await context.close();
      }

      onLevel(0);
    }

    return {
      get duration() {
        return samples / sampleRate;
      },

      get hasSpeech() {
        return speechDetected;
      },

      async cancel() {
        await cleanup();
        chunks.length = 0;
      },

      async stop() {
        if (stopped) {
          throw new Error('Recording already stopped');
        }

        await cleanup();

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

        chunks.length = 0;

        return new Blob([buffer], {
          type: 'audio/wav'
        });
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

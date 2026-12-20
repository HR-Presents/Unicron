from pathlib import Path
from threading import RLock
import io
import time

import numpy as np
import soundfile as sf

from kokoro import KPipeline
from faster_whisper import WhisperModel


lock = RLock()
tts_engine = None
stt_engine = None

VOICE = "bm_george"
SAMPLE_RATE = 24000


def get_tts():
    global tts_engine

    with lock:
        if tts_engine is None:
            tts_engine = KPipeline(
                lang_code="b",
                repo_id="hexgrad/Kokoro-82M",
                device="cpu",
            )

        return tts_engine


def get_stt():
    global stt_engine

    with lock:
        if stt_engine is None:
            stt_engine = WhisperModel(
                "base",
                device="cpu",
                compute_type="int8",
            )

        return stt_engine


def speak(text):
    text = text.strip()

    if not text:
        raise ValueError("Empty speech input")

    if len(text) > 6000:
        raise ValueError("Speech input exceeds limit")

    with lock:
        pipeline = get_tts()
        chunks = []

        for _, _, audio in pipeline(
            text,
            voice=VOICE,
            speed=1.0,
        ):
            if hasattr(audio, "detach"):
                audio = audio.detach().cpu().numpy()

            chunks.append(np.asarray(audio))

        if not chunks:
            raise RuntimeError("No audio generated")

        waveform = np.concatenate(chunks)

        output = io.BytesIO()

        sf.write(
            output,
            waveform,
            SAMPLE_RATE,
            format="WAV",
            subtype="PCM_16",
        )

        return output.getvalue()


def transcribe(filename):
    path = Path(filename)

    if not path.is_file():
        raise FileNotFoundError(path)

    start = time.perf_counter()

    with lock:
        model = get_stt()

        from math import gcd
        from scipy.signal import resample_poly

        audio, sample_rate = sf.read(
            str(path),
            dtype="float32",
            always_2d=True,
        )

        audio = audio.mean(axis=1)

        if sample_rate != 16000:
            divisor = gcd(sample_rate, 16000)

            audio = resample_poly(
                audio,
                16000 // divisor,
                sample_rate // divisor,
            )

        audio = np.ascontiguousarray(
            audio, dtype=np.float32
        )

        segments, info = model.transcribe(
            audio,
            beam_size=3,
            vad_filter=True,
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        )

    return {
        "text": text,
        "language": info.language,
        "duration": info.duration,
        "processing_seconds": round(
            time.perf_counter() - start, 2
        ),
    }

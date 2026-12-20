from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import (
    APIRouter, UploadFile, File, HTTPException
)
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .voice import speak, transcribe


router = APIRouter(prefix="/api/rag/voice")


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=6000)


@router.post("/speak")
def text_to_speech(request: SpeechRequest):
    try:
        audio = speak(request.text)

        return Response(
            content=audio,
            media_type="audio/wav",
            headers={"Cache-Control": "no-store"},
        )

    except Exception as exc:
        raise HTTPException(
            503, "Speech generation failed"
        ) from exc


@router.post("/transcribe")
def speech_to_text(file: UploadFile = File(...)):
    with TemporaryDirectory() as directory:
        target = Path(directory) / "recording.wav"

        total = 0

        with target.open("wb") as output:
            while block := file.file.read(1024 * 1024):
                total += len(block)

                if total > 25 * 1024 * 1024:
                    raise HTTPException(
                        413, "Audio exceeds size limit"
                    )

                output.write(block)

        try:
            import soundfile as sf

            info = sf.info(str(target))

            if info.duration > 300:
                raise HTTPException(
                    413, "Audio exceeds five minutes"
                )

            return transcribe(target)

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                422, "Audio transcription failed"
            ) from exc

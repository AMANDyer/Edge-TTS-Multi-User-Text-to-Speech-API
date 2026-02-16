# main.py
import os
import tempfile
import edge_tts
from fastapi import FastAPI, APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel

# ── Database & Auth dependencies ──
# Comment out / mock if testing without DB
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies.auth import get_current_user
from app.models.db import User, UsageLog, get_db
from app.services.quota import check_and_increment_quota

router = APIRouter(prefix="/api", tags=["tts"])


class TTSRequest(BaseModel):
    text: str
    voice: str = "en-US-AriaNeural"  # Default voice


@router.post("/tts")
async def generate_tts(
    request: TTSRequest,
    background_tasks: BackgroundTasks,          # ← Added for safe cleanup
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    char_count = len(text)

    # 1. Check & increment quota (Redis)
    await check_and_increment_quota(current_user, char_count)

    tmp_path = None

    try:
        # 2. Generate TTS
        communicate = edge_tts.Communicate(text, request.voice)

        # Create temp file path safely
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_path = tmp.name
            # Close file handle immediately (important on Windows)
            tmp.close()

        # Save audio
        await communicate.save(tmp_path)

        # Verify file exists and is not empty
        if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
            raise RuntimeError("Failed to generate audio file (empty or missing)")

        file_size = os.path.getsize(tmp_path)

        # 3. Log to database
        log_entry = UsageLog(
            user_id=current_user.id,
            input_text=text[:2000],
            characters=char_count,
            voice=request.voice,
            file_size_bytes=file_size,
            success="ok",
        )
        db.add(log_entry)
        await db.commit()

        # 4. Schedule cleanup AFTER response is sent to client
        background_tasks.add_task(safe_delete_file, tmp_path)

        # 5. Return the audio file
        return FileResponse(
            path=tmp_path,
            media_type="audio/mpeg",
            filename="generated_audio.mp3",
            headers={"X-Remaining-Chars": str(current_user.monthly_limit_chars - char_count)}
        )

    except Exception as e:
        # Cleanup on failure
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except:
                pass
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")


def safe_delete_file(path: str):
    """Background task to safely delete temp file"""
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass  # silent cleanup failure - no need to crash


# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Multi-User Edge TTS API",
    description="TTS service using Microsoft Edge voices with per-user quotas",
    version="0.1.0"
)

app.include_router(router)


# Optional root endpoint
@app.get("/")
async def root():
    return {"message": "Edge TTS API is running"}
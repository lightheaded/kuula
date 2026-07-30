from __future__ import annotations

import os
from pathlib import Path

CACHE_DIR = Path(os.environ.get("KUULA_CACHE", "~/.cache/kuula")).expanduser()
CONVERTED_MODELS_DIR = CACHE_DIR / "models"

PARAKEET_MODEL = "mlx-community/parakeet-tdt-0.6b-v3"
WHISPER_MULTILINGUAL_MODEL = "mlx-community/whisper-large-v3-turbo"
WHISPER_ET_SOURCE = "TalTechNLP/whisper-large-v3-turbo-et-verbatim-2604"

# Languages parakeet-tdt-0.6b-v3 supports (per its model card)
PARAKEET_LANGUAGES = {
    "bg", "hr", "cs", "da", "nl", "en", "et", "fi", "fr", "de", "el", "hu",
    "it", "lv", "lt", "mt", "pl", "pt", "ro", "sk", "sl", "es", "sv", "ru", "uk",
}

VOICE_MEMOS_DIR = Path(
    "~/Library/Group Containers/group.com.apple.VoiceMemos.shared/Recordings"
).expanduser()
MEMO_OUTPUT_DIR = Path("~/Downloads").expanduser()

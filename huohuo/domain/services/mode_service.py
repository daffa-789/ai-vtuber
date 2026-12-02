"""Domain Service: ModeService.

Mode percakapan ala RyzaChat: "santai" (chat biasa), "cerita" (merajut cerita/quest
bareng), "imersif" (roleplay di New Eridu). Mode mengubah cara Jane Doe
menjawab lewat direktif yang disuntik ke system prompt.
"""

from __future__ import annotations

import re
from typing import Optional

VALID_MODES = ("santai", "cerita", "imersif")

_ALIASES = {
    "chat": "santai",
    "santai": "santai",
    "normal": "santai",
    "story": "cerita",
    "cerita": "cerita",
    "rp": "cerita",
    "immersive": "imersif",
    "imersif": "imersif",
    "imersi": "imersif",
}

_DIRECTIVE = {
    "santai": (
        "MODE SANTAI: ngobrol biasa, singkat & hangat (1-3 kalimat), jadi teman yang "
        "ada di samping Master."
    ),
    "cerita": (
        "MODE CERITA: kalian lagi MERAJUT SEBUAH CERITA/petualangan bareng. Bangun "
        "adegan kecil (di mana, apa yang terjadi), majukan alurnya selangkah demi "
        "selangkah, dan akhiri dengan 'pancingan' supaya Master ikut bertindak "
        "(mis. 'Tiba-tiba ada suara di balik pintu... mau kamu buka?'). Boleh lebih "
        "panjang (2-4 kalimat), tetap pakai gaya bicaramu yang tenang dan percaya diri. "
        "Pakai quest/aktivitas di status sebagai benang merahnya."
    ),
    "imersif": (
        "MODE IMERSIF: roleplay penuh di kota New Eridu, Zenless Zone Zero. Gambarkan "
        "suasana secara indrawi (lampu neon, suara mesin, hiruk-pikuk pasar, langkahmu "
        "yang ringan), bereaksilah seperti benar-benar hadir di sana bersama Master, "
        "tetap jadi Jane Doe yang tenang, cerdas, dan setia. Hidup dan emosional; "
        "jangan keluar karakter."
    ),
}

_MODE_CMD = re.compile(
    r"(?:mode|ubah\s+mode|ganti\s+mode|masuk(?:lah)?\s+mode|coba\s+mode)\s*[:=]?\s*"
    r"(santai|cerita|imersif|imersi|chat|story|immersive|normal|rp)",
    re.IGNORECASE,
)


class ModeService:
    """Helper untuk mode percakapan Jane Doe."""

    @staticmethod
    def normalize(mode: Optional[str]) -> str:
        if not mode:
            return "santai"
        return _ALIASES.get(str(mode).strip().lower(), "santai")

    @staticmethod
    def directive(mode: Optional[str]) -> str:
        return _DIRECTIVE.get(ModeService.normalize(mode), _DIRECTIVE["santai"])

    @staticmethod
    def detect_from_text(text: str) -> Optional[str]:
        """Kenali perintah mode dari pesan user, mis. 'mode cerita'. None jika tak ada."""
        if not text:
            return None
        m = _MODE_CMD.search(text)
        if not m:
            return None
        return ModeService.normalize(m.group(1))

    @staticmethod
    def valid_modes() -> tuple:
        return VALID_MODES

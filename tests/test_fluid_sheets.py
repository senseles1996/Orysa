"""Bottom sheets and dialogs open on Orysa Fluid tokens, not a private duration."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "static"
SHEETS = (
    "clear-chat.css", "styles.css", "chat-together.css", "chat-four.css",
    "watch-friends.css", "video-notes.css", "radio.css", "chat-portraits.css",
    "chat-lock.css", "world-profile.css", "feed-feedback.css", "orysa-world.css",
    "model-studio.css", "world-closet.css", "chat-gallery.css", "chat-inbox.css",
    "orysa-ui.css",
)


class FluidSheetTests(unittest.TestCase):
    def test_open_sheets_use_the_shared_duration(self):
        missed = []
        for name in SHEETS:
            for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
                if "[open]" not in line or "animation" not in line:
                    continue
                if any(token in line for token in ("var(--fluid-sheet", "var(--fluid-quick", "var(--fluid-tab")):
                    continue
                missed.append(f"{name}: {line.strip()}")
        self.assertEqual(missed, [])


if __name__ == "__main__":
    unittest.main()

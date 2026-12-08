# SPDX-License-Identifier: MIT
"""
SecurityChallenge -- lightweight challenge/response gate.

Ported near-verbatim from BACH's ``_services/claude_bridge/security.py``
(it was already self-contained, taking its SQLite path as a constructor
argument rather than importing BACH's DB path). Useful for gating a
sensitive action (e.g. "full/unrestricted" permission mode) behind a
low-friction human check over a text channel that has no native auth
(Telegram, SMS, a webhook) -- not a substitute for real authentication
where one is available.

Two challenge types: a small arithmetic question, or "reply with this
word". Fuzzy matching accepts whitespace/case differences and German
number words for the math case. Brute-force protection locks a user_id
out for a few minutes after repeated failures; successful verifications
are cached for ``VERIFICATION_HOURS``.
"""

import random
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

GERMAN_NUMBER_WORDS = {
    "null": 0, "eins": 1, "zwei": 2, "drei": 3, "vier": 4,
    "fuenf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9,
    "zehn": 10, "elf": 11, "zwoelf": 12, "dreizehn": 13, "vierzehn": 14,
    "fuenfzehn": 15, "sechzehn": 16, "siebzehn": 17, "achtzehn": 18,
    "neunzehn": 19, "zwanzig": 20,
}
NUMBER_TO_GERMAN_WORD = {v: k for k, v in GERMAN_NUMBER_WORDS.items()}


class SecurityChallenge:
    """Challenge/response layer backed by a small SQLite table."""

    MAX_ATTEMPTS = 3
    LOCKOUT_MINUTES = 5
    VERIFICATION_HOURS = 24

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_table()

    def _get_conn(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_table(self):
        conn = self._get_conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS security_challenges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                challenge_type TEXT NOT NULL,
                challenge_text TEXT NOT NULL,
                expected_answer TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                verified INTEGER DEFAULT 0,
                verified_at TIMESTAMP,
                attempts INTEGER DEFAULT 0
            )
            """
        )
        conn.commit()
        conn.close()

    def generate_challenge(self, user_id: str) -> dict:
        """Generates a new challenge for ``user_id``."""
        if self._is_locked_out(user_id):
            return {"ok": False, "error": f"Too many attempts. Wait {self.LOCKOUT_MINUTES} minutes."}

        challenge_type = random.choice(["math", "math", "codeword"])

        if challenge_type == "math":
            a = random.randint(1, 20)
            b = random.randint(1, 20)
            op = random.choice(["+", "-", "*"])
            if op == "+":
                answer = a + b
            elif op == "-":
                answer = a - b
            else:
                a = random.randint(1, 10)
                b = random.randint(1, 10)
                answer = a * b
            challenge_text = f"What is {a} {op} {b}?"
            expected = str(answer)
        else:
            words = ["sunflower", "rainbow", "coffee mug", "moonlight",
                     "starry sky", "waterfall", "meadow", "thunderstorm"]
            word = random.choice(words)
            challenge_text = f"Reply with the word: {word}"
            expected = word

        conn = self._get_conn()
        expires = (datetime.now() + timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "INSERT INTO security_challenges "
            "(user_id, challenge_type, challenge_text, expected_answer, expires_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, challenge_type, challenge_text, expected, expires),
        )
        conn.commit()
        conn.close()

        return {"ok": True, "challenge": challenge_text, "type": challenge_type}

    def verify_challenge(self, user_id: str, answer: str) -> dict:
        """Verifies an answer with fuzzy matching."""
        conn = self._get_conn()

        row = conn.execute(
            "SELECT id, expected_answer, challenge_type, attempts, expires_at "
            "FROM security_challenges "
            "WHERE user_id = ? AND verified = 0 "
            "ORDER BY created_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()

        if not row:
            conn.close()
            return {"ok": False, "error": "No open challenge. Request one first."}

        if row["expires_at"] and datetime.now() > datetime.strptime(row["expires_at"], "%Y-%m-%d %H:%M:%S"):
            conn.close()
            return {"ok": False, "error": "Challenge expired. Request a new one."}

        attempts = row["attempts"] + 1
        conn.execute("UPDATE security_challenges SET attempts = ? WHERE id = ?", (attempts, row["id"]))

        if attempts > self.MAX_ATTEMPTS:
            conn.commit()
            conn.close()
            return {"ok": False, "error": f"Too many attempts ({attempts}/{self.MAX_ATTEMPTS})."}

        expected = row["expected_answer"]
        if self._fuzzy_match(answer, expected, row["challenge_type"]):
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                "UPDATE security_challenges SET verified = 1, verified_at = ? WHERE id = ?",
                (now, row["id"]),
            )
            conn.commit()
            conn.close()
            return {"ok": True, "message": "Verified."}

        conn.commit()
        conn.close()
        remaining = self.MAX_ATTEMPTS - attempts
        return {"ok": False, "error": f"Wrong answer. {remaining} attempt(s) left."}

    def require_verification(self, user_id: str) -> bool:
        """True if ``user_id`` was verified within the last ``VERIFICATION_HOURS``."""
        conn = self._get_conn()
        cutoff = (datetime.now() - timedelta(hours=self.VERIFICATION_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM security_challenges WHERE user_id = ? AND verified = 1 AND verified_at > ?",
            (user_id, cutoff),
        ).fetchone()
        conn.close()
        return row["cnt"] > 0

    def _is_locked_out(self, user_id: str) -> bool:
        conn = self._get_conn()
        cutoff = (datetime.now() - timedelta(minutes=self.LOCKOUT_MINUTES)).strftime("%Y-%m-%d %H:%M:%S")
        row = conn.execute(
            "SELECT SUM(attempts) as total FROM security_challenges "
            "WHERE user_id = ? AND created_at > ? AND verified = 0",
            (user_id, cutoff),
        ).fetchone()
        conn.close()
        total = row["total"] or 0
        return total >= self.MAX_ATTEMPTS * 2

    def _fuzzy_match(self, given: str, expected: str, challenge_type: str) -> bool:
        given = given.strip().lower()
        expected = expected.strip().lower()

        if given == expected:
            return True

        given_clean = re.sub(r"\s+", "", given)
        expected_clean = re.sub(r"\s+", "", expected)
        if given_clean == expected_clean:
            return True

        if challenge_type == "math":
            if given in GERMAN_NUMBER_WORDS and str(GERMAN_NUMBER_WORDS[given]) == expected:
                return True
            try:
                num = int(expected)
                if given == NUMBER_TO_GERMAN_WORD.get(num, ""):
                    return True
            except ValueError:
                pass

        return False

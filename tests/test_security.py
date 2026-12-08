from claude_bridge.security import SecurityChallenge


def test_math_challenge_roundtrip(tmp_path, monkeypatch):
    sec = SecurityChallenge(tmp_path / "sec.db")
    # Force a deterministic math challenge
    monkeypatch.setattr("claude_bridge.security.random.choice",
                         lambda seq: "math" if "math" in seq else seq[0])
    result = sec.generate_challenge("alice")
    assert result["ok"] is True
    assert result["type"] == "math"

    # Extract the expected answer directly from storage to answer correctly
    conn = sec._get_conn()
    row = conn.execute(
        "SELECT expected_answer FROM security_challenges WHERE user_id = ? "
        "ORDER BY created_at DESC LIMIT 1",
        ("alice",),
    ).fetchone()
    conn.close()

    verify = sec.verify_challenge("alice", row["expected_answer"])
    assert verify["ok"] is True


def test_wrong_answer_is_rejected(tmp_path):
    sec = SecurityChallenge(tmp_path / "sec.db")
    sec.generate_challenge("bob")
    result = sec.verify_challenge("bob", "definitely-wrong-answer-xyz")
    assert result["ok"] is False


def test_no_open_challenge(tmp_path):
    sec = SecurityChallenge(tmp_path / "sec.db")
    result = sec.verify_challenge("nobody", "42")
    assert result["ok"] is False
    assert "No open challenge" in result["error"]


def test_lockout_after_max_attempts(tmp_path):
    sec = SecurityChallenge(tmp_path / "sec.db")
    sec.MAX_ATTEMPTS = 2
    sec.generate_challenge("carol")
    sec.verify_challenge("carol", "wrong-1")
    sec.verify_challenge("carol", "wrong-2")
    result = sec.verify_challenge("carol", "wrong-3")
    assert result["ok"] is False


def test_require_verification_true_after_success(tmp_path):
    sec = SecurityChallenge(tmp_path / "sec.db")
    sec.generate_challenge("dave")
    conn = sec._get_conn()
    row = conn.execute(
        "SELECT expected_answer FROM security_challenges WHERE user_id = ? "
        "ORDER BY created_at DESC LIMIT 1",
        ("dave",),
    ).fetchone()
    conn.close()
    sec.verify_challenge("dave", row["expected_answer"])
    assert sec.require_verification("dave") is True


def test_require_verification_false_without_history(tmp_path):
    sec = SecurityChallenge(tmp_path / "sec.db")
    assert sec.require_verification("nobody") is False


def test_fuzzy_match_german_number_word():
    sec = SecurityChallenge.__new__(SecurityChallenge)  # skip DB init, pure method test
    assert sec._fuzzy_match("drei", "3", "math") is True
    assert sec._fuzzy_match("3", "drei", "math") is False  # only word->digit direction is exercised here
    assert sec._fuzzy_match("  DREI ", "3", "math") is True


def test_nested_database_path_is_created_and_existing_database_is_preserved(tmp_path):
    db_path = tmp_path / "missing" / "state" / "security.db"
    sec = SecurityChallenge(db_path)

    assert db_path.is_file()
    conn = sec._get_conn()
    conn.execute("CREATE TABLE marker (value TEXT NOT NULL)")
    conn.execute("INSERT INTO marker VALUES ('keep-me')")
    conn.commit()
    conn.close()

    reopened = SecurityChallenge(db_path)
    conn = reopened._get_conn()
    value = conn.execute("SELECT value FROM marker").fetchone()["value"]
    conn.close()

    assert value == "keep-me"

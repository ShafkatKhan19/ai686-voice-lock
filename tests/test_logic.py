"""Fast checks of the project's own logic. No models or microphone needed.

    python tests/test_logic.py        (or: python -m pytest tests)
"""
from __future__ import annotations

import io
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["VOICELOCK_DATA"] = tempfile.mkdtemp(prefix="voicelock_test_")

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

from eval import metrics  # noqa: E402
from eval.trials import next_path, parse_name  # noqa: E402
from src import access, audio, config, phrase, speaker  # noqa: E402

PASS = "open sesame, my voice is my password"   # a hard case: "sesame" is often misheard


def tone(seconds: float, sr: int = 16000, level: float = 0.3) -> np.ndarray:
    t = np.arange(int(seconds * sr)) / sr
    return (level * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


# ------------------------------------------------------------------- phrase
def test_normalize():
    assert phrase.normalize("Open Sesame!") == "open sesame"
    assert phrase.normalize("At that level, the air is pure. (buzzing)") == "at that level the air is pure"
    assert phrase.normalize("3, 1, 4") == "three one four"
    assert phrase.normalize("It's 42") == "its four two"


def test_phrase_accepts_small_asr_slips():
    for heard in ["Open Sesame, my voice is my password.",
                  "open sesame my voice is my password",
                  "Opens esamine, my voice is my password.",
                  "Open sesame, my voice my password"]:
        assert phrase.phrase_score(heard, PASS) >= config.PHRASE_THRESHOLD, heard


def test_phrase_rejects_other_phrases():
    for heard in ["Close sesame, my voice is my password.",   # one word changed
                  "my voice is my password",                  # first half missing
                  "Open the door, it is me.",
                  "Hello computer, let me in.",
                  "Thank you.", ""]:
        assert phrase.phrase_score(heard, PASS) < config.PHRASE_THRESHOLD, heard


def test_challenge_words_are_required():
    expected = phrase.expected_text(PASS, ["blue", "river"])
    assert phrase.phrase_score(PASS + " blue river", expected) >= config.PHRASE_THRESHOLD
    assert phrase.phrase_score(PASS, expected) < config.PHRASE_THRESHOLD            # replayed clip
    assert phrase.phrase_score(PASS + " green river", expected) < config.PHRASE_THRESHOLD
    words = phrase.new_challenge()
    assert len(words) == config.N_CHALLENGE_WORDS == len(set(words))
    assert all(w in config.CHALLENGE_WORDS for w in words)


def test_wrong_phrases_never_match_the_passphrase():
    for passphrase in config.PASSPHRASE_IDEAS + ["open the door, it is me"]:
        options = phrase.wrong_phrases(passphrase)
        assert options, passphrase
        assert all(phrase.phrase_score(p, passphrase) < config.PHRASE_THRESHOLD for p in options), passphrase


# ------------------------------------------------------------------ metrics
def test_far_frr_and_eer():
    genuine, impostor = [0.9, 0.8, 0.7, 0.6], [0.65, 0.4, 0.3, 0.2]
    assert metrics.far_frr(genuine, impostor, 0.5) == (0.25, 0.0)
    assert metrics.far_frr(genuine, impostor, 0.75) == (0.0, 0.5)
    rate, threshold = metrics.eer(genuine, impostor)
    assert abs(rate - 0.25) < 1e-9 and 0.6 < threshold < 0.7
    rate, threshold = metrics.eer([0.9, 0.8], [0.3, 0.2])       # no overlap
    assert rate == 0.0 and abs(threshold - 0.55) < 1e-9          # middle of the gap


def test_wilson_interval():
    lo, hi = metrics.wilson(0, 20)
    assert lo == 0.0 and 0.15 < hi < 0.18       # 0/20 still allows up to ~16%
    lo, hi = metrics.wilson(10, 20)
    assert lo < 0.5 < hi
    assert metrics.wilson(0, 0) == (0.0, 1.0)


def test_leave_one_out_is_not_optimistic():
    genuine, impostor = [0.9, 0.85, 0.8, 0.5], [0.6, 0.3, 0.25, 0.2]
    far, frr = metrics.leave_one_out(genuine, impostor)
    assert 0.0 <= far <= 1.0 and 0.0 <= frr <= 1.0
    assert far + frr >= 2 * metrics.eer(genuine, impostor)[0] - 1e-9


# -------------------------------------------------------------------- audio
def test_trim_and_quality():
    clip = np.concatenate([np.zeros(16000, np.float32), tone(1.0), np.zeros(16000, np.float32)])
    trimmed = audio.trim_silence(clip)
    assert 1.0 <= len(trimmed) / 16000 <= 1.5                   # speech + margins kept
    assert audio.check_quality(np.zeros(16000, np.float32)) is not None    # silence
    assert audio.check_quality(tone(0.2)) is not None                     # too short
    assert audio.check_quality(tone(1.0)) is None


def test_prepare_handles_stereo_48k():
    stereo = np.stack([tone(1.5, 48000), tone(1.5, 48000)], axis=1)
    buffer = io.BytesIO()
    sf.write(buffer, stereo, 48000, format="WAV")
    clip, issue = audio.prepare(buffer.getvalue())
    assert issue is None
    assert abs(len(clip) / 16000 - 1.5) < 0.5                    # resampled to 16 kHz
    assert abs(float(np.max(np.abs(clip))) - 0.9) < 0.01         # level normalised


def test_spectrogram_shape():
    mel = audio.log_mel_spectrogram(tone(1.0))
    assert mel.shape[0] == 64 and 90 <= mel.shape[1] <= 100


# ------------------------------------------------------------- bookkeeping
def test_names_and_paths():
    assert speaker.slug("Shafkat Khan!") == "shafkat_khan"
    trial = parse_name(Path("shafkat_03__blue_river.wav"), "genuine_challenge")
    assert trial.speaker == "shafkat" and trial.challenge == ["blue", "river"]
    assert parse_name(Path("ali_12.wav"), "impostor_correct").speaker == "ali"
    first = next_path("impostor_correct", "Ali")
    audio.save_wav(first, tone(1.0))
    second = next_path("impostor_correct", "Ali")
    assert first.name == "ali_01.wav" and second.name == "ali_02.wav"


def test_enrollment_takes_survive_a_restart():
    speaker.pending_clear()
    assert speaker.pending_load()["takes"] == []
    for i in range(3):
        speaker.pending_add("Shafkat", "hello computer, please let me in", tone(1.0), "Hello computer.", 0.9)
    state = speaker.pending_load()              # what a fresh session would read from disk
    assert len(state["takes"]) == 3 and state["name"] == "Shafkat"
    assert len(speaker.pending_clips(state)) == 3
    assert len(speaker.pending_remove(1)["takes"]) == 2      # redo one take, keep the rest
    assert len(speaker.pending_load()["takes"]) == 2
    assert speaker.list_users() == []           # the pending folder is not a user
    speaker.pending_clear()
    assert speaker.pending_load()["takes"] == []


def test_access_code():
    for name in ("VOICELOCK_ACCESS_CODE", "VOICELOCK_LOCAL"):
        os.environ.pop(name, None)
    real_file, access.HASH_FILE = access.HASH_FILE, Path(tempfile.mkdtemp()) / "access_hash.txt"
    real_delay, access.WRONG_DELAY = access.WRONG_DELAY, 0.0
    try:
        assert not access.enabled()                          # no code anywhere: open
        # a code shared from this computer (share.py): plain, from the environment
        os.environ["VOICELOCK_ACCESS_CODE"] = " 4839-2177 "
        assert access.enabled() and access.check("48392177") and not access.check("00000000")
        os.environ.pop("VOICELOCK_ACCESS_CODE")
        # the cloud copy: only a hash is stored
        code = access.new_code()
        access.HASH_FILE.write_text(access.make_hash(code), encoding="utf-8")
        assert code not in access.HASH_FILE.read_text(encoding="utf-8")
        assert access.enabled()
        assert access.check(code) and access.check(code.upper().replace("-", " "))
        wrong = code[:-1] + ("a" if code[-1] != "a" else "b")
        assert not access.check(wrong)
        os.environ["VOICELOCK_LOCAL"] = "1"                  # run.py: local copy stays open
        assert not access.enabled()
        os.environ.pop("VOICELOCK_LOCAL")
        # too many wrong codes pause that visitor only
        stranger, owner = [], []
        for _ in range(access.MAX_TRIES):
            assert not access.check(wrong, stranger)
        assert access.seconds_locked(stranger) > 0 and not access.check(code, stranger)
        assert access.seconds_locked(owner) == 0 and access.check(code, owner)   # the owner is not locked out
    finally:
        access.WRONG_DELAY = real_delay
        access.HASH_FILE = real_file


def test_settings_round_trip():
    assert config.load_settings()["speaker_threshold"] == config.SPEAKER_THRESHOLD
    config.save_settings(speaker_threshold=0.71, not_a_setting=1)
    loaded = config.load_settings()
    assert loaded["speaker_threshold"] == 0.71 and "not_a_setting" not in loaded
    config.SETTINGS_FILE.unlink()


def test_consistency_flags_the_odd_take():
    rng = np.random.default_rng(0)
    base = rng.normal(size=64)
    good = [base + 0.1 * rng.normal(size=64) for _ in range(4)]
    odd = rng.normal(size=64)
    vectors = np.stack([v / np.linalg.norm(v) for v in good + [odd]])
    scores = speaker.consistency(vectors)
    assert scores[:4].min() > 0.8 and scores[4] < 0.5


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  [PASS] {name}")
        except AssertionError as exc:
            failed += 1
            print(f"  [FAIL] {name}: {exc}")
    print(f"\n{len(tests) - failed} of {len(tests)} tests passed.")
    sys.exit(1 if failed else 0)

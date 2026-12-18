"""Voice Lock: the lock screen.

Start it with  python run.py  (or run.bat on Windows).

Pages
    Enroll      record the passphrase five times to create a voiceprint
    Unlock      the lock itself: speak, and see both factors decide
    Test clips  record or upload the trials used by the evaluation
    Results     run the evaluation and see the tables, plots and attempt log
"""
from __future__ import annotations

import hashlib
from typing import List

import numpy as np
import pandas as pd
import streamlit as st

from eval.trials import TRIAL_TYPES, list_trials, next_path
from src import access, audio, config, models, phrase, speaker, ui
from src.lock import VoiceLock, log_attempt, read_attempts

st.set_page_config(page_title="Voice Lock", page_icon="🔒", layout="centered")
st.html(ui.CSS)

PAGES = ["Enroll", "Unlock", "Test clips", "Results"]
PAGE_LABELS = {"Enroll": "01 Enroll", "Unlock": "02 Unlock",
               "Test clips": "03 Test clips", "Results": "04 Results"}
AUDIO_TYPES = ["wav", "flac", "ogg", "mp3", "m4a", "opus", "webm"]


# ------------------------------------------------------------------ helpers
@st.cache_resource(show_spinner="Loading the speech models ...")
def get_lock(speaker_model: str, whisper_model: str) -> VoiceLock:
    return VoiceLock(speaker_model, whisper_model)


def audio_id(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def go(page: str) -> None:
    """Switch page on the next run (widget state can only change before it is drawn)."""
    st.session_state.goto = page


def reset_unlock() -> None:
    """Arm the lock again: forget the last attempt and draw new challenge words."""
    st.session_state.unlock_round = st.session_state.get("unlock_round", 0) + 1
    st.session_state.pop("unlock_result", None)
    st.session_state.challenge_words = phrase.new_challenge()


def show_sound(clip: np.ndarray) -> None:
    """Draw the waveform and log-mel spectrogram of the cleaned clip."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    muted = "#a3a096"
    ramp = LinearSegmentedColormap.from_list("board", [ui.BOARD, "#14566a", "#3fb6d3", ui.CYAN, "#e9fbff"])
    seconds = np.arange(len(clip)) / config.SAMPLE_RATE
    mel = audio.log_mel_spectrogram(clip)
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7.6, 4.2), sharex=True,
                                      gridspec_kw={"height_ratios": [1, 2]})
    fig.patch.set_facecolor(ui.BOARD)
    top.plot(seconds, clip, color=ui.CHALK, linewidth=0.6, alpha=0.85)
    top.set_ylabel("Amplitude", color=muted, fontsize=9)
    bottom.imshow(mel, origin="lower", aspect="auto", cmap=ramp,
                  extent=[0, len(clip) / config.SAMPLE_RATE, 0, mel.shape[0]],
                  vmin=mel.max() - 70, vmax=mel.max())
    bottom.set_ylabel("Mel band (low to high pitch)", color=muted, fontsize=9)
    bottom.set_xlabel("Time (s)", color=muted, fontsize=9)
    for ax in (top, bottom):
        ax.set_facecolor(ui.BOARD)
        ax.tick_params(colors=muted, labelsize=8, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Waveform (top) and log-mel spectrogram (bottom): the picture of the sound both models start from")


@st.cache_resource(show_spinner=False)
def fetch_models(speaker_model: str, whisper_model: str) -> bool:
    """Download the model files if this machine does not have them yet.

    setup.bat does this on a PC; a cloud host starts from the bare code, so
    the first visit after every restart triggers the download (about a minute).
    """
    if not (models.speaker_ready(speaker_model) and models.whisper_ready(whisper_model)):
        models.download([speaker_model], [whisper_model])
    return True


# ------------------------------------------------------------- access code
if access.enabled() and not st.session_state.get("authorized"):
    st.html(ui.top_bar([("Private demo", "warn")]))
    st.html(ui.hero("", "Access code needed", "Private.",
                    "This lock is online for a class demo. Type the access code to open it."))
    wrong_codes = st.session_state.setdefault("gate_failures", [])   # this visitor's own count
    wait = access.seconds_locked(wrong_codes)
    if wait:
        st.html(ui.message("err", f"<b>Too many wrong codes.</b> <span>Try again in {wait} seconds.</span>"))
    with st.form("gate", border=False):
        entered = st.text_input("Access code", type="password")
        if st.form_submit_button("Open", type="primary") and not wait:
            if access.check(entered, wrong_codes):
                st.session_state.authorized = True
                st.rerun()
            st.html(ui.message("err", "<b>That code is not right.</b>"))
    st.stop()

# ------------------------------------------------------------------- set-up
config.ensure_dirs()
settings = config.load_settings()

try:
    if not (models.speaker_ready(settings["speaker_model"]) and models.whisper_ready(settings["whisper_model"])):
        st.html(ui.top_bar([("First start", "warn")]))
        with st.spinner("First start: downloading the speech models (about 235 MB). This takes about a minute ..."):
            fetch_models(settings["speaker_model"], settings["whisper_model"])
        st.rerun()
    lock = get_lock(settings["speaker_model"], settings["whisper_model"])
except models.ModelMissing as exc:
    st.html(ui.top_bar([("Setup needed", "warn")]))
    st.html(ui.message("err", f"<b>The model files are missing.</b> <span>{ui.esc(exc)}</span>"))
    st.stop()
except Exception as exc:  # download failed, or the library failed to load
    st.html(ui.message("err", f"<b>Could not load the speech models.</b> <span>{ui.esc(exc)}</span>"))
    st.stop()

if "challenge_words" not in st.session_state:
    reset_unlock()

users = speaker.list_users()
# Widget state may only be changed before the widget is drawn, so a newly
# enrolled (or deleted) user and page switches are applied here.
if "pending_user" in st.session_state:
    st.session_state.active_user = st.session_state.pop("pending_user")
if st.session_state.get("active_user") not in users:
    st.session_state.pop("active_user", None)
if "goto" in st.session_state:
    st.session_state.page = st.session_state.pop("goto")
if st.session_state.get("page") not in PAGES:
    st.session_state.page = "Unlock" if users else "Enroll"

with st.sidebar:
    st.html('<div class="vl-brand">voice<i>.</i>lock</div><span class="vl-side">Control panel</span>')
    if users:
        active_user = st.selectbox("Locked account", users, key="active_user",
                                   format_func=speaker.display_name, on_change=reset_unlock)
    else:
        active_user = None
        st.caption("No voice enrolled yet")
    challenge_on = st.toggle(
        "Challenge mode", value=False, on_change=reset_unlock,
        help="Adds two random words to say after the passphrase, so a recording "
             "of the owner made earlier cannot unlock.")
    reveal = st.toggle("Show the passphrase", value=False,
                       help="Handy while rehearsing. Leave off in the demo.")
    st.html('<span class="vl-side">Thresholds</span>')
    s_thr = st.slider("Voice match needs", 0.0, 1.0, float(settings["speaker_threshold"]), 0.01,
                      help="Cosine similarity between the attempt and the voiceprint. "
                           "Higher = stricter: fewer impostors get in, the owner is rejected more often.")
    p_thr = st.slider("Passphrase match needs", 0.0, 1.0, float(settings["phrase_threshold"]), 0.01,
                      help="How closely the transcript must match the passphrase.")
    if st.button("Save as default"):
        config.save_settings(speaker_threshold=round(s_thr, 2), phrase_threshold=round(p_thr, 2))
        st.toast("Thresholds saved")
    st.html('<span class="vl-side">Models</span>')
    ready_speaker = [m for m in config.SPEAKER_MODELS if models.speaker_ready(m)]
    ready_whisper = [m for m in config.WHISPER_MODELS if models.whisper_ready(m)]
    pick_speaker = st.selectbox(
        "Voice model", ready_speaker, index=ready_speaker.index(lock.encoder.model),
        format_func=lambda m: config.SPEAKER_MODELS[m]["label"],
        help="Each model scores on its own scale, so re-run the evaluation and "
             "re-apply the threshold after switching.")
    pick_whisper = st.selectbox(
        "Speech recognition", ready_whisper, index=ready_whisper.index(lock.transcriber.model),
        format_func=lambda m: config.WHISPER_MODELS[m]["label"],
        help="small.en is slower but copes better with accents and unusual words. "
             "Get it with: python scripts/download_models.py --whisper small.en")
    if (pick_speaker, pick_whisper) != (lock.encoder.model, lock.transcriber.model):
        config.save_settings(speaker_model=pick_speaker, whisper_model=pick_whisper)
        reset_unlock()
        st.rerun()
    st.caption("Hosted copy · recordings reset when it restarts" if config.compact_models()
               else "Everything runs on this computer")

# ------------------------------------------------------------------ top bar
if active_user:
    owner_name = speaker.display_name(active_user)
    pills = [(f"Owner · {owner_name}", "on")]
else:
    pills = [("No voice enrolled", "warn")]
if challenge_on:
    pills.append(("Challenge on", ""))
st.html(ui.top_bar(pills))

page = st.segmented_control("Page", PAGES, key="page", required=True,
                            format_func=PAGE_LABELS.get, label_visibility="collapsed")


# =================================================================== ENROLL
if page == "Enroll":
    pending = speaker.pending_load()
    takes = pending["takes"]
    recording = len(takes) > 0          # name and phrase are fixed once a take exists

    st.html(ui.heading("Step 01", "Teach the lock <em>your voice</em>.",
                       f"Say your passphrase {config.N_ENROLL} times. Every take that passes is saved "
                       "straight away, so a bad take only costs you that one take."))
    if not users and not recording:
        st.html(ui.steps([("y", "01 Enroll", "Record your passphrase five times."),
                          ("c", "02 Unlock", "Say it again and watch both checks pass."),
                          ("g", "03 Test", "Add other voices and measure the lock.")]))

    if recording:
        name, passphrase_text = pending["name"], pending["passphrase"]
        st.text_input("Your name", value=name, disabled=True, key="enroll_name_fixed")
        st.text_input("Passphrase", value=passphrase_text, disabled=True, key="enroll_phrase_fixed")
        st.caption("Name and passphrase are fixed while you record. Start over to change them.")
    else:
        name = st.text_input("Your name", key="enroll_name", placeholder="Type your first name")
        if "enroll_phrase" not in st.session_state:
            st.session_state.enroll_phrase = config.DEFAULT_PASSPHRASE

        def use_idea() -> None:
            if st.session_state.get("enroll_idea"):
                st.session_state.enroll_phrase = st.session_state.enroll_idea

        passphrase_text = st.text_input(
            "Passphrase", key="enroll_phrase",
            help="Any phrase of four or more everyday words. Type your own or tap an idea below.")
        st.pills("Ideas", config.PASSPHRASE_IDEAS, key="enroll_idea", on_change=use_idea,
                 label_visibility="collapsed")

    st.html(ui.slots(len(takes), config.N_ENROLL))
    enroll_round = st.session_state.get("enroll_round", 0)

    if len(takes) < config.N_ENROLL:
        take_audio = st.audio_input(f"Record take {len(takes) + 1} of {config.N_ENROLL}",
                                    key=f"enroll_mic_{enroll_round}")
        if take_audio is not None:
            take_bytes = take_audio.getvalue()
            take_key = audio_id(take_bytes) + passphrase_text
            rejected = st.session_state.get("enroll_rejected", {})
            why = None
            if not name.strip():
                why = "<b>Type your name first</b>, then record again."
            elif len(phrase.normalize(passphrase_text).split()) < 2:
                why = "<b>Type a passphrase first</b> (at least two words), then record again."
            elif rejected.get("id") == take_key:
                why = rejected["why"]
            else:
                try:
                    clip, issue = audio.prepare(take_bytes)
                except Exception as exc:
                    clip, issue = None, f"Could not read that recording: {exc}"
                kept = f"Your other {len(takes)} take{'s are' if len(takes) != 1 else ' is'} safe. " if takes else ""
                if issue:
                    why = f"<b>Take {len(takes) + 1} not kept.</b> <span>{ui.esc(issue)} {kept}Record it again.</span>"
                else:
                    with st.spinner("Checking the take ..."):
                        heard = lock.transcriber.transcribe(clip)
                    score = phrase.phrase_score(heard, passphrase_text)
                    if score < p_thr:
                        why = (f"<b>Take {len(takes) + 1} not kept.</b> <span>Whisper heard “{ui.esc(heard)}”, "
                               f"which is not the passphrase. {kept}Record it again, a little slower.</span>")
                    else:
                        speaker.pending_add(name, passphrase_text, clip, heard, score)
                        st.session_state.enroll_round = enroll_round + 1
                        st.session_state.pop("enroll_rejected", None)
                        st.rerun()
                if why:
                    st.session_state.enroll_rejected = {"id": take_key, "why": why}
            if why:
                st.html(ui.message("err", why))

    if takes:
        clips = speaker.pending_clips(pending)
        cache = st.session_state.setdefault("enroll_vectors", {})
        vectors = []
        for take, clip in zip(takes, clips):
            if take["file"] not in cache:
                cache[take["file"]] = lock.encoder.embed(clip)
            vectors.append(cache[take["file"]])
        agreement = speaker.consistency(np.stack(vectors)) if len(vectors) > 1 else [None] * len(vectors)
        for i, (take, clip) in enumerate(zip(takes, clips)):
            row, redo = st.columns([8, 1.3], vertical_alignment="center")
            row.html(ui.take_row(i + 1, take["heard"], len(clip) / config.SAMPLE_RATE, agreement[i]))
            if redo.button("Redo", key=f"redo_{take['file']}"):
                speaker.pending_remove(i)
                st.rerun()

        left, right = st.columns([2, 1], vertical_alignment="center")
        ready = len(takes) >= config.N_ENROLL
        if left.button("Save my voiceprint" if ready else
                       f"{config.N_ENROLL - len(takes)} more take{'s' if config.N_ENROLL - len(takes) != 1 else ''} to go",
                       type="primary", disabled=not ready):
            try:
                saved = lock.enroll(name, passphrase_text, clips)
                speaker.pending_clear()
                st.session_state.pop("enroll_vectors", None)
                st.session_state.pending_user = saved.user
                st.session_state.enroll_done = saved.display_name
                reset_unlock()
                go("Unlock")
                st.rerun()
            except Exception as exc:
                st.html(ui.message("err", f"<b>Could not save.</b> <span>{ui.esc(exc)}</span>"))
        if right.button("Start over"):
            speaker.pending_clear()
            st.session_state.pop("enroll_vectors", None)
            st.session_state.pop("enroll_rejected", None)
            st.session_state.enroll_round = enroll_round + 1
            st.rerun()

    if users:
        st.html(ui.heading("Enrolled", "Voices this lock knows", small=True))
        for user in users:
            cols = st.columns([8, 1.6], vertical_alignment="center")
            try:
                info = lock.profile(user)
                cols[0].html(f'<div class="vl-take"><span class="n">●</span><span class="t">{ui.esc(info.display_name)}</span>'
                             f'<span class="m">{len(info.embeddings)} takes · {ui.esc(info.created)}</span></div>')
            except Exception as exc:
                cols[0].html(ui.message("err", f"{ui.esc(user)}: could not load ({ui.esc(exc)})"))
            if cols[1].button("Delete", key=f"delete_{user}"):
                speaker.delete_user(user)
                reset_unlock()
                st.rerun()


# =================================================================== UNLOCK
elif page == "Unlock":
    if st.session_state.get("enroll_done"):
        st.html(ui.message("ok", f"<b>{ui.esc(st.session_state.pop('enroll_done'))} is enrolled.</b> "
                                 "<span>Say your passphrase below to try the lock.</span>"))
    if not active_user:
        st.html(ui.hero("", "No owner yet", "Empty.", "The lock needs a voice before it can check anyone."))
        st.button("Enroll your voice", type="primary", on_click=go, args=("Enroll",))
    else:
        profile = lock.profile(active_user)
        challenge = st.session_state.challenge_words if challenge_on else None
        round_id = st.session_state.get("unlock_round", 0)
        card_slot = st.empty()

        recorded = st.audio_input("Record your attempt", key=f"unlock_mic_{round_id}")
        with st.expander("Or upload a recording"):
            uploaded = st.file_uploader("Audio file", key=f"unlock_file_{round_id}", type=AUDIO_TYPES,
                                        label_visibility="collapsed")
        source = recorded or uploaded

        if source is not None:
            data = source.getvalue()
            key = audio_id(data)
            cached = st.session_state.get("unlock_result")
            if not cached or cached["id"] != key:
                try:
                    with st.spinner("Checking voice and passphrase ..."):
                        measurement = lock.measure(profile, data if recorded else source)
                    st.session_state.unlock_result = {"id": key, "m": measurement}
                    log_attempt(lock.decide(profile, measurement, challenge, s_thr, p_thr))
                except Exception as exc:
                    st.session_state.pop("unlock_result", None)
                    st.html(ui.message("err", f"<b>Could not read that recording.</b> <span>{ui.esc(exc)}</span>"))

        result = st.session_state.get("unlock_result") if source is not None else None
        kicker = f"Account · <b>{ui.esc(profile.display_name)}</b>"
        if result is None:
            say = f"“{profile.passphrase}”" if reveal else ""
            why = "Say your passphrase to unlock." if not challenge else "Say your passphrase, then the two words."
            card_slot.html(ui.hero("", kicker, "Locked.", why, say, [w.upper() for w in challenge] if challenge else None))
        else:
            m = result["m"]
            decision = lock.decide(profile, m, challenge, s_thr, p_thr)
            if decision.unlocked:
                card_slot.html(ui.hero("open", kicker, "Unlocked.", decision.reason))
            else:
                card_slot.html(ui.hero("denied", kicker, "Denied.", decision.reason))

            if m.issue is None:
                left, right = st.columns(2)
                who = ui.esc(profile.display_name)
                left.html(ui.factor(
                    "Factor 01 · Who is speaking", decision.speaker_ok, decision.speaker_score,
                    decision.speaker_threshold,
                    (f"Sounds like {who}." if decision.speaker_ok else f"Does not sound like {who}.")
                    + " <span>Similarity to the enrolled voiceprint.</span>"))
                heard = ui.esc(decision.heard) or "nothing"
                detail = f'<span>Whisper heard</span><div class="vl-heard">“{heard}”</div>'
                if reveal:
                    detail += f"<span>Expected “{ui.esc(decision.expected)}”</span>"
                right.html(ui.factor("Factor 02 · What was said", decision.phrase_ok, decision.phrase_score,
                                     decision.phrase_threshold, detail))
                st.html(f'<div class="mono vl-meta">{m.seconds:.1f} s of speech · both models answered in '
                        f'{m.latency_ms:.0f} ms · the yellow mark is the pass line</div>')
                with st.expander("What the models saw"):
                    show_sound(m.clip)
            if decision.unlocked:
                vault = config.DATA_DIR / f"vault_{profile.user}.txt"
                st.html(ui.heading("Vault", "Only visible while <em>unlocked</em>", small=True))
                note = st.text_area("Secret note", value=vault.read_text(encoding="utf-8") if vault.exists() else
                                    "This note is protected by my voice.")
                if st.button("Save note"):
                    vault.write_text(note, encoding="utf-8")
                    st.toast("Note saved")
            st.button("Lock again", on_click=reset_unlock, type="primary")


# =============================================================== TEST CLIPS
elif page == "Test clips":
    st.html(ui.heading("Step 03", "Collect the <em>test set</em>.",
                       "This page is for measuring the lock, not for using it. Record attempts that should "
                       "open it (you, right passphrase) and attempts that should not (you with a wrong phrase, "
                       "someone else with your passphrase). Each clip is saved with its label, and page 04 "
                       "counts how many of each kind got in. Aim for at least 10 of your own and 10 from "
                       "other people."))
    if not active_user:
        st.html(ui.message("info", "<b>Enroll first.</b> <span>The test clips are scored against your voiceprint.</span>"))
        st.button("Enroll your voice", type="primary", on_click=go, args=("Enroll",))
    else:
        profile = lock.profile(active_user)
        kind = st.selectbox("Kind of attempt", list(TRIAL_TYPES),
                            format_func=lambda t: f"{TRIAL_TYPES[t][0]}  (should {TRIAL_TYPES[t][1]})")
        is_owner = kind.startswith("genuine") or kind == "replay"
        who = profile.display_name if is_owner else st.text_input(
            "Who is speaking?", key="trial_speaker", placeholder="Their first name")
        all_trials = list_trials()
        existing = [t for t in all_trials if t.type == kind]
        trial_round = st.session_state.get("trial_round", 0)

        trial_challenge = None
        if kind.endswith("wrong"):
            options = phrase.wrong_phrases(profile.passphrase)
            to_say = options[len(existing) % len(options)]
        elif kind == "genuine_challenge":
            trial_challenge = st.session_state.setdefault("trial_challenge", phrase.new_challenge())
            to_say = f"{profile.passphrase} ... {' '.join(trial_challenge)}"
        else:
            to_say = profile.passphrase
        if kind == "replay":
            st.html(ui.message("info", "<b>Replay attack.</b> <span>Play a recording of the owner saying the "
                                       "passphrase (for example from a phone) into the microphone while recording here.</span>"))
        else:
            st.html(f'<span class="mono">Say this</span><div class="vl-say" style="margin-top:6px">“{ui.esc(to_say)}”</div>')

        trial_audio = st.audio_input("Record the clip", key=f"trial_mic_{trial_round}")
        extra_files = st.file_uploader(
            "Or add recordings people sent you (voice notes work)", accept_multiple_files=True,
            type=AUDIO_TYPES, key=f"trial_files_{trial_round}")
        incoming = ([trial_audio] if trial_audio is not None else []) + list(extra_files or [])
        if incoming and st.button(f"Add {len(incoming)} clip{'s' if len(incoming) != 1 else ''} to the test set",
                                  type="primary"):
            if not str(who).strip():
                st.html(ui.message("err", "<b>Enter the speaker's name first.</b>"))
            else:
                notes: List[tuple] = []
                for item in incoming:
                    try:
                        clip, issue = audio.prepare(item)
                    except Exception as exc:
                        clip, issue = None, str(exc)
                    if issue:
                        notes.append(("err", f"<b>Skipped {ui.esc(getattr(item, 'name', 'recording'))}.</b> "
                                             f"<span>{ui.esc(issue)}</span>"))
                        continue
                    audio.save_wav(next_path(kind, who, trial_challenge), clip)
                    score, heard = lock.score_clip(profile, clip)
                    notes.append(("ok", f"<b>Saved.</b> <span>Voice score {score:.2f}. Whisper heard “{ui.esc(heard)}”</span>"))
                st.session_state.trial_messages = notes
                st.session_state.trial_round = trial_round + 1
                st.session_state.pop("trial_challenge", None)
                st.rerun()
        for kind_of_note, text in st.session_state.pop("trial_messages", []):
            st.html(ui.message(kind_of_note, text))

        st.html(ui.heading("So far", "What is in the test set", small=True))
        table = pd.DataFrame({
            "Kind of attempt": [TRIAL_TYPES[t][0] for t in TRIAL_TYPES],
            "Should": [TRIAL_TYPES[t][1] for t in TRIAL_TYPES],
            "Clips": [sum(1 for x in all_trials if x.type == t) for t in TRIAL_TYPES],
            "Speakers": [len({x.speaker for x in all_trials if x.type == t}) for t in TRIAL_TYPES],
        })
        st.dataframe(table, hide_index=True)
        st.caption(f"Clips are saved in {config.TRIALS_DIR}")


# ================================================================== RESULTS
else:
    st.html(ui.heading("Step 04", "Measure <em>how well</em> it works.",
                       "The lock's report card. It runs every clip from page 03 through each factor alone "
                       "and through both together, then builds the results table: how often you got in and "
                       "how often impostors got through."))
    if not active_user:
        st.html(ui.message("info", "<b>Enroll and record test clips first.</b>"))
    else:
        apply_threshold = st.toggle(
            "Save the measured threshold as the lock's default", value=False,
            help="Sets the voice threshold to the equal-error-rate point found on your test clips.")
        compare = st.toggle("Also compare speaker models", value=False,
                            help="Needs the extra models: python scripts/download_models.py --all")
        if st.button("Run the evaluation", type="primary"):
            if not list_trials():
                st.html(ui.message("err", "<b>No test clips yet.</b> <span>Record some on the Test clips page.</span>"))
            else:
                from eval import evaluate
                with st.spinner("Scoring every test clip ..."):
                    try:
                        outcome = evaluate.run(active_user, apply=apply_threshold, compare=compare,
                                               verbose=False, lock=lock)
                        few = min(outcome.get("n_genuine", 0), outcome.get("n_impostor", 0)) < 5
                        st.session_state.eval_note = (
                            "<b>Small test set.</b> <span>Fewer than 5 owner or impostor clips with the right "
                            "passphrase, so treat the threshold and error rates as rough.</span>" if few else "")
                        if apply_threshold:
                            st.rerun()
                    except Exception as exc:
                        st.html(ui.message("err", f"<b>Evaluation failed.</b> <span>{ui.esc(exc)}</span>"))
        if st.session_state.get("eval_note"):
            st.html(ui.message("info", st.session_state.eval_note))
        summary = config.RESULTS_DIR / "summary.md"
        if summary.exists():
            for image in ("unlock_rates", "scores_by_type", "far_frr_threshold", "roc"):
                dark = config.RESULTS_DIR / f"{image}_dark.png"
                light = config.RESULTS_DIR / f"{image}.png"
                if dark.exists() or light.exists():
                    st.image(str(dark if dark.exists() else light))
            st.markdown(summary.read_text(encoding="utf-8"))
            st.caption(f"Report files (with light versions of the figures for slides) are in {config.RESULTS_DIR}")
        else:
            st.caption("No results yet")

    benchmark = config.ROOT / "results" / "fsdd"
    if (benchmark / "summary.md").exists():
        st.html(ui.heading("Public benchmark", "1,080 trials on a <em>public dataset</em>",
                           "The same evaluation on the Free Spoken Digit Dataset: 6 speakers, each taking a "
                           "turn as the owner while the other five attack. It ships with the project, so "
                           "these numbers are here before you record anything.", small=True))
        for image in ("unlock_rates", "scores_by_type"):
            if (benchmark / f"{image}_dark.png").exists():
                st.image(str(benchmark / f"{image}_dark.png"))
        with st.expander("Full benchmark report"):
            st.markdown((benchmark / "summary.md").read_text(encoding="utf-8"))

    st.html(ui.heading("Log", "Every attempt at the lock", small=True))
    attempts = read_attempts()
    if attempts:
        log = pd.DataFrame(attempts)[["time", "user", "unlocked", "speaker_score", "phrase_score", "heard", "reason"]]
        st.dataframe(log.iloc[::-1].head(50), hide_index=True)
        if st.button("Clear the log"):
            config.ATTEMPTS_LOG.unlink(missing_ok=True)
            st.rerun()
    else:
        st.caption("No attempts yet")

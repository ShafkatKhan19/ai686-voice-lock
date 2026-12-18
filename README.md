# Voice Lock

A lock that opens only when the **right person** says the **right passphrase**.

| Factor | Question | Model | Passes when |
|---|---|---|---|
| 1. Voice | Who is speaking? | Speaker-embedding network (WeSpeaker ResNet34, trained on VoxCeleb) | cosine similarity to the owner's voiceprint is above a threshold |
| 2. Passphrase | What was said? | Whisper base.en speech recognition | the transcript matches the passphrase |

Either factor alone is weak. A voice match alone opens for the owner saying
anything; a passphrase alone opens for anyone who overheard it. The lock needs
both, and the evaluation measures how much that helps.

Everything runs locally on the CPU. No GPU, no PyTorch, no account or API key.

## Quick start

**Windows:** double-click `setup.bat` (one time, downloads about 235 MB of
models), then `run.bat`.

**macOS / Linux:** `sh setup.sh`, then `sh run.sh`.

The app opens at http://localhost:8501. Use it on the computer that runs it:
browsers only allow the microphone on `localhost`.

Then, in the app:

1. **Enroll**: type your name, keep the suggested passphrase or type your own,
   and record five takes. Each accepted take is saved to disk immediately, so
   a rejected take or a page refresh never loses the earlier ones.
2. **Unlock**: record an attempt. The screen shows both factors and why the
   lock opened or stayed shut.
3. **Test clips**: record the trials for the evaluation (you, friends, wrong
   phrases, a replayed recording). Friends can also send voice notes to upload.
4. **Results**: run the evaluation and read the tables and plots.

Enroll on the microphone and in the kind of room you will demo in. A voiceprint
made on one microphone scores lower on a different one.

## How it works

```
recording
   -> audio.prepare()      mono, 16 kHz, trim silence, check quality, normalise level
   -> speaker.embed()      256-number voice embedding      -> cosine vs voiceprint -> factor 1
   -> phrase.transcribe()  Whisper transcript              -> fuzzy match          -> factor 2
   -> lock.decide()        unlocked = factor 1 AND factor 2
```

- **Enrollment** averages the embeddings of five takes into one voiceprint.
  Each take is transcribed first and rejected if it is not the passphrase, and
  a take that disagrees with the others is flagged. Only the rejected take has
  to be repeated.
- **Voice score** is the cosine similarity between the attempt's embedding and
  the voiceprint (1 = identical direction, 0 = unrelated).
- **Phrase score** compares the transcript to the passphrase with spaces
  removed, so small recognition slips ("hellocomputer") still pass. Every
  passphrase word must also appear somewhere in the transcript, so changing
  one word ("... let me out") fails. Whisper is never told the passphrase.
- **Challenge mode** (sidebar switch) adds two random words to say after the
  passphrase. A recording of the owner made earlier cannot contain them, which
  defeats the replay attack that two fixed factors cannot stop.

## Project layout

```
app.py                  the lock screen (Streamlit)
run.py                  starts the app and opens the browser
share.py                puts the app online behind an access code (share.bat)
.streamlit/config.toml  colours and settings for the app
static/fonts/           the three fonts the app uses (bundled, works offline)
src/
  ui.py                 the look: stylesheet and HTML building blocks
  config.py             paths, passphrase defaults, thresholds, model list
  audio.py              reading, resampling, trimming, quality checks, recording
  speaker.py            factor 1: embeddings, enrollment, voiceprints
  phrase.py             factor 2: Whisper, phrase matching, challenge words
  lock.py               combines both factors, logs every attempt
  models.py             model file locations and downloads
  access.py             the access code for public links
eval/
  trials.py             the kinds of test recordings and where they live
  collect.py            record or import test clips from the command line
  evaluate.py           FAR / FRR / EER, tables, summary.md
  plots.py              the four figures
  metrics.py            error rates, EER, confidence intervals
  benchmark_fsdd.py     the same evaluation on a public dataset
scripts/
  bootstrap.py          one-time setup (called by setup.bat / setup.sh)
  download_models.py    fetches the model files
  selftest.py           checks the installation without a microphone
tests/test_logic.py     fast tests of matching, metrics and audio clean-up
data/                   your enrollment, test clips, settings (created on use)
results/                evaluation output (created on use)
```

## Evaluation

Record test clips of each kind (in the app, or with `eval/collect.py`):

| Folder in `data/trials/` | Who and what | The lock should |
|---|---|---|
| `genuine_correct` | owner, right passphrase | unlock |
| `genuine_wrong` | owner, wrong phrase | stay locked |
| `impostor_correct` | someone else, right passphrase | stay locked |
| `impostor_wrong` | someone else, wrong phrase | stay locked |
| `replay` | a recording of the owner played into the mic | stay locked |
| `genuine_challenge` | owner, passphrase + challenge words | unlock |

Aim for at least 10 `genuine_correct` and 10 `impostor_correct` clips, from as
many different people as you can get. Then:

```
python -m eval.evaluate              # tables + plots in results/
python -m eval.evaluate --apply      # also save the measured threshold
python -m eval.evaluate --compare    # also compare speaker models
                                     # (first: python scripts/download_models.py --all)
python -m eval.benchmark_fsdd        # same analysis on a public dataset, 1,080 trials
```

(Use `.venv\Scripts\python` on Windows or `.venv/bin/python` on macOS/Linux, or
press the button in the Results tab.)

`results/summary.md` contains:

- how often each kind of attempt unlocked with the voice factor alone, the
  passphrase factor alone, and both together
- FAR and FRR of the lock with 95% confidence intervals
- the equal error rate (EER) of the voice factor, the threshold at that point,
  and a leave-one-out estimate that does not reuse the test clips to set it
- the replay attack result with and without challenge mode
- every clip the lock got wrong, with what Whisper heard

Figures: `unlock_rates.png`, `scores_by_type.png`, `far_frr_threshold.png`,
`roc.png` (light, for the report and slides), plus a `_dark` copy of each that
the app shows.

## Command reference

```
python scripts/selftest.py                          check the installation
python tests/test_logic.py                          run the logic tests
python -m eval.collect --type genuine_correct --n 10
python -m eval.collect --type impostor_correct --speaker ali --n 5
python -m eval.collect --type impostor_correct --speaker sara --import notes/*.m4a
```

Settings live in `src/config.py`. Thresholds saved from the app or by
`--apply` go to `data/settings.json`.

If Whisper keeps mishearing your passphrase, download the larger model with
`python scripts/download_models.py --whisper small.en` (636 MB) and pick it
under Models in the app's sidebar. It is roughly four times slower and more
accurate with accents. `tiny.en` is the faster, less accurate option.

## Putting it online

A public link lets you open the lock from any phone or laptop (the microphone
needs https, which both options below provide). Anyone who opens the link is
asked for an **access code** before they see anything.

**Option A: straight from this computer (fastest).** Run `share.bat`
(`python share.py` on macOS/Linux). It starts a second, code-protected copy of
the app, opens a free Cloudflare quick tunnel to it and prints the public link
and the code. Your enrollment, test clips and results are all there because it
is the same data folder. The link lives while that window stays open; each run
makes a new link. Needs [cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/).

**Option B: Streamlit Community Cloud (works with this computer off).**

1. Set the access code: `python scripts/set_access_code.py` prints a new code
   and saves only its hash in `.streamlit/access_hash.txt`. Keep the code.
2. Push this folder to a GitHub repository. The `.gitignore` keeps recordings
   and models out of it; the hash file is safe to publish because the code
   cannot be read back from it.
3. At share.streamlit.io choose Create app, pick the repository, branch `main`
   and main file `app.py`, then Deploy. No secrets or settings are needed.
4. The first visit downloads the models, which takes about a minute.

Run on your own computer with `run.bat`, the app skips the code. The hosted
copy uses the 8-bit Whisper files, which need about 175 MB less memory and
transcribed the test phrases as accurately as the full ones.

On the cloud the storage is temporary: when the app restarts (for example
after it has slept), enrollments and test clips are gone, so enroll again on
the device you will demo with. Open the link a few minutes before a demo to
wake it up. The Results page always shows the bundled public benchmark, so
there is a results table even on a fresh copy.

What protects a public copy:

- Nothing is shown before the access code. Only a slow hash of the code is in
  the repository, so reading the code base does not reveal it.
- Wrong codes are answered one at a time for the whole site, each after a
  short wait, which makes guessing impractical. Five wrong codes pause that
  one visitor for a minute; they never lock anyone else out.
- Names typed into the app are reduced to letters and digits before they are
  used as folder names, and every typed or transcribed text is escaped before
  it is shown.
- Uploads are limited to 10 MB per file, visitors never see error details, and
  Streamlit's own toolbar (share, edit, source link) is hidden.

The access code is the lock on the door: anyone you give it to can enroll,
delete voices and read the attempt log, so share it only with people you trust.

Recordings made through a public link are processed and stored on whichever
machine hosts the app: this computer for option A, Streamlit's servers for
option B.

## Design

The app borrows the look of the hestia.for.you page: a near-black board,
cream chalk text, a glowing yellow accent, Space Grotesk for words, JetBrains
Mono for the small upper-case labels and Caveat for handwritten phrases. To
change the look, edit `src/ui.py` (stylesheet) and `.streamlit/config.toml`
(base colours).

## Known limits

- **Replay**: a good recording of the owner saying the passphrase passes both
  fixed factors. Challenge mode is the countermeasure here; real products add
  liveness detection.
- **Voice cloning**: not tested. A cloned voice could defeat factor 1, and
  with challenge mode off, factor 2 as well.
- **Speech recognition slips** cause most false rejects. Passphrases made of
  everyday words are transcribed more reliably than rare ones.
- **Microphone and room changes** lower the owner's voice score. Enroll where
  you will use the lock, or re-run the evaluation and re-apply the threshold.
- **Small test sets** give wide confidence intervals; the report shows them.

## Models and data

- Speaker models: WeSpeaker ResNet34 and CAM++, NVIDIA TitaNet-small, all
  trained on VoxCeleb, in ONNX format.
- Speech recognition: OpenAI Whisper base.en, ONNX export.
- Both run through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), which
  also hosts the model files used here.
- Public benchmark: [Free Spoken Digit Dataset](https://github.com/Jakobovski/free-spoken-digit-dataset).

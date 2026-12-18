"""Look and feel of the app: one stylesheet and a few HTML building blocks.

The design language is the hestia.for.you page: a near-black board, cream
chalk text, a glowing yellow accent, Space Grotesk for words and JetBrains
Mono for small upper-case labels. Fonts are bundled in static/fonts so the
app looks the same with no internet connection.
"""
from __future__ import annotations

import html
from typing import List, Optional, Sequence

BOARD, CHALK = "#090d0c", "#f4f1e6"
YELLOW, CYAN, PINK, GREEN = "#ffe168", "#7fe9ff", "#ff8fb3", "#9dffb3"

CSS = """
<style>
@font-face{font-family:"Space Grotesk";src:url("app/static/fonts/SpaceGrotesk.ttf") format("truetype");font-weight:300 700;font-display:swap}
@font-face{font-family:"JetBrains Mono";src:url("app/static/fonts/JetBrainsMono.ttf") format("truetype");font-weight:100 800;font-display:swap}
@font-face{font-family:"Caveat";src:url("app/static/fonts/Caveat.ttf") format("truetype");font-weight:400 700;font-display:swap}

:root{--board:#090d0c;--chalk:#f4f1e6;--dim:rgba(244,241,230,.62);--faint:rgba(244,241,230,.38);
  --line:rgba(244,241,230,.16);--yel:#ffe168;--cy:#7fe9ff;--pk:#ff8fb3;--gr:#9dffb3;
  --sans:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"JetBrains Mono",ui-monospace,Consolas,Menlo,monospace;
  --hand:"Caveat","Segoe Print","Bradley Hand",cursive;--ease:cubic-bezier(.16,.84,.24,1)}

/* ---------- page ---------- */
.stApp{background:
   radial-gradient(900px 520px at 85% -8%, rgba(255,225,104,.07), transparent 60%),
   radial-gradient(760px 520px at -10% 30%, rgba(127,233,255,.055), transparent 60%),
   var(--board);color:var(--chalk);font-family:var(--sans)}
.stApp:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.5;
   background-image:radial-gradient(rgba(244,241,230,.07) 1px, transparent 1px);background-size:26px 26px}
[data-testid="stHeader"]{background:transparent}
/* Streamlit's own toolbar (share, edit, source link, menu) is not part of the lock, and on a
   phone it sat on top of the status pills. The sidebar button in the same bar stays. */
[data-testid="stToolbarActions"],[data-testid="stMainMenu"],[data-testid="stAppDeployButton"]{display:none!important}
[data-testid="stMainBlockContainer"],.block-container{max-width:860px;padding-top:2.4rem;padding-bottom:5rem}
html,body,.stApp,p,li,label,input,textarea,button{font-family:var(--sans)}
.stApp p,.stApp li{font-size:17px;line-height:1.5}
.stApp h1,.stApp h2,.stApp h3{font-family:var(--sans);font-weight:600;letter-spacing:-.04em;line-height:1;color:var(--chalk)}
.stApp a{color:var(--cy)}
.stApp hr{border-color:var(--line)}
code,pre,.stCode{font-family:var(--mono)!important}

/* ---------- small upper-case labels ---------- */
.mono,[data-testid="stWidgetLabel"] p,[data-testid="stCaptionContainer"] p{
   font-family:var(--mono)!important;font-size:11px!important;letter-spacing:.16em;text-transform:uppercase;color:var(--dim)!important}
.mono b{color:var(--yel);font-weight:500}

/* ---------- top bar ---------- */
.vl-top{display:flex;justify-content:space-between;align-items:center;margin:0 0 20px}
.vl-brand{font-weight:700;font-size:23px;letter-spacing:-.03em}
.vl-brand i{font-style:normal;color:var(--yel);text-shadow:0 0 14px rgba(255,225,104,.7)}
.vl-pills{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.vl-pill{font-family:var(--mono);font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--chalk);
   border:1px solid var(--line);border-radius:99px;padding:8px 13px;background:rgba(9,13,12,.55);white-space:nowrap}
.vl-pill.on{color:#0b0f0e;background:var(--gr);border-color:var(--gr);box-shadow:0 0 16px rgba(157,255,179,.4)}
.vl-pill.warn{color:var(--yel);border-color:rgba(255,225,104,.5)}

/* ---------- headings and lead text ---------- */
.vl-h{font-weight:600;letter-spacing:-.04em;line-height:.98;font-size:clamp(34px,6vw,52px);margin:6px 0 0}
.vl-h em{font-style:normal;color:var(--yel)}
.vl-h.small{font-size:clamp(24px,3.6vw,30px);letter-spacing:-.03em}
.vl-lead{color:var(--dim);font-size:17px;line-height:1.5;margin:12px 0 4px;max-width:34em}
.vl-kicker{display:block;margin-bottom:10px}
.vl-sec{margin:34px 0 10px}

/* ---------- the lock ---------- */
.vl-hero{position:relative;display:flex;gap:28px;align-items:center;border:1px solid var(--line);border-radius:22px;
   padding:30px 30px;background:rgba(244,241,230,.025);margin:6px 0 18px;overflow:hidden;transition:border-color .5s var(--ease),box-shadow .5s var(--ease)}
.vl-hero.open{border-color:rgba(157,255,179,.6);box-shadow:0 0 44px rgba(157,255,179,.13), inset 0 0 60px rgba(157,255,179,.05)}
.vl-hero.denied{border-color:rgba(255,143,179,.6);box-shadow:0 0 44px rgba(255,143,179,.12), inset 0 0 60px rgba(255,143,179,.05)}
.vl-lockwrap{position:relative;flex:0 0 132px;height:150px;display:flex;align-items:center;justify-content:center}
.vl-lock{position:relative;width:104px;height:134px;color:var(--chalk);filter:drop-shadow(0 0 10px rgba(244,241,230,.4));transition:color .5s var(--ease)}
.vl-lock .sh{position:absolute;left:22px;top:2px;width:60px;height:62px;border:5px solid currentColor;border-bottom:0;
   border-radius:30px 30px 0 0;transform-origin:96% 100%;transition:transform .7s var(--ease);box-sizing:border-box}
.vl-lock .bd{position:absolute;left:4px;top:60px;width:96px;height:72px;border:5px solid currentColor;border-radius:18px;box-sizing:border-box}
.vl-lock .bd i{position:absolute;left:50%;top:18px;width:14px;height:14px;margin-left:-7px;border-radius:50%;background:currentColor}
.vl-lock .bd b{position:absolute;left:50%;top:28px;width:5px;height:18px;margin-left:-2.5px;border-radius:3px;background:currentColor}
.vl-hero.open .vl-lock{color:var(--gr);filter:drop-shadow(0 0 14px rgba(157,255,179,.65))}
.vl-hero.open .vl-lock .sh{transform:translateY(-12px) rotate(24deg)}
.vl-hero.denied .vl-lock{color:var(--pk);filter:drop-shadow(0 0 14px rgba(255,143,179,.6));animation:vl-shake .5s var(--ease)}
.vl-ring{position:absolute;width:118px;height:118px;border-radius:50%;border:1px solid var(--cy);top:24px;left:7px;opacity:0;animation:vl-ping 2.4s infinite}
.vl-ring.b{animation-delay:1.2s}
.vl-hero.open .vl-ring,.vl-hero.denied .vl-ring{display:none}
@keyframes vl-ping{from{transform:scale(.72);opacity:.75}to{transform:scale(1.45);opacity:0}}
@keyframes vl-shake{0%,100%{transform:translateX(0)}20%{transform:translateX(-9px)}40%{transform:translateX(8px)}60%{transform:translateX(-5px)}80%{transform:translateX(3px)}}
.vl-hero-text{flex:1;min-width:0}
.vl-state{font-weight:600;letter-spacing:-.045em;line-height:.92;font-size:clamp(46px,8.5vw,84px);margin:4px 0 0}
.vl-hero.open .vl-state{color:var(--gr);text-shadow:0 0 26px rgba(157,255,179,.35)}
.vl-hero.denied .vl-state{color:var(--pk);text-shadow:0 0 26px rgba(255,143,179,.3)}
.vl-why{color:var(--dim);font-size:18px;margin:14px 0 0;line-height:1.4}
.vl-say{font-family:var(--hand);font-weight:700;font-size:clamp(28px,4.6vw,40px);line-height:1.05;margin:14px 0 0;
   color:var(--chalk);text-shadow:0 0 14px rgba(255,255,255,.4)}
.vl-words{display:inline-flex;gap:10px;align-items:center;margin-top:14px;flex-wrap:wrap}
.vl-word{font-family:var(--mono);font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:#0b0f0e;background:var(--cy);
   border-radius:99px;padding:7px 15px;box-shadow:0 0 18px rgba(127,233,255,.45);font-weight:500}
@media(max-width:640px){.vl-hero{flex-direction:column;align-items:flex-start;padding:24px 22px}.vl-lockwrap{height:132px}}

/* ---------- factor cards ---------- */
.vl-factor{border:1px solid var(--line);border-radius:18px;padding:20px 20px 18px;background:rgba(244,241,230,.025);height:100%}
.vl-factor.pass{border-color:rgba(157,255,179,.45)}
.vl-factor.fail{border-color:rgba(255,143,179,.45)}
.vl-score{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:44px;letter-spacing:-.02em;line-height:1;margin:14px 0 0}
.vl-score small{font-size:13px;color:var(--dim);letter-spacing:.06em;margin-left:10px}
.vl-factor.pass .vl-score b{color:var(--gr);font-weight:500;text-shadow:0 0 18px rgba(157,255,179,.35)}
.vl-factor.fail .vl-score b{color:var(--pk);font-weight:500;text-shadow:0 0 18px rgba(255,143,179,.3)}
.vl-meter{position:relative;height:8px;border-radius:9px;background:var(--line);margin:16px 0 0}
.vl-meter i{position:absolute;left:0;top:0;bottom:0;border-radius:9px;display:block}
.vl-factor.pass .vl-meter i{background:var(--gr);box-shadow:0 0 10px rgba(157,255,179,.6)}
.vl-factor.fail .vl-meter i{background:var(--pk);box-shadow:0 0 10px rgba(255,143,179,.5)}
.vl-meter u{position:absolute;top:-6px;bottom:-6px;width:2px;background:var(--yel);box-shadow:0 0 8px var(--yel);text-decoration:none}
.vl-verdict{margin:16px 0 0;font-size:15.5px;line-height:1.4;color:var(--chalk);word-wrap:break-word}
.vl-verdict span{color:var(--dim)}
.vl-heard{font-family:var(--hand);font-weight:700;font-size:25px;line-height:1.1;color:var(--chalk);text-shadow:0 0 12px rgba(255,255,255,.3)}
.vl-meta{margin:14px 2px 0}

/* ---------- messages ---------- */
.vl-msg{border:1px solid var(--line);border-radius:14px;padding:13px 16px;margin:10px 0;font-size:15.5px;line-height:1.45;background:rgba(244,241,230,.02)}
.vl-msg.err{border-color:rgba(255,143,179,.55);color:var(--pk)}
.vl-msg.ok{border-color:rgba(157,255,179,.55);color:var(--gr)}
.vl-msg.info{border-color:rgba(127,233,255,.45);color:var(--cy)}
.vl-msg b{font-weight:600}
.vl-msg span{color:var(--chalk)}

/* ---------- enrollment ---------- */
.vl-slots{display:flex;gap:12px;align-items:center;margin:18px 0 6px;flex-wrap:wrap}
.vl-slot{width:46px;height:46px;border-radius:50%;border:1.5px solid var(--line);display:flex;align-items:center;justify-content:center;
   font-family:var(--mono);font-size:14px;color:var(--faint)}
.vl-slot.done{border-color:var(--gr);color:#0b0f0e;background:var(--gr);box-shadow:0 0 16px rgba(157,255,179,.45);font-weight:500}
.vl-slot.now{border-color:var(--yel);color:var(--yel);box-shadow:0 0 16px rgba(255,225,104,.35);animation:vl-pulse 1.8s infinite}
@keyframes vl-pulse{50%{box-shadow:0 0 26px rgba(255,225,104,.6)}}
.vl-slotnote{margin-left:8px}
.vl-take{display:flex;gap:14px;align-items:baseline;border-bottom:1px solid var(--line);padding:11px 2px}
.vl-take .n{font-family:var(--mono);font-size:12px;letter-spacing:.14em;color:var(--gr)}
.vl-take .t{flex:1;min-width:0;font-size:16px}
.vl-take .m{font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--dim);white-space:nowrap}
.vl-take .m.bad{color:var(--pk)}
.vl-steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 6px}
.vl-step{border:1px solid var(--line);border-radius:14px;padding:14px 14px 13px;background:rgba(244,241,230,.02)}
.vl-step b{display:block;font-family:var(--mono);font-size:11px;letter-spacing:.16em;font-weight:500;margin-bottom:8px}
.vl-step span{font-size:15px;color:var(--dim);line-height:1.35;display:block}
.vl-step.y b{color:var(--yel)}.vl-step.c b{color:var(--cy)}.vl-step.g b{color:var(--gr)}
@media(max-width:640px){.vl-steps{grid-template-columns:1fr}}
.vl-vault{border:1px solid rgba(157,255,179,.45);border-radius:18px;padding:18px 20px 6px;margin-top:18px;background:rgba(157,255,179,.03)}

/* ---------- Streamlit widgets, restyled ---------- */
/* buttons: yellow glowing pill (primary), outlined pill (secondary) */
.stButton>button,.stDownloadButton>button,[data-testid^="stBaseButton-primary"],[data-testid^="stBaseButton-secondary"]{
   border-radius:99px!important;font-family:var(--sans)!important;font-weight:600!important;font-size:15.5px!important;
   padding:9px 22px!important;transition:transform .2s var(--ease),box-shadow .2s var(--ease)!important}
[data-testid^="stBaseButton-primary"]{background:var(--yel)!important;border:0!important;color:#0b0f0e!important;box-shadow:0 0 22px rgba(255,225,104,.4)!important}
[data-testid^="stBaseButton-primary"] p{color:#0b0f0e!important;font-weight:600!important;font-size:16px!important}
[data-testid^="stBaseButton-primary"]:hover{transform:scale(1.04)}
[data-testid^="stBaseButton-primary"]:disabled{opacity:.4;box-shadow:none!important}
[data-testid^="stBaseButton-secondary"]{background:transparent!important;border:1px solid rgba(244,241,230,.3)!important;color:var(--chalk)!important}
[data-testid^="stBaseButton-secondary"]:hover{border-color:var(--yel)!important;color:var(--yel)!important}
[data-testid^="stBaseButton-secondary"] p{font-size:14.5px!important}

/* navigation (segmented control) and idea chips (pills) */
[role="radiogroup"]{flex-wrap:wrap;row-gap:8px}
button[data-variant="segmented_control"],button[data-variant="pills"]{border-radius:99px!important;border:1px solid var(--line)!important;
   background:rgba(9,13,12,.55)!important;padding:9px 16px!important;min-height:0!important;height:auto!important;color:var(--chalk)!important;
   margin:0 8px 0 0!important;transition:border-color .2s var(--ease),color .2s var(--ease)}
button[data-variant="segmented_control"] p{font-family:var(--mono)!important;font-size:11px!important;letter-spacing:.16em;text-transform:uppercase;color:inherit!important}
button[data-variant="pills"] p{font-family:var(--sans)!important;font-size:14.5px!important;font-weight:500;color:inherit!important}
button[data-variant="segmented_control"]:hover,button[data-variant="pills"]:hover{border-color:var(--yel)!important;color:var(--yel)!important}
button[data-variant="segmented_control"][data-selected="true"],button[data-variant="segmented_control"][aria-checked="true"]{
   background:var(--yel)!important;border-color:var(--yel)!important;color:#0b0f0e!important;box-shadow:0 0 18px rgba(255,225,104,.45)}
button[data-variant="pills"][data-selected="true"],button[data-variant="pills"][aria-checked="true"],button[data-variant="pills"][aria-pressed="true"]{
   background:var(--cy)!important;border-color:var(--cy)!important;color:#0b0f0e!important;box-shadow:0 0 16px rgba(127,233,255,.45)}

/* text inputs: a single chalk line */
[data-testid="stTextInput"] [data-baseweb="input"],[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextInputRootElement"],[data-testid="stTextArea"] [data-baseweb="textarea"],[data-testid="stTextArea"] [data-baseweb="base-input"]{
   background:transparent!important;border:0!important;border-radius:0!important;box-shadow:none!important}
[data-testid="stTextInputRootElement"],[data-testid="stTextArea"] [data-baseweb="textarea"]{border-bottom:1px solid rgba(244,241,230,.3)!important}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stTextArea"] [data-baseweb="textarea"]:focus-within{
   border-bottom-color:var(--yel)!important;box-shadow:0 1px 0 var(--yel)!important}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{font-family:var(--sans)!important;font-weight:500;font-size:19px!important;
   color:var(--chalk)!important;padding:8px 0!important;background:transparent!important;caret-color:var(--yel)}
[data-testid="stTextInput"] input:disabled{color:var(--dim)!important;-webkit-text-fill-color:var(--dim)!important}

/* recorder and uploader */
[data-testid="stAudioInput"]>div:last-child,[data-testid="stAudioInput"] [data-testid="stAudioInputWaveSurfer"]{border-radius:18px}
[data-testid="stAudioInput"]>div:nth-of-type(1)~div,[data-testid="stAudioInput"] div[class*="AudioInput"]{border-radius:18px!important}
[data-testid="stFileUploaderDropzone"]{background:rgba(244,241,230,.025)!important;border:1px dashed var(--line)!important;border-radius:18px!important}
[data-testid="stExpander"] details{border:1px solid var(--line)!important;border-radius:16px!important;background:rgba(244,241,230,.02)!important}
[data-testid="stExpander"] summary p{font-family:var(--mono)!important;font-size:11px!important;letter-spacing:.16em;text-transform:uppercase;color:var(--dim)!important}
[data-testid="stExpander"] summary:hover p{color:var(--yel)!important}

/* select boxes, sliders, tables, alerts */
[data-baseweb="select"]>div{background:transparent!important;border:1px solid var(--line)!important;border-radius:14px!important}
[data-testid="stSlider"] [role="slider"]{background:var(--yel)!important;box-shadow:0 0 12px rgba(255,225,104,.6)!important}
[data-testid="stSliderThumbValue"]{font-family:var(--mono)!important;color:var(--yel)!important}
[data-testid="stAlert"]{background:rgba(244,241,230,.02)!important;border:1px solid var(--line)!important;border-radius:14px!important}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden}
[data-testid="stImage"] img{border-radius:16px;border:1px solid var(--line)}
[data-testid="stProgress"] [role="progressbar"]>div>div{background:var(--yel)!important}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line)!important;border-radius:18px!important}
[data-testid="stMarkdownContainer"] table{font-size:14.5px;border-collapse:collapse}
[data-testid="stMarkdownContainer"] th{font-family:var(--mono);font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);font-weight:500;border-color:var(--line)!important}
[data-testid="stMarkdownContainer"] td{border-color:var(--line)!important}

/* sidebar: the control panel */
[data-testid="stSidebar"]{background:#0c1110;border-right:1px solid var(--line)}
[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3{font-size:22px;letter-spacing:-.03em}
.vl-side{font-family:var(--mono);font-size:10.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--yel);margin:18px 0 2px;display:block}
</style>
"""

LOCK = '<div class="vl-lock" aria-hidden="true"><span class="sh"></span><span class="bd"><i></i><b></b></span></div>'


def esc(text: object) -> str:
    return html.escape(str(text))


def top_bar(pills: Sequence[tuple]) -> str:
    """Brand on the left, status pills on the right. pills: (text, css class)."""
    chips = "".join(f'<span class="vl-pill {cls}">{esc(text)}</span>' for text, cls in pills)
    return f'<div class="vl-top"><div class="vl-brand">voice<i>.</i>lock</div><div class="vl-pills">{chips}</div></div>'


def heading(kicker: str, title_html: str, lead: str = "", small: bool = False) -> str:
    """Page title (or a smaller section title) with a mono label above it."""
    lead_html = f'<p class="vl-lead">{esc(lead)}</p>' if lead else ""
    return (f'<div class="vl-sec"><span class="mono vl-kicker">{kicker}</span>'
            f'<div class="vl-h{" small" if small else ""}">{title_html}</div>{lead_html}</div>')


def hero(kind: str, kicker: str, state: str, why: str, say: str = "",
         words: Optional[Sequence[str]] = None) -> str:
    """The lock card. kind is "" (waiting), "open" or "denied"."""
    extra = f'<div class="vl-say">{esc(say)}</div>' if say else ""
    if words:
        extra += ('<div class="vl-words"><span class="mono">then say</span>'
                  + "".join(f'<span class="vl-word">{esc(w)}</span>' for w in words) + "</div>")
    return (f'<div class="vl-hero {kind}"><div class="vl-lockwrap"><span class="vl-ring"></span>'
            f'<span class="vl-ring b"></span>{LOCK}</div><div class="vl-hero-text">'
            f'<span class="mono">{kicker}</span><div class="vl-state">{esc(state)}</div>'
            f'<p class="vl-why">{esc(why)}</p>{extra}</div></div>')


def factor(label: str, ok: bool, score: float, threshold: float, verdict_html: str) -> str:
    fill = 100.0 * min(1.0, max(0.0, score))
    tick = 100.0 * min(1.0, max(0.0, threshold))
    return (f'<div class="vl-factor {"pass" if ok else "fail"}"><span class="mono">{label}</span>'
            f'<div class="vl-score"><b>{score:.2f}</b><small>needs {threshold:.2f}</small></div>'
            f'<div class="vl-meter"><i style="width:{fill:.1f}%"></i><u style="left:calc({tick:.1f}% - 1px)"></u></div>'
            f'<div class="vl-verdict">{verdict_html}</div></div>')


def message(kind: str, body_html: str) -> str:
    """kind: err, ok or info."""
    return f'<div class="vl-msg {kind}">{body_html}</div>'


def slots(done: int, total: int) -> str:
    dots = []
    for i in range(total):
        cls = "done" if i < done else ("now" if i == done else "")
        dots.append(f'<span class="vl-slot {cls}">{"✓" if i < done else i + 1}</span>')
    note = "All takes recorded" if done >= total else f"Take {done + 1} of {total} is next"
    return f'<div class="vl-slots">{"".join(dots)}<span class="mono vl-slotnote">{note}</span></div>'


def take_row(number: int, heard: str, seconds: float, agreement: Optional[float]) -> str:
    meta = f"{seconds:.1f} s"
    bad = agreement is not None and agreement < 0.5
    if agreement is not None:
        meta += f" · match {agreement:.2f}" + (" · sounds off" if bad else "")
    return (f'<div class="vl-take"><span class="n">{number:02d} ✓</span>'
            f'<span class="t">“{esc(heard)}”</span><span class="m {"bad" if bad else ""}">{meta}</span></div>')


def steps(items: List[tuple]) -> str:
    """Three small cards. items: (css colour class, label, text)."""
    cards = "".join(f'<div class="vl-step {cls}"><b>{esc(label)}</b><span>{esc(text)}</span></div>'
                    for cls, label, text in items)
    return f'<div class="vl-steps">{cards}</div>'

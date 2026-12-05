import streamlit as st


CRT_CSS = """
<style>
:root {
  --crt-bg: #06100f;
  --crt-panel: rgba(8, 26, 24, 0.94);
  --crt-green: #91e6ce;
  --crt-green-soft: #63af9d;
  --crt-amber: #ffd77a;
  --crt-line: rgba(145, 230, 206, 0.18);
}

html, body, [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(circle at 50% 15%, rgba(49, 104, 94, 0.16), transparent 38%),
    linear-gradient(135deg, #020807 0%, var(--crt-bg) 58%, #020606 100%);
  color: var(--crt-green);
  overflow-x: hidden;
}

[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { display: none; }
[data-testid="stAppViewContainer"] > .main {
  max-width: 1600px;
  margin: 0 auto;
  padding: 1.25rem 2rem 2.5rem;
}

.stApp {
  min-height: 100vh;
  border: 1px solid rgba(145, 230, 206, 0.24);
  border-radius: 22px;
  box-shadow:
    inset 0 0 70px rgba(82, 184, 158, 0.09),
    0 0 40px rgba(0, 0, 0, 0.8);
  transform: perspective(1400px) scale(.995);
  animation: crt-startup 1.1s ease-out both;
}

.stApp::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 999;
  pointer-events: none;
  background: repeating-linear-gradient(
    0deg,
    rgba(0, 0, 0, 0.16) 0,
    rgba(0, 0, 0, 0.16) 1px,
    rgba(145, 230, 206, 0.025) 2px,
    rgba(145, 230, 206, 0.025) 4px
  );
  mix-blend-mode: multiply;
}

.stApp::after {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 998;
  pointer-events: none;
  opacity: .12;
  background-image:
    linear-gradient(rgba(145,230,206,.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(145,230,206,.04) 1px, transparent 1px);
  background-size: 5px 5px;
  animation: crt-noise .18s steps(2) infinite;
}

.ab-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  padding: .35rem .15rem 1rem;
  border-bottom: 1px solid var(--crt-line);
  text-shadow: 0 0 10px rgba(145, 230, 206, .48);
}

.ab-header h1 {
  margin: 0;
  color: var(--crt-amber);
  font-family: "Courier New", monospace;
  letter-spacing: .15em;
  font-size: clamp(1.8rem, 4vw, 3.4rem);
  line-height: 1;
}

.ab-kicker {
  display: block;
  margin-bottom: .45rem;
  color: var(--crt-green-soft);
  font: 700 .72rem "Courier New", monospace;
  letter-spacing: .28em;
}

.ab-status {
  color: var(--crt-green);
  font: 700 .72rem "Courier New", monospace;
  letter-spacing: .08em;
  white-space: nowrap;
}

.status-dot {
  display: inline-block;
  width: .55rem;
  height: .55rem;
  margin-right: .5rem;
  border-radius: 50%;
  background: var(--crt-amber);
  box-shadow: 0 0 12px var(--crt-amber);
  animation: status-pulse 2.2s ease-in-out infinite;
}

.portrait-panel,
.market-panel,
.chat-panel {
  border: 1px solid var(--crt-line);
  background: linear-gradient(145deg, rgba(13, 36, 33, .92), rgba(4, 13, 12, .96));
  box-shadow: inset 0 0 28px rgba(75, 156, 139, .08), 0 12px 38px rgba(0, 0, 0, .28);
  border-radius: 14px;
  overflow: hidden;
}

.portrait-panel {
  position: relative;
  height: 58vh;
  min-height: 430px;
  margin-top: .35rem;
}

.portrait-grid {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(var(--crt-line) 1px, transparent 1px),
    linear-gradient(90deg, var(--crt-line) 1px, transparent 1px);
  background-size: 32px 32px;
  mask-image: linear-gradient(to bottom, black, transparent 92%);
}

.dr-know {
  position: absolute;
  width: 88%;
  height: 92%;
  left: 6%;
  bottom: -2%;
  object-fit: contain;
  filter: sepia(.08) saturate(.85) contrast(1.05) drop-shadow(0 0 18px rgba(145,230,206,.14));
}

.portrait-caption {
  position: absolute;
  left: 1.2rem;
  bottom: 1rem;
  display: flex;
  flex-direction: column;
  padding: .55rem .75rem;
  border-left: 2px solid var(--crt-amber);
  background: rgba(3, 12, 11, .78);
  font-family: "Courier New", monospace;
}

.portrait-caption span {
  color: var(--crt-amber);
  font-size: 1.1rem;
  font-weight: 700;
  letter-spacing: .12em;
}

.portrait-caption small {
  color: var(--crt-green-soft);
  font-size: .62rem;
  letter-spacing: .08em;
}

.market-panel { height: 58vh; min-height: 430px; margin-top: .35rem; padding: 1rem 1.1rem; }
.market-panel h2, .chat-panel h2 {
  margin: 0;
  color: var(--crt-amber);
  font: 700 .78rem "Courier New", monospace;
  letter-spacing: .16em;
}

.market-table {
  width: 100%;
  margin-top: .8rem;
  border-collapse: collapse;
  font-family: "Courier New", monospace;
  font-size: clamp(.72rem, 1.1vw, .92rem);
}

.market-table th {
  color: var(--crt-green-soft);
  font-size: .62rem;
  letter-spacing: .08em;
  border-bottom: 1px solid var(--crt-line);
  padding: .4rem .35rem;
  text-align: right;
}

.market-table th:first-child, .market-table td:first-child { text-align: left; }
.market-table td {
  padding: .55rem .35rem;
  border-bottom: 1px solid rgba(145,230,206,.08);
  text-align: right;
  color: var(--crt-green);
}
.market-up { color: var(--crt-amber) !important; }
.demo-note {
  margin-top: .75rem;
  color: var(--crt-green-soft);
  font: .66rem "Courier New", monospace;
  line-height: 1.5;
}

.chat-panel {
  margin-top: 1rem;
  padding: .9rem 1.1rem 1.1rem;
}

.chat-panel [data-testid="stChatMessage"] {
  background: rgba(3, 13, 12, .58);
  border: 1px solid rgba(145,230,206,.08);
}

[data-testid="stChatInput"] {
  border: 1px solid rgba(145,230,206,.34);
  border-radius: 8px;
  background: rgba(3, 13, 12, .92);
  box-shadow: inset 0 0 16px rgba(145,230,206,.05);
}

[data-testid="stChatInput"] textarea { color: var(--crt-green); caret-color: var(--crt-amber); }
label, .stToggle label { color: var(--crt-green-soft) !important; font-family: "Courier New", monospace; }

@keyframes crt-startup {
  0% { opacity: 0; filter: brightness(4) blur(8px); transform: scaleY(.02) scaleX(.7); }
  35% { opacity: 1; filter: brightness(1.8) blur(2px); transform: scaleY(.02) scaleX(.96); }
  70% { filter: brightness(.8) blur(.3px); transform: scaleY(1) scaleX(.995); }
  100% { opacity: 1; filter: brightness(1); transform: scaleY(1) scaleX(.995); }
}
@keyframes crt-noise {
  0% { transform: translate(0, 0); }
  25% { transform: translate(-1px, 1px); }
  50% { transform: translate(1px, -1px); }
  75% { transform: translate(1px, 1px); }
  100% { transform: translate(0, 0); }
}
@keyframes status-pulse {
  50% { opacity: .42; box-shadow: 0 0 4px var(--crt-amber); }
}

@media (max-width: 900px) {
  [data-testid="stAppViewContainer"] > .main { padding: .75rem; }
  .stApp { border-radius: 10px; }
  .ab-header { align-items: flex-start; }
  .ab-status { display: none; }
  .portrait-panel, .market-panel { height: 42vh; min-height: 310px; }
  [data-testid="stHorizontalBlock"] { flex-direction: column; }
  [data-testid="column"] { width: 100% !important; }
}

@media (prefers-reduced-motion: reduce) {
  .stApp, .stApp::after, .status-dot { animation: none !important; }
}
</style>
"""


def apply_crt_styles(reduced_motion: bool = False) -> None:
    css = CRT_CSS
    if reduced_motion:
        css = css.replace(
            "</style>",
            """
.stApp, .stApp::before, .stApp::after, .status-dot { animation: none !important; }
.stApp::before { opacity: .45; }
.stApp::after { display: none; }
</style>
""",
        )
    st.markdown(css, unsafe_allow_html=True)

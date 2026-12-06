import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, button, input, textarea, h1, h2, h3, h4, p, label, li { font-family: 'Inter', system-ui, sans-serif; }
html { scroll-behavior: smooth; }
.stApp {
  background:
    radial-gradient(900px 520px at 88% -8%, rgba(139,92,246,.18), transparent 60%),
    radial-gradient(820px 520px at 5% 0%, rgba(0,212,255,.12), transparent 60%),
    radial-gradient(rgba(148,163,184,.08) 1px, transparent 1px) 0 0 / 24px 24px,
    #070A14;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1200px; padding-top: 2.2rem; padding-bottom: 3.5rem; }
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0D1326 0%, #090D1A 100%);
  border-right: 1px solid rgba(148,163,184,.12);
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: 18px;
  border-color: rgba(148,163,184,.16) !important;
  background: linear-gradient(160deg, rgba(18,26,52,.72), rgba(10,15,30,.78));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.08), 0 18px 42px rgba(0,0,0,.38);
}
[data-testid="stMetric"] {
  background: linear-gradient(160deg, rgba(20,30,58,.75), rgba(12,18,36,.85));
  border: 1px solid rgba(148,163,184,.15);
  border-radius: 14px;
  padding: 12px 16px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.06), 0 8px 20px rgba(0,0,0,.25);
}
[data-testid="stFileUploaderDropzone"] {
  border-radius: 14px;
  border: 1px dashed rgba(0,212,255,.35);
  background: rgba(13,19,38,.45);
}
.stButton>button, .stDownloadButton>button, .stFormSubmitButton>button {
  border-radius: 10px; min-height: 44px; font-weight: 600;
  border: 1px solid rgba(148,163,184,.2);
  transition: transform .15s, box-shadow .15s, border-color .15s;
}
.stButton>button:hover, .stDownloadButton>button:hover, .stFormSubmitButton>button:hover {
  transform: translateY(-1px);
  border-color: rgba(0,212,255,.45);
  box-shadow: 0 8px 24px rgba(0,212,255,.16);
}
button[kind="primary"], button[kind="primaryFormSubmit"] {
  background: linear-gradient(100deg, #00D4FF, #8B5CF6);
  border: 0 !important; color: #05070F !important;
  box-shadow: 0 4px 18px rgba(0,212,255,.22);
}
.ea-grid { display:grid; gap:16px; grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr)); margin:8px 0 18px; perspective:1000px; }
.ea-card {
  background: linear-gradient(155deg, rgba(20,28,54,.82), rgba(11,16,32,.88));
  border: 1px solid rgba(148,163,184,.16);
  border-radius: 18px;
  padding: 18px 20px;
  backdrop-filter: blur(14px);
  transform-style: preserve-3d;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.08), 0 14px 32px rgba(0,0,0,.35);
  transition: transform .22s cubic-bezier(.2,.8,.2,1), border-color .22s, box-shadow .22s;
  min-width: 0;
}
.ea-card:hover {
  transform: translateY(-4px) rotateX(2deg) rotateY(-1deg);
  border-color: rgba(0,212,255,.5);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.12), 0 22px 48px rgba(0,0,0,.48), 0 0 24px rgba(0,212,255,.14);
}
.ea-card h4 { margin:0 0 6px; font-size:1rem; padding:0; }
.ea-kpis { grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr)); }
.ea-muted { color:#94A3B8; font-size:.9rem; line-height:1.55; }
.ea-value { font-size:1.75rem; font-weight:700; letter-spacing:-.02em; }
.ea-locked { opacity:.55; }
.ea-bar { height:6px; background:#1E2740; border-radius:9px; overflow:hidden; margin-top:10px; }
.ea-bar i { display:block; height:100%; background:linear-gradient(90deg,#00D4FF,#8B5CF6); }
.ea-nav { display:flex; flex-wrap:wrap; gap:8px 22px; align-items:center; }
.ea-nav a { color:#CBD5E1 !important; text-decoration:none; font-size:.92rem; }
.ea-nav a:hover { color:#00D4FF !important; }
.ea-logo { font-weight:800; font-size:1.2rem; margin-right:14px; }
.ea-logo b { color:#00D4FF; }
.ea-hero { font-size:clamp(2.1rem,5vw,3.6rem); font-weight:800; line-height:1.08; letter-spacing:-.035em; margin:30px 0 16px; }
.ea-hero span { background:linear-gradient(100deg,#00D4FF,#8B5CF6); -webkit-background-clip:text; color:transparent; }
.ea-h2 { font-size:1.7rem; font-weight:700; margin:56px 0 4px; letter-spacing:-.02em; }
.ea-chip { display:inline-block; border:1px solid rgba(0,212,255,.3); border-radius:99px; padding:6px 14px; margin:4px 6px 4px 0; font-size:.85rem; }
.ea-visual { width:100%; max-width:460px; display:block; margin:20px auto 0; }
.ea-scan { animation:ea-scan 3.2s ease-in-out infinite alternate; }
.ea-float { animation:ea-float 4s ease-in-out infinite alternate; }
@keyframes ea-scan { from { transform:translateY(0) } to { transform:translateY(190px) } }
@keyframes ea-float { from { transform:translateY(-4px) } to { transform:translateY(6px) } }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }
[data-testid="stCameraInput"] video, [data-testid="stCameraInput"] img {
  width: 100% !important;
  max-height: 55vh;
  object-fit: cover;
  border-radius: 14px;
}
@media (max-width:640px) {
  .block-container { padding-top: 1.25rem; padding-left: 1rem; padding-right: 1rem; }
  .ea-nav { gap: 6px 12px; justify-content: flex-start; }
  .ea-nav a { font-size: .84rem; }
  .ea-logo { width: 100%; margin-bottom: 4px; }
  .ea-hero { margin: 16px 0 12px; font-size: 1.95rem; }
  .ea-h2 { margin: 34px 0 4px; font-size: 1.4rem; }
  .ea-card { padding: 14px 16px; }
  [data-testid="stCameraInput"] video, [data-testid="stCameraInput"] img {
    max-height: 45vh;
  }
}
</style>
"""


# Streamlit does not commit a password field when Tab moves to its own show/hide
# button, so typed passwords can be lost. Taking that button out of the tab order fixes it.
TAB_FIX = """<script>
if (!window.eaTabFix) {
  const fix = () => document.querySelectorAll('[data-testid="stTextInput"] button')
    .forEach(b => b.setAttribute('tabindex', '-1'));
  window.eaTabFix = new MutationObserver(fix);
  window.eaTabFix.observe(document.body, {childList: true, subtree: true});
  fix();
}
</script>"""


def apply():
    st.html(CSS)
    st.html(TAB_FIX, unsafe_allow_javascript=True)

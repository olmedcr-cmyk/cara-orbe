# Genera agente/index.html a partir de cara-tubo.html:
# solo la cara, un botón de hablar (con Border Beam) y un panel de ajustes.
# Uso: python3 herramientas/hacer-agente.py  (desde la carpeta cara-orbe)
import os

src = open('cara-tubo.html').read()

def rep(a, b):
    global src
    assert src.count(a) == 1, (a, src.count(a))
    src = src.replace(a, b)

rep('<title>Cara-orbe · tubo</title>', '<title>Agente</title>')
# Empieza sin cara: al pulsar Hablar las partículas aparecen por la pantalla y se juntan.
rep('<canvas id="c"></canvas>', '<canvas id="c"></canvas>\n<script>window.CARA_INTRO = true;</script>')

# Fuera los controles de prototipo; la voz se maneja desde la interfaz nueva.
rep('  * { box-sizing:border-box; }', '''  * { box-sizing:border-box; }
  .tag, .bar, #tube, #bg, #voice { display:none !important; }
  #ui { position:fixed; left:0; right:0; bottom:max(32px, env(safe-area-inset-bottom)); display:flex; flex-direction:column; align-items:center; gap:14px; }
  .talk { font:500 15px/1 -apple-system,"SF Pro Text",ui-sans-serif,system-ui,sans-serif; letter-spacing:.01em;
    color:#fff; background:#0c0f14; border:1px solid rgba(255,255,255,.12); border-radius:999px; padding:16px 0; width:168px; cursor:pointer; }
  .talk[aria-pressed="true"] { background:#0c0f14; color:#fff; }
  .talk:focus-visible { outline:2px solid #fff; outline-offset:4px; }
  .voz { position:fixed; inset:0; pointer-events:none; }
  .msg { min-height:16px; font:13px/1.3 -apple-system,ui-sans-serif,system-ui,sans-serif; color:rgba(255,255,255,.45); text-align:center; padding:0 16px; }
  .gear { position:fixed; top:max(14px, env(safe-area-inset-top)); right:14px; width:40px; height:40px; border-radius:50%; display:grid; place-items:center;
    background:none; border:0; color:rgba(255,255,255,.45); cursor:pointer; padding:0; }
  .gear:hover, .gear[aria-expanded="true"] { color:#fff; }
  .gear svg { width:20px; height:20px; fill:none; stroke:currentColor; stroke-width:1.6; }
  .panel { position:fixed; top:62px; right:14px; width:min(320px, calc(100vw - 28px)); padding:18px; border-radius:16px;
    background:#0c0f14; border:1px solid rgba(255,255,255,.1); color:#fff; font:13px/1.4 -apple-system,ui-sans-serif,system-ui,sans-serif; }
  .panel label { display:block; color:rgba(255,255,255,.55); margin-bottom:8px; }
  .panel input { width:100%; font:14px/1 ui-monospace,SFMono-Regular,Menlo,monospace; color:#fff; background:#05070a;
    border:1px solid rgba(255,255,255,.14); border-radius:10px; padding:12px; }
  .panel input:focus { outline:none; border-color:rgba(255,255,255,.5); }
  .panel p { margin:10px 0 0; color:rgba(255,255,255,.4); font-size:12px; }''')

rep('''  let id = null; try { id = localStorage.getItem('agentId'); } catch (_) {}
  if (!id || e.shiftKey) { id = (prompt('ID del agente de ElevenLabs (agent_…)', id || '') || '').trim(); if (!id) return;
    try { localStorage.setItem('agentId', id); } catch (_) {} }
  vb.textContent = 'Conectando…'; presenceT = 1; setState('think');''', '''  vb.textContent = 'Conectando…'; presenceT = 1; setState('think');
  // 1) agente configurado en el servidor (clave en variables de entorno); 2) si no, ID público guardado en ajustes
  let auth = null;
  try { const r = await fetch('/api/token', { cache:'no-store' });
    if (r.ok) { const j = await r.json(); if (j.token) auth = { conversationToken: j.token, connectionType: 'webrtc' }; } } catch (_) {}
  if (!auth) { let id = ''; try { id = (localStorage.getItem('agentId') || '').trim(); } catch (_) {}
    if (!id) { hangUp('error: falta el ID del agente'); return; }
    auth = { agentId: id }; }''')
rep('conv = await Conversation.startSession({ agentId: id,', 'conv = await Conversation.startSession({ ...auth,')

rep('</body>', '''<div id="ui-root"></div>
<script type="module">
// Interfaz mínima del agente: botón de hablar con Border Beam y ajustes con el ID del agente.
import React from 'https://esm.sh/react@18.3.1';
import { createRoot } from 'https://esm.sh/react-dom@18.3.1/client?deps=react@18.3.1';
import { BorderBeam } from 'https://esm.sh/border-beam@1.4.1?deps=react@18.3.1,react-dom@18.3.1';
import { VoiceBeam } from 'https://esm.sh/voice-glow@0.5.0?deps=react@18.3.1,react-dom@18.3.1';
// Nivel de tu voz (0–1): el micrófono que ya analiza la conversación; solo cuenta mientras el agente te escucha.
const micLevel = () => (live && state === 'listen') ? Math.min(1, inLv * 1.8) : 0;
const h = React.createElement, { useState, useEffect } = React;
const vb = document.getElementById('voice'), lbl = document.getElementById('lbl');
const read = () => { try { return localStorage.getItem('agentId') || ''; } catch (_) { return ''; } };
const save = v => { try { v ? localStorage.setItem('agentId', v) : localStorage.removeItem('agentId'); } catch (_) {} };

function App() {
  const [label, setLabel] = useState(vb.textContent);
  const [msg, setMsg] = useState('');
  const [open, setOpen] = useState(false);
  const [id, setId] = useState(read());
  useEffect(() => { // sigue el estado de la llamada que gestiona la cara
    const mo = new MutationObserver(() => { setLabel(vb.textContent);
      const m = lbl.textContent.startsWith('error') ? lbl.textContent.replace(/^error:\\s*/, '') : '';
      setMsg(m); if (m.includes('ID del agente')) setOpen(true); });
    mo.observe(vb, { childList:true, characterData:true, subtree:true });
    mo.observe(lbl, { childList:true, characterData:true, subtree:true });
    return () => mo.disconnect();
  }, []);
  const live = label === 'Colgar', busy = label === 'Conectando…';
  const talk = () => { setMsg(''); vb.click(); };
  const text = live ? 'Terminar' : busy ? 'Conectando…' : 'Hablar';
  return h(React.Fragment, null,
    h('div', { className:'voz' }, h(VoiceBeam, { type:'mobile', level:micLevel, colorVariant:'mono', theme:'dark', active:live, strength:0.5, style:{ width:'100%', height:'100%' } }, h('div', { style:{ width:'100%', height:'100%' } }))),
    h('button', { className:'gear', 'aria-label':'Ajustes', 'aria-expanded':open, onClick:() => setOpen(!open) },
      h('svg', { viewBox:'0 0 24 24', dangerouslySetInnerHTML:{ __html:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>' } })),
    open && h('div', { className:'panel' },
      h('label', { htmlFor:'aid' }, 'ID del agente de ElevenLabs'),
      h('input', { id:'aid', value:id, placeholder:'agent_…', spellCheck:false, autoComplete:'off',
        onChange:e => { setId(e.target.value); save(e.target.value.trim()); },
        onKeyDown:e => { if (e.key === 'Enter') setOpen(false); } }),
      h('p', null, 'Opcional si el agente está configurado en el servidor. Se guarda en este navegador.')),
    h('div', { id:'ui' },
      h(BorderBeam, { size:'md', colorVariant:'mono', theme:'dark', active:live || busy, strength:live ? 0.9 : 0.5 },
        h('button', { className:'talk', onClick:talk, disabled:busy, 'aria-pressed':live }, text)),
      h('div', { className:'msg', role:'status' }, msg)));
}
createRoot(document.getElementById('ui-root')).render(h(App));
setTube(false);
</script>
</body>''')

open('agente-sitio/public/index.html', 'w').write(src)
print('agente-sitio/public/index.html', len(src))

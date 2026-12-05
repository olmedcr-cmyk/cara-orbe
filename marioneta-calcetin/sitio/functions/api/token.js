// Pide a ElevenLabs un token de conversación de un solo uso para el agente configurado.
// La clave de API se queda en el servidor (variables de entorno de Cloudflare), nunca llega al navegador.
// Variables: ELEVENLABS_API_KEY (secreta) y ELEVENLABS_AGENT_ID.
export async function onRequestGet({ env }) {
  const key = env.ELEVENLABS_API_KEY, agent = env.ELEVENLABS_AGENT_ID;
  if (!key || !agent) return Response.json({ error: 'sin_configurar' }, { status: 404 });
  const r = await fetch('https://api.elevenlabs.io/v1/convai/conversation/token?agent_id=' + encodeURIComponent(agent),
    { headers: { 'xi-api-key': key } });
  if (!r.ok) return Response.json({ error: 'elevenlabs', status: r.status }, { status: 502 });
  const { token } = await r.json();
  return Response.json({ token }, { headers: { 'cache-control': 'no-store' } });
}

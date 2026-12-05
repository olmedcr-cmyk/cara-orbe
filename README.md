# Cara-orbe

Un rostro hecho de partículas que escucha, piensa y habla, conectado a un agente de voz de ElevenLabs (Zordon).

## Qué hay aquí

| Carpeta / archivo | Qué es |
|---|---|
| `cara-tubo.html` | La cara completa: estados (reposo, escucha, piensa, habla), tubo opcional, fondo negro/blanco y conexión de voz. Es la fuente de todo lo demás. |
| `cara-orbe.html` | Primera versión, tinta sobre blanco. |
| `interfaz-duo.html` | Mockup de la interfaz de llamada en un iPhone Duo (cerrado y abierto). |
| `agente-sitio/` | Página mínima del agente: la cara, el botón **Hablar** (Border Beam), la onda de voz (Voice Glow) y una función de servidor que pide el token a ElevenLabs. |
| `publicar/` | Lo que se despliega como mockup (`interfaz-duo.html` como `index.html`). |
| `herramientas/` | Scripts: generar la página del agente, crear el agente Zordon y actualizar su personalidad. |
| `pantallazos/`, `muestras/` | Capturas para mockups y una muestra de la voz. |
| `marioneta-calcetin/` | Otro experimento de personaje (marioneta 3D). |

## Agente (Cloudflare Pages)

La clave de ElevenLabs nunca llega al navegador: `agente-sitio/functions/api/token.js` la lee de las variables de entorno y devuelve un token de un solo uso.

1. Copia `agente-sitio/.dev.vars.example` como `agente-sitio/.dev.vars` y rellena `ELEVENLABS_API_KEY` y `ELEVENLABS_AGENT_ID` (no se sube a git).
2. Regenera la página tras cambiar la cara: `python3 herramientas/hacer-agente.py`
3. Despliega:

```bash
cd agente-sitio && wrangler pages deploy --project-name=cara-agente --branch=main
```

En Cloudflare, guarda las dos variables como secretos del proyecto (`wrangler pages secret put ELEVENLABS_API_KEY --project-name=cara-agente`, y lo mismo con `ELEVENLABS_AGENT_ID`).

## Créditos

- Geometría del rostro: malla canónica de MediaPipe Face Mesh (Google), licencia Apache 2.0.
- [Border Beam](https://libraries.dev/beam) y [Voice Glow](https://libraries.dev/voice), de Libraries.dev (MIT).
- Voz y conversación: [ElevenLabs Agents](https://elevenlabs.io).

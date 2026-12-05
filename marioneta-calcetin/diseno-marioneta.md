# Marioneta calcetín para agente de IA — diseño

## Para qué
Avatar de un agente de IA que se mueve en vivo en web/app. Debe recordar a una mano dentro de un calcetín.

## Objetivos
- Personaje propio, mezcla de las 3 referencias (no copia de ninguna).
- Archivo `.glb` ligero y listo para three.js, más el `.blend` editable.
- Movimiento controlable por código: boca al ritmo de la voz, cabeza, ojos.

## No objetivos (por ahora)
- Integración con el agente (voz, web). Solo el personaje y una página de prueba.
- Renders de cine con pelo real (queda abierto: el mismo `.blend` sirve después).

## Lo que haría fracasar el resultado
- Que parezca un tubo rígido con bisagra en vez de una mano.
- Que pese demasiado o necesite pelo de partículas para verse bien.

## Enfoques considerados
1. **Tiempo real con huesos → `.glb`** (elegido por el usuario: "en vivo").
2. Clips pre-renderizados: mejor imagen, pero la boca no sigue la voz.
3. Híbrido: se deja abierto, el `.blend` lo permite.

## Diseño (decisiones mías, corregibles)
- **Forma**: tubo de calcetín que sale desde abajo, cabeza algo más ancha, boca partida en horizontal: 4 dedos arriba, pulgar abajo. Interior de boca oscuro con lengua.
- **Color**: azul petróleo con puño y puntera en naranja cálido. Tejido de punto imitado con textura y relieve (normal map), sin pelo.
- **Ojos**: dos esferas blancas saltonas pegadas arriba, pupilas negras pequeñas, ligeramente desiguales para dar carácter.
- **Accesorio**: gorro de lana verde ladeado (objeto aparte, se puede quitar).
- **Esqueleto**: `antebrazo` → `muñeca` → `cabeza` → `mandíbula_sup` + `mandíbula_inf`; `ojo_izq`, `ojo_der`.
- **Shape keys**: parpadeo, apretar (squash), sorpresa.
- **Animaciones incluidas en el `.glb`**: reposo (respiración), hablar (bucle), asentir, negar, pensar (ladeo), saludo.
- **Presupuesto**: < 20k triángulos, texturas 1024 px, `.glb` < 3 MB.

## Entregables
- `marioneta.blend`, `marioneta.glb`
- `build_marioneta.py` (script de Blender reproducible)
- `preview.png` (render) y `visor.html` (prueba en three.js con deslizador de boca)

## Verificación
- Render en varias poses revisado a ojo.
- El `.glb` carga en el visor y las animaciones y la boca responden.

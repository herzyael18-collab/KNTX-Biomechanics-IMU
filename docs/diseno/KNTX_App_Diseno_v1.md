# KNTX — App del deportista · Memoria de diseño v1 (06.12.2026)

> Fuente viva de los bocetos: lienzo "KNTX — 3 direcciones visuales"
> https://claude.ai/code/artifact/ba9e97ef-3fb5-47cb-bf93-a419efbafa4c
> Todos los números de los bocetos son DE EJEMPLO (las grabaciones de docs/evidencias son de banco, sin carrera).

## 1. Decisiones cerradas
- **Dirección visual: B · Laboratorio editorial** (Braun / Nike Lab). Papel #F1EFEA, tinta #111111, **paleta Petróleo** (6-dic-2026, reemplaza al naranja por parecerse a Strava #FC4C02): marca petróleo #0F4C5C (texto/hover oscuro #0A3742), trazo en papel #5E9C9A, trazo sobre foto/oscuro #8FD0C8, niebla #CFE1DC. La marca es fría; lo cálido es SOLO para avisos de salud.
  Tipografías: Barlow Condensed (números/títulos), IBM Plex Sans (texto), IBM Plex Mono (etiquetas/datos).
- **Arquitectura: Tauri 2** + React + Three.js. Un solo código para Windows, Android e iOS.
  - Windows: serial COM4 @ 921600 (tauri-plugin-serialplugin), abrir con DTR=False, RTS=False + pulso RTS (CH343).
  - Móvil: BLE al Gateway (ya anuncia `KNTX_Gateway_S3`, servicio 12345678-…def0, característica notify …def1). Ritmo cardiaco por HealthKit (AirPods Pro 3 / Apple Watch) o perfil BLE Heart Rate estándar (bandas/relojes). GPS del teléfono para distancia/ritmo en exterior.
  - Portar los cálculos de `kntx_biomechanics_analysis.py` (Grood & Suntay, foot-strike >3 g, ciclo 101 pts) a un núcleo TypeScript compartido.
  - Exportar video MP4 (para el clip mapa↔trazo) desde la animación.
- **Lema: "La nueva forma de moverte."** (variante de lanzamiento: "La nueva forma de correr"). Pensado para crecer a bici, fútbol, básquet y más sensores (otra pierna, brazos).
- **Nombres:** "Trazo" (antes "huella") · "Impulso" (= kudos) · "Moments" (clips verticales; NO "reels").
- El trazo = **camino que dibuja el pie (tobillo) en cada zancada** vs. la cadera. Todas las plantillas usan esa forma.
- Al compartir: **ritmo (min/km) + distancia + tiempo** primero; cadencia solo como historia de progreso.
- **Nunca** etiquetar al deportista ("fresco/cansado"): solo "km 1", "km 6".

## 2. Estructura de la app
**Deportista (resultados, no ángulos)**
1. Hoy · estado de sensores + Empezar.
2. En vivo · distancia/ritmo/tiempo, pierna animada, cadencia vs. meta, "últimos 16 pasos" (cuadros negro=suave / petróleo=fuerte), consejo por voz con foco externo («Pisa en silencio»), metrónomo. Botones Pausar / Marcar dolor / Finalizar. NO mostrar g ni ángulos.
3. Finalizar → confirmar → **revelado**: la pierna corre al centro, un punto petróleo en el tobillo dibuja el trazo (primeras 2 zancadas lentas, luego time-lapse), la pierna frena y se desvanece, el trazo sube y entra el resumen en cascada (km/pasos/técnica cuentan desde 0). Vibración al confirmar y al terminar; sonido opcional; destello si hay récord; saltable desde la 2.ª vez (~14 s).
4. Informe · fila Strava (distancia, tiempo, ritmo, pasos, cadencia, Compartir) · técnica /100 · pierna animada con "Ver contacto" · "De cada 20 pasos" (suaves / pie bajo tu cuerpo / tronco firme) · "Cuándo se rompió" · "Para la próxima" (1 instrucción, p. ej. cadencia +5 %).
5. Progreso.
**Social** — Perfil (aro petróleo, disciplinas como chips bajo el nombre, sesiones/km/técnica/seguidores, "Así ha cambiado mi trazo", pestañas Sesiones/Moments/Progreso, feed propio) · Inicio (Moments arriba, reto de grupo cooperativo, feed cronológico "Siguiendo" + "Cerca") · Moments (vertical, trazo dibujándose desde el pie, Impulso / comentar / **VS. comparar trazos** / enviar). Tarjeta de sesión: ruta + trazo + fotos, Impulso, Comentar, Comparar, Compartir. Navegación: Inicio · Moments · botón petróleo Correr · Progreso · Perfil.
**Compartir** — orden: Estándar (sticker transparente: ruta GPS | trazo + distancia/ritmo/tiempo, sin círculo) → Video mapa↔trazo (9:16) → Trazo (póster) → Cronofoto (8 instantes) → Progreso ("11 → 17 pasos suaves") → Clip km 1 vs km 6 → Sello circular (modo alterno). Versión blanca (fotos oscuras) y tinta (claras).
**Salud** (ver §4) · **Técnico** oculto en Ajustes → Laboratorio (COM, Hz, cola FreeRTOS, eje X/Y/Z, CSV crudo, replay).

## 3. Vista de quien recibe tu salud (antes "fisio")
Lo que reportó (dolor 0–10, zona, cuándo, tenis, lesiones previas, patrón repetido) · "Qué cambió antes del dolor": 3 cuadros (contacto, apoyo medio, despegue) pierna habitual en contorno vs. min 24–27 + hallazgos en frases con semáforo y momento · Carga 4 semanas con alertas · curvas y tabla detrás de un clic · PDF. Fundamento: los clínicos evalúan sobre todo por observación visual; las gráficas de marcha son lentas de interpretar; reporte con avatar + lenguaje estándar (cuánto/tipo/cuándo); eventos de Souza (UCSF).

## 4. Salud: compartir y motor de reglas
**Compartir (sin cuentas de fisio, sin verificación):** (1) PDF por WhatsApp/correo; (2) código de un solo uso, vence en 24 h, y **el deportista aprueba** cada solicitud (Sí 30 días / No). Nombre lo pone el deportista. Acceso caduca, registro de quién vio y cuándo, "Quitar". Permisos: dolor, carga, técnica ON; datos crudos y mapas OFF. Notas del profesional se aplican solo si el deportista toca "Aplicar a mi plan". Ley mexicana LFPDPPP 2025: salud = dato sensible → consentimiento expreso y por escrito/autenticado.
**Niveles (KNTX observa y avisa, nunca diagnostica):**
- 🟡 Atención (sin dolor): km semanales +30 % (Nielsen 2014; cohorte 1 año: >60 % de lesionados subió >30 % en las 4 semanas previas) · sesión >10 % más larga que la más larga de 30 días (estudio prospectivo 2025, Bertelsen/Nielsen) · cambio de técnica = solo informativo (Lopes 2023, asociación débil). Acción: sugerir ajuste.
- 🟠 Dolor vigilado: modelo de monitoreo del dolor (Thomeé; Silbernagel 2007 AJSM): ≤5/10, debe quitarse para la mañana siguiente y no subir semana a semana. Acción: guardar episodio + chequeo matutino.
- 🔴 Consulta: >5/10, sigue al despertar o sube semana a semana · definición de lesión por consenso (Yamato 2015): limita/detiene ≥7 días o 3 sesiones seguidas · señales de lesión ósea (AAFP 2011/2024; Clin Sports Med 2012): dolor en un punto del hueso, al caminar/reposo, tras subir carga. Acción: pausar plan + compartir expediente; si no puede apoyar el pie → atención médica ese día.
- **No usamos:** regla del 10 % semanal, ACWR, técnica sola para escalar, ni pedir "hop test".
- Chequeo matutino: dolor en reposo 0–10, ¿duele al caminar/escaleras?, ¿en un solo punto?, ¿más que la semana pasada?
- **Pendiente:** revisión de las reglas por un fisio/médico del deporte; medir avisos útiles vs. falsas alarmas en PC5. Si algún día se vende con fines diagnósticos → COFEPRIS (software como dispositivo médico).

## 5. Validación pendiente (PC5)
- Comprensión del trazo: prueba de 5 s + "¿qué representa?" con 8–10 corredores (meta ≥7/10) junto al SUS.
- Precisión rodilla al contacto vs. Kinovea (las IMU fallan más en rodilla/tibia al contacto que en cadera/pelvis).
- Umbral "pisada fuerte": relativo a la línea base de cada corredor (p. ej. ≥70 % del pico basal), no fijo.

## 6. Siguientes pasos
1. Primer hito en Windows (Tauri): conexión COM4, modo Replay con CSV, informe estilo B con pierna animada.
2. Después: BLE + app móvil.

## Sistema de color v2 · Petróleo (6-dic-2026)
- Motivo: #FF4F00 era casi el naranja de Strava y chocaba con los avisos de salud (naranja = marca y = dolor a la vez).
- Marca (fría): papel #F1EFEA · tinta #111111 · petróleo #0F4C5C · petróleo oscuro #0A3742 · trazo #5E9C9A · trazo sobre foto #8FD0C8 · niebla #CFE1DC. Colores tipo pigmento (baja saturación), no RGB brillante.
- Avisos (cálidos, exclusivos de salud; cada uno con forma + palabra, WCAG 1.4.1):
  - Nivel 1 Atención · ocre #A87A12 · círculo hueco
  - Nivel 2 Dolor vigilado · arcilla #C4561E · triángulo
  - Nivel 3 Consulta · rojo sangre #A3241B · cuadrado
- Base de la decisión: Labrecque & Milne 2012 (tono, saturación y valor moldean la personalidad de marca); Bottomley & Doyle (colores funcionales para productos funcionales); Elliot & Maier, color en contexto (rojo en contextos de logro → evitación); referentes Whoop/Oura (base monocroma + un acento, estados reservados). Validar con corredores reales.
- Aplicado a todos los artboards B y componentes (Pierna, Sticker, Insignia, SesionCard). Direcciones A, C y Main sin cambios (históricas).

# KNTX · App móvil (iPhone) — Documentación para el reporte

> Fuente: sesión de desarrollo de Yael con Claude (8 dic 2026). Estado: **app funcionando en iPhone real** (probada por Yael: conexión BLE, carrera con GPS, revelación del trazo, compartir, básquet, perfil). Documento para que Gemini lo use al redactar el reporte de Proyectos 7. Lo marcado como «pendiente» NO está terminado.
>
> - Código fuente de la app: `C:\KNTX\KNTX` (Package.swift, xtool.yml, Info.plist, `Sources\KNTX\*.swift`, `Resources\AppIcon.png`).
> - Ícono: `docs\evidencias\app-iphone\AppIcon.png` (esta misma carpeta del repo).
> - Copia en la memoria de Jarvis: proyecto `proyectos-7`, archivo `kntx-app-reporte.md`.

## 1. Qué es
KNTX es un sistema de biomecánica de carrera con sensores IMU en la pierna derecha y una app de iPhone que traduce los datos en **resultados entendibles** (pisada suave/fuerte, cadencia, técnica 0–100, trazo del tobillo). Principio de diseño: **el atleta ve resultados, nunca ángulos**; los datos técnicos (Hz, paquetes, g, ángulos) solo existen en una pantalla oculta de Laboratorio para pruebas.

## 2. Hardware (resumen)
- Gateway ESP32-S3 con IMU BMI160 lumbar; tibia BNO085 (parte baja de la espinilla); fémur BMI160 (muslo); pie BMI160 (sobre las agujetas). Todo en pierna derecha.
- Enlace gateway → iPhone por **Bluetooth LE** (servicio propio, notificaciones ~33 Hz). Comandos de 1 byte: `c` calibrar, `f` funcional 3D, `t` tara, `0` reiniciar pasos.
- Limitación conocida: el BNO085 satura en **8 g**; los impactos de carrera (6–8 g) pueden recortarse. Se decidió vivir con ello y documentarlo.

## 3. Cómo se construyó (herramientas)
- SwiftUI, iOS 17+, Swift 6 (concurrencia estricta). ~30 archivos Swift.
- Compilación en **Windows + WSL (Ubuntu 24.04) con xtool** (sin Mac); instalación con **Sideloadly** y Apple ID gratuito (la app caduca a los 7 días y se reinstala).
- Flujo de trabajo: Claude escribe el código directamente en `C:\KNTX\KNTX`; Yael compila, instala y prueba; los errores de compilación (build.log) se corrigen en ciclo.
- Identidad visual: dirección «laboratorio editorial», paleta **Petróleo** (#0F4C5C), papel #F1EFEA, tinta #111111; tipografías Barlow Condensed (cifras) e IBM Plex Mono (etiquetas). Colores cálidos **solo** para avisos de salud, siempre con forma + palabra (accesible a daltonismo).

## 4. Pantallas (cómo se ve y qué hace)
1. **Arranque animado**: fondo petróleo; el trazo de una zancada se dibuja solo, cae el punto de contacto (con vibración) y aparece «KNTX · La nueva forma de moverte».
2. **Ícono**: lazo del tobillo de una zancada en verde agua sobre petróleo; punto blanco = contacto con el suelo; línea de suelo.
3. **Barra inferior**: Inicio · Moments · ▶ (empezar) · Progreso · Perfil. Arriba del ▶, un chip para elegir modo (**Correr / Básquet**) que se recuerda.
4. **Inicio**:
   - Tarjetas de salud (check-in de la mañana, avisos).
   - Carrusel deslizable: (1) sensores 4/4 + batería, (2) km de la semana vs meta, (3) estado del cuerpo.
   - Sesiones **agrupadas por día** con barra gruesa y encabezado («HOY · 8 DIC · 2 SESIONES · 7.4 KM»); cada tarjeta con miniatura del trazo; «Ver todo el historial».
5. **Flujo de inicio de actividad**: Sensores (exige 4/4, botón Reintentar conexión) → «Párate derecho y quieto» (calibración automática 3.8 s) → «¡EMPIEZA!» → en vivo.
6. **En vivo (correr)**: distancia/ritmo/tiempo, pierna animada en tiempo real, cadencia, últimas 16 pisadas (suave/fuerte), tarjeta del coach («Pisa en silencio», «Pasos más cortos», «Así, ligero»), mapa de la ruta expandible estilo Strava, botones VOZ y METRÓNOMO independientes, pausar, marcar dolor, terminar.
7. **Pantalla bloqueada**: aviso fijo que se actualiza cada 5 s (tiempo, km, ritmo, cadencia, pisadas suaves). Sigue grabando con la app en segundo plano (GPS + Bluetooth + audio en background, respaldo cada 10 s; si iOS cierra la app, la sesión se recupera).
8. **Revelación del trazo** (al terminar): «Así corriste hoy» → el pie dibuja cada zancada → «Este es tu trazo de hoy» → resumen en cascada.
9. **Detalle de sesión**: mapa, cifras, trazo con todas las zancadas, técnica por partes (barras), retas (básquet), canción destacada, dolores; acciones Compartir, Ver la revelación otra vez, Borrar.
10. **Compartir** (8 plantillas): Ruta + trazo, Trazo, Ruta, Insignia, 8 instantes, Inicio vs final, Tu canción (Apple Music), Video (la ruta se transforma en trazo; MP4 1080×1920, 5 s). Stickers PNG transparentes para pegar sobre fotos; también historia de básquet y «Tu mes en KNTX».
11. **Progreso**: filtro Correr/Básquet; esta semana vs la pasada; km por semana con meta; técnica, pisadas suaves, cadencia vs meta; semanas en franjas alternas para distinguirlas. Básquet: salto máximo, altura media, cansancio por reta.
12. **Perfil**: datos (nombre, foto, pierna, estatura, peso), metas (km/semana, cadencia automática o manual), récords, galería de trazos, historial, compartir mi mes, mis sensores (estado, batería, recalibrar, guía de colocación), ajustes del coach, avisos/check-in, PDF para fisio, historial de molestias, respaldo/restauración y exportar CSV, Laboratorio.
13. **Modo Básquet**: teléfono en el poste a media cancha; solo graba; informe final con saltos, altura (por tiempo de vuelo), carga e impactos, y cansancio por reta (nueva reta tras 90 s sin actividad o con botón).
14. **Salud**: check-in de la mañana, motor de reglas con 3 niveles, PDF de 2 páginas para fisio/médico.

## 5. Algoritmos y su respaldo
- **Pisada fuerte**: pico tibial ≥ 7.8 g corriendo / ≥ 3.0 g caminando. Referencias: impacto tibial al correr 6–8 g; alto > 8 g (Crowell & Davis 2011); Milner 2006 (7.7 vs 5.8 g en corredores con fractura por estrés).
- **Cadencia**: cada incremento de pasos = 1 zancada derecha = 2 pasos; cadencia = 120 / tiempo de zancada. Meta = cadencia habitual + 5 % (160–185); subir 5–10 % reduce carga en rodilla y cadera (Heiderscheit 2011).
- **Técnica 0–100**: impacto 35 (% pisadas suaves), rodilla al aterrizar 25 (rango completo 12–30°; referencia ~17.8 ± 4°, Heiderscheit 2011), cadencia 25, constancia 15. Solo zancadas corriendo, mínimo 30; la constancia se evalúa solo con ≥ 300 zancadas y ritmo estable (para no confundir caminar→correr con fatiga). Da un consejo sobre la parte más débil.
- **Trazo**: trayectoria del tobillo respecto a la cadera por cinemática directa (cadera, rodilla), 40 puntos por ciclo; trazo medio + zancadas del último tercio en otro color.
- **Salto (básquet)**: tiempo de vuelo (pico tibial < 0.9 g), altura h = g·t²/8, vuelo válido 0.16–1.0 s. Cansancio = cambio de altura media entre primera y última reta (< −8 % se reporta).
- **Reglas de salud** (KNTX observa, no diagnostica): Nivel 1 Atención (km semanales +30 %, Nielsen 2014; o carrera > 10 % más larga que el máximo de 30 días); Nivel 2 Dolor vigilado (dolor 1–5); Nivel 3 Consulta (dolor > 5, al despertar, en un punto, en aumento o 3 sesiones seguidas).
- **Momento musical (Apple Music)**: detecta la canción (≥ 60 s) en la que más superaste tu promedio (≥ 3 %): más rápida, más suave, cadencia en meta o mejor cierre; frase + galardón + canción para el sticker de música de Instagram.

## 6. Evidencias disponibles
- Pruebas en el iPhone real de Yael: fase 1 (lectura de sensores y pierna animada) con video; fase 2 completa funcionando (8 dic 2026).
- Cada sesión guarda un **CSV crudo** (Archivos › En mi iPhone › KNTX) con todos los paquetes y eventos: sirve como evidencia cuantitativa y para ajustar algoritmos.
- PDF de expediente para fisio generado por la app.
- Ícono de la app: `docs\evidencias\app-iphone\AppIcon.png`.
- Capturas de pantalla: **pendiente que Yael las tome** y las guarde en `docs\evidencias\app-iphone\` (lista sugerida: arranque, Inicio con carrusel, en vivo, pantalla bloqueada, revelación, detalle, 2–3 plantillas de compartir, Progreso, Perfil, básquet).

## 7. Problemas resueltos durante el desarrollo (para la sección de retos)
- Sin Mac: se compiló con xtool en WSL; la instalación directa fallaba (timeout) → Sideloadly.
- Concurrencia estricta de Swift 6 (errores de aislamiento) → patrones `@MainActor`, `nonisolated`.
- Conexión BLE colgada tras reinstalar → temporizadores de 8–12 s que reintentan y botón Reintentar.
- Falsos consejos al caminar, umbral de impacto incorrecto (3 g para correr), falsa fatiga al pasar de caminar a correr, saltos sin flexión no detectados → corregidos con base en evidencia y pruebas.
- Pérdida de datos al bloquear el teléfono → modos en segundo plano + respaldo + recuperación.

## 7b. Agregado el 8 dic 2026 (tarde)
- Calibración con verificación: revisa 2 s que estés quieto (rango de rodilla/cadera < 6°, impacto < 1.8 g) y que la pierna quede en 0° (±8°); si no, la repite sola hasta 3 veces.
- Moments: línea de tiempo con récords, canción ganadora, cambios de trazo (> 8 % respecto al promedio de las últimas 3 carreras), rachas semanales y kilómetros acumulados; cada momento se puede compartir.
- Récords al terminar: aviso «Nuevo récord» en la revelación y plantilla «Récord» para compartir.
- Modo oscuro (claro, oscuro, como el iPhone, u oscuro de 7 pm a 7 am); las imágenes para compartir siempre salen con colores de marca.
- Actividad en vivo (pantalla bloqueada y Dynamic Island) como extensión WidgetKit; si iOS no la permite, queda el aviso por notificación.

## 8. Pendiente / limitaciones
- Batería de sensores: descartada por ahora (requiere modificar el hardware).
- Ajustar la detección de saltos con el CSV de una reta real.
- Moments y parte social; código de acceso para fisio (requieren servidor).
- Saturación del BNO085 a 8 g.

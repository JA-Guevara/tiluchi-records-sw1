export const SECCIONES = [
  {
    titulo: "Primeros pasos",
    ruta: "/proyectos",
    pasos: [
      "Abre Proyectos y pulsa Nuevo proyecto.",
      "Escribe un título y una descripción.",
      "Importa audio, vídeo o imágenes desde Archivos.",
      "Elige el estudio de producción y sigue el progreso en Procesos.",
    ],
  },
  {
    titulo: "Karaoke y grabación",
    pasos: [
      "Selecciona un audio original y la calidad deseada.",
      "Genera el karaoke; activa la revisión de letra para corregir los tiempos.",
      "Aprueba la letra, o exporta los subtítulos en LRC, SRT o ASS.",
      "Graba una toma con micrófono y opcionalmente cámara; escucha y guárdala.",
      "Combina el instrumental y la toma desde Mezcla final. Usa audífonos para evitar eco.",
    ],
  },
  {
    titulo: "Reemplazo facial",
    pasos: [
      "Importa un vídeo y fotos autorizados.",
      "Lee y registra el consentimiento oficial del proyecto.",
      "Analiza los rostros y selecciona el segundo y posición de destino.",
      "Genera la vista previa antes del resultado completo.",
      "Revoca el consentimiento si retiras la autorización: se eliminan los activos asociados.",
    ],
  },
  {
    titulo: "Videoclip",
    pasos: [
      "Importa el audio y solicita un análisis musical.",
      "Describe la idea visual, estilo, formato y movimiento.",
      "Revisa las escenas: edita textos, tiempos o imágenes propias.",
      "Regenera imágenes que quieras cambiar y aprueba para continuar.",
      "Consulta el vídeo terminado en Archivos.",
    ],
  },
  {
    titulo: "Asistente creativo",
    ruta: "/asistente",
    pasos: [
      "Selecciona un proyecto para consultar su contexto o conversa de forma general.",
      "Solicita ideas de guion o textos de publicación.",
      "Usa el historial para continuar y revisa qué proveedor elaboró la respuesta.",
    ],
  },
  {
    titulo: "Solución de problemas",
    pasos: [
      "Si la IA está ocupada, revisa el estado de la cola.",
      "Si no puedes grabar, comprueba permisos de micrófono/cámara.",
      "Si un proceso falla, consulta su mensaje y reintenta cuando la causa esté resuelta.",
      "Si tu sesión caduca, vuelve a ingresar.",
    ],
  },
] as const;

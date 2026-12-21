"""Pruebas de integración: estudio_karaoke, reemplazo_facial y produccion_videoclip."""

from __future__ import annotations

from tests.conftest import registrar_y_autenticar, subir_activo_completo
from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.worker import ejecutar_ciclo_unico


def test_karaoke_completo_fallback_roformer_revision_letra_subtitulos_y_mezcla(
    fabrica_entorno,
) -> None:
    ent = fabrica_entorno(fallar_roformer=True)
    c = ent.client
    headers, _ = registrar_y_autenticar(c, correo="karaoke@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Karaoke Studio"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="hit.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(3.0),
        duracion_segundos=3.0,
    )

    # Planificar karaoke con pausa WAITING_USER (RF-29), traducción (RF-35) y voz guía (RF-32)
    resp = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke",
        headers=headers,
        json={
            "audio_activo_id": audio["id"],
            "calidad_separacion": "alta",
            "pausar_revision_letra": True,
            "volumen_voz_guia": 0.25,
            "estilo": {
                "fuente": "Inter",
                "mostrar_traduccion": True,
                "cuenta_regresiva": True,
            },
        },
    )
    assert resp.status_code == 201
    proc_id = resp.json()["proceso_id"]

    # Ciclo 1: separa (RoFormer falla -> Demucs fallback RF-28), transcribe y pausa en WAITING_USER
    assert ejecutar_ciclo_unico() is True
    assert ent.separador.modelos_invocados == ["roformer", "demucs"]

    det = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det["estado"] == "WAITING_USER"
    assert det["estado_intermedio"]["respaldo_separacion_usado"] is True
    assert len(det["estado_intermedio"]["segmentos"]) == 2

    # RF-29: Usuario corrige la letra y aprueba para continuar renderizado
    rev = c.patch(
        f"/api/v1/proyectos/{proy['id']}/karaoke/{proc_id}/letra",
        headers=headers,
        json={
            "segmentos": [
                {
                    "inicio": 2.0,
                    "fin": 4.5,
                    "texto": "Letra corregida por el cantante",
                    "traduccion": "Lyrics corrected by the singer",
                }
            ],
            "aprobar_y_continuar": True,
        },
    )
    assert rev.status_code == 200
    assert rev.json()["estado"] == "PENDING"

    # Ciclo 2: genera ASS/LRC/SRT y renderiza el video karaoke
    assert ejecutar_ciclo_unico() is True
    final = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert final["estado"] == "COMPLETED"
    assert final["resultado"]["karaoke_video_activo_id"]
    assert "{\\kf" in ent.renderizador_karaoke.ultimo_ass
    assert "corregida" in ent.renderizador_karaoke.ultimo_ass
    assert "cantante" in ent.renderizador_karaoke.ultimo_ass
    assert "Lyrics corrected by the singer" in ent.renderizador_karaoke.ultimo_ass

    # RF-34: Exportar subtítulos en LRC y SRT
    lrc = c.get(
        f"/api/v1/proyectos/{proy['id']}/karaoke/{proc_id}/subtitulos",
        headers=headers,
        params={"formato": "lrc"},
    )
    assert lrc.status_code == 200
    assert "Letra corregida por el cantante" in lrc.json()["contenido"]

    # RF-27 + RF-33: Mezcla final con compensación de desfase (-120 ms)
    toma = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="RECORDED_TAKE",
        nombre_archivo="mi_voz.webm",
        tipo_mime="audio/webm",
        contenido=b"FAKE_WEBM_TAKE",
    )
    mezcla = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke/mezcla",
        headers=headers,
        json={
            "instrumental_activo_id": final["resultado"]["instrumental_activo_id"],
            "toma_activo_id": toma["id"],
            "volumen_voz": 1.2,
            "volumen_pista": 0.75,
            "desfase_ms": -120,
        },
    )
    assert mezcla.status_code == 201
    assert ejecutar_ciclo_unico() is True
    assert ent.renderizador_karaoke.ultimas_opciones_mezcla is not None
    assert ent.renderizador_karaoke.ultimas_opciones_mezcla.desfase_ms == -120


def test_reemplazo_facial_consentimiento_vista_previa_multirostro_marca_ia_y_revocacion(
    fabrica_entorno,
) -> None:
    ent = fabrica_entorno()
    c = ent.client
    headers, _ = registrar_y_autenticar(c, correo="facial@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Reemplazo Ético"}).json()

    video = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="FACE_SWAP_SOURCE_VIDEO",
        nombre_archivo="escena.mp4",
        tipo_mime="video/mp4",
        contenido=b"FAKE_VIDEO_DATA",
    )
    foto1 = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="FACE_SWAP_SOURCE_IMAGE",
        nombre_archivo="rostro1.jpg",
        tipo_mime="image/jpeg",
        contenido=b"\xff\xd8\xffFOTO1",
    )
    foto2 = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="FACE_SWAP_SOURCE_IMAGE",
        nombre_archivo="rostro2.jpg",
        tipo_mime="image/jpeg",
        contenido=b"\xff\xd8\xffFOTO2",
    )

    # Sin consentimiento debe bloquearse (403)
    sin_cons = c.post(
        f"/api/v1/proyectos/{proy['id']}/reemplazo-facial",
        headers=headers,
        json={"video_activo_id": video["id"], "foto_activo_id": foto1["id"]},
    )
    assert sin_cons.status_code == 403
    assert sin_cons.json()["codigo"] == "CONSENT_REQUIRED"

    # RF-38: Registrar consentimiento
    cons = c.post(
        f"/api/v1/proyectos/{proy['id']}/consentimientos",
        headers=headers,
        json={"aceptado": True},
    )
    assert cons.status_code == 201
    cons_id = cons.json()["id"]

    # RF-36: Analizar rostros (guarda miniaturas como activos)
    an = c.post(
        f"/api/v1/proyectos/{proy['id']}/rostros/analisis",
        headers=headers,
        json={"video_activo_id": video["id"]},
    )
    assert an.status_code == 201
    assert ejecutar_ciclo_unico() is True
    det_an = c.get(f"/api/v1/procesos/{an.json()['proceso_id']}", headers=headers).json()
    assert det_an["resultado"]["cantidad"] == 2
    assert len(det_an["resultado"]["miniaturas_activo_ids"]) == 2

    # RF-40: Vista previa de un fotograma
    vp = c.post(
        f"/api/v1/proyectos/{proy['id']}/reemplazo-facial/vista-previa",
        headers=headers,
        json={
            "video_activo_id": video["id"],
            "foto_activo_id": foto1["id"],
            "frame_referencia": 10,
            "calidad": "rapida",
        },
    )
    assert vp.status_code == 201
    assert ejecutar_ciclo_unico() is True
    det_vp = c.get(f"/api/v1/procesos/{vp.json()['proceso_id']}", headers=headers).json()
    assert det_vp["estado"] == "COMPLETED"
    assert det_vp["resultado"]["vista_previa_activo_id"]
    assert det_vp["resultado"]["fotograma_original_activo_id"]

    # RF-39 + RF-41 + RF-42 + RF-44: Reemplazo multi-rostro con marca de agua IA
    swap = c.post(
        f"/api/v1/proyectos/{proy['id']}/reemplazo-facial",
        headers=headers,
        json={
            "video_activo_id": video["id"],
            "calidad": "alta",
            "pares": [
                {"foto_activo_id": foto1["id"], "frame_referencia": 10, "posicion_rostro": 0},
                {"foto_activo_id": foto2["id"], "frame_referencia": 45, "posicion_rostro": 1},
            ],
        },
    )
    assert swap.status_code == 201
    assert ejecutar_ciclo_unico() is True
    det_swap = c.get(f"/api/v1/procesos/{swap.json()['proceso_id']}", headers=headers).json()
    assert det_swap["estado"] == "COMPLETED"
    assert det_swap["resultado"]["rostros_reemplazados"] == 2
    assert det_swap["resultado"]["marca_ia_aplicada"] is True
    assert "Generado con IA" in ent.procesador_facial.marcas_aplicadas

    # RF-43: Revocar consentimiento y purgar fotos, miniaturas, vistas previas y resultados
    rev = c.delete(f"/api/v1/proyectos/{proy['id']}/consentimientos/{cons_id}", headers=headers)
    assert rev.status_code == 200
    assert rev.json()["activos_eliminados"] >= 5

    # Intentar un nuevo reemplazo tras revocar debe fallar con 403
    post_rev = c.post(
        f"/api/v1/proyectos/{proy['id']}/reemplazo-facial",
        headers=headers,
        json={"video_activo_id": video["id"], "foto_activo_id": foto1["id"]},
    )
    assert post_rev.status_code == 403


def test_reemplazo_facial_rechaza_contenido_nsfw(fabrica_entorno) -> None:
    ent = fabrica_entorno(rechazar_nsfw=True)
    c = ent.client
    headers, _ = registrar_y_autenticar(c, correo="nsfw@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Filtro NSFW"}).json()
    video = subir_activo_completo(
        c, headers, proy["id"], tipo="ORIGINAL_VIDEO", nombre_archivo="v.mp4", tipo_mime="video/mp4", contenido=b"V"
    )
    foto = subir_activo_completo(
        c, headers, proy["id"], tipo="FACE_SWAP_SOURCE_IMAGE", nombre_archivo="f.jpg", tipo_mime="image/jpeg", contenido=b"F"
    )
    c.post(f"/api/v1/proyectos/{proy['id']}/consentimientos", headers=headers, json={"aceptado": True})
    swap = c.post(
        f"/api/v1/proyectos/{proy['id']}/reemplazo-facial",
        headers=headers,
        json={"video_activo_id": video["id"], "foto_activo_id": foto["id"]},
    ).json()
    assert ejecutar_ciclo_unico() is True
    det = c.get(f"/api/v1/procesos/{swap['proceso_id']}", headers=headers).json()
    assert det["estado"] == "FAILED"
    assert det["codigo_error"] == "CONTENT_POLICY_VIOLATION"


def test_videoclip_completo_con_revision_guion_imagen_propia_y_regenerar_escena(
    fabrica_entorno,
) -> None:
    ent = fabrica_entorno()
    c = ent.client
    headers, _ = registrar_y_autenticar(c, correo="video@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Videoclip Neon"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="synth.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(3.0),
        duracion_segundos=18.0,
    )
    img_propia = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="STORYBOARD_SCENE_IMAGE",
        nombre_archivo="mi_foto.png",
        tipo_mime="image/png",
        contenido=b"\x89PNGPROPIA",
    )

    # RF-46–RF-54: Planificar videoclip vertical 9:16 con pausa en guion e imágenes
    resp = c.post(
        f"/api/v1/proyectos/{proy['id']}/videoclip",
        headers=headers,
        json={
            "audio_activo_id": audio["id"],
            "prompt_idea": "Viaje nocturno por ciudad futurista",
            "estilo_visual": "neon",
            "formato": "9:16",
            "movimiento_defecto": "paneo",
            "pausar_revision_guion": True,
            "pausar_revision_imagenes": True,
            "conservar_escenas": True,
        },
    )
    assert resp.status_code == 201
    proc_id = resp.json()["proceso_id"]

    # Ciclo 1: Analiza audio + genera guion y pausa en WAITING_USER (RF-51)
    assert ejecutar_ciclo_unico() is True
    det1 = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det1["estado"] == "WAITING_USER"
    assert det1["estado_intermedio"]["etapa_revision"] == "guion"

    # RF-51 + RF-54 + RF-56: Usuario edita guion, asigna imagen propia en escena 0 y SVD en escena 1
    rev = c.patch(
        f"/api/v1/proyectos/{proy['id']}/videoclip/{proc_id}/guion",
        headers=headers,
        json={
            "escenas": [
                {
                    "titulo": "Portada propia",
                    "descripcion": "Foto real de la banda",
                    "prompt_visual": "band photo on neon street",
                    "inicio_segundos": 0.0,
                    "fin_segundos": 9.0,
                    "movimiento": "zoom",
                    "imagen_propia_activo_id": img_propia["id"],
                },
                {
                    "titulo": "Clímax animado SVD",
                    "descripcion": "Escena generada y animada",
                    "prompt_visual": "futuristic concert stage in rain",
                    "inicio_segundos": 9.0,
                    "fin_segundos": 18.0,
                    "movimiento": "svd",
                },
            ],
            "aprobar_y_continuar": True,
        },
    )
    assert rev.status_code == 200
    assert rev.json()["cantidad_escenas"] == 2

    # Ciclo 2: Genera imágenes (solo escena 1 porque escena 0 usa imagen propia!) y pausa en WAITING_USER (RF-52)
    assert ejecutar_ciclo_unico() is True
    assert ent.generador_imagen.contador == 1
    det2 = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det2["estado"] == "WAITING_USER"
    assert det2["estado_intermedio"]["etapa_revision"] == "imagenes"

    # RF-52: Regenerar solo escena 1 con nuevo prompt
    regen = c.post(
        f"/api/v1/proyectos/{proy['id']}/videoclip/{proc_id}/escenas/1/regenerar",
        headers=headers,
        json={"prompt_visual": "neon rooftop concert with lasers", "semilla": 777},
    )
    assert regen.status_code == 200
    assert regen.json()["semilla"] == 777
    assert ent.generador_imagen.contador == 2

    # Aprobar imágenes para animar y componer el videoclip final
    aprobar = c.post(f"/api/v1/procesos/{proc_id}/aprobar", headers=headers)
    assert aprobar.status_code == 200

    # Ciclo 3: Anima (Ken Burns + SVD) y compone videoclip final
    assert ejecutar_ciclo_unico() is True
    final = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert final["estado"] == "COMPLETED"
    assert final["resultado"]["videoclip_activo_id"]
    assert len(final["resultado"]["clips_activo_ids"]) == 2


def test_videoclip_automatico_guarda_solo_entrega_final_y_limpia_intermedios(
    fabrica_entorno,
) -> None:
    ent = fabrica_entorno()
    c = ent.client
    headers, _ = registrar_y_autenticar(c, correo="limpio@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Videoclip Limpio"}).json()
    audio = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_AUDIO",
        nombre_archivo="mi_cancion.wav",
        tipo_mime="audio/wav",
        contenido=construir_wav_prueba(3.0),
        duracion_segundos=12.0,
    )
    img_propia = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="STORYBOARD_SCENE_IMAGE",
        nombre_archivo="foto_banda.png",
        tipo_mime="image/png",
        contenido=b"\x89PNGPROPIA",
    )

    resp = c.post(
        f"/api/v1/proyectos/{proy['id']}/videoclip",
        headers=headers,
        json={
            "audio_activo_id": audio["id"],
            "prompt_idea": "Atardecer dorado en la ciudad",
            "estilo_visual": "cinematografico",
            "formato": "16:9",
            "movimiento_defecto": "zoom",
            "pausar_revision_guion": False,
            "pausar_revision_imagenes": False,
            "escenas_iniciales": [
                {
                    "titulo": "Foto propia",
                    "descripcion": "Banda",
                    "prompt_visual": "banda en vivo",
                    "inicio_segundos": 0.0,
                    "fin_segundos": 6.0,
                    "movimiento": "zoom",
                    "imagen_propia_activo_id": img_propia["id"],
                },
                {
                    "titulo": "Escena IA",
                    "descripcion": "Paisaje",
                    "prompt_visual": "golden hour city skyline",
                    "inicio_segundos": 6.0,
                    "fin_segundos": 12.0,
                    "movimiento": "zoom",
                },
            ],
        },
    )
    assert resp.status_code == 201
    proc_id = resp.json()["proceso_id"]
    assert ejecutar_ciclo_unico() is True
    final = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert final["estado"] == "COMPLETED"
    assert final["resultado"]["clips_activo_ids"] == []
    assert final["resultado"]["intermedios_limpiados"] == 3  # 2 clips + 1 imagen generada IA

    activos = c.get(f"/api/v1/proyectos/{proy['id']}/activos", headers=headers).json()
    tipos = [a["tipo"] for a in activos]
    nombres = [a["nombre_archivo"] for a in activos]
    assert "VIDEO_CLIP" not in tipos
    assert "mi_cancion_videoclip.mp4" in nombres
    assert "foto_banda.png" in nombres  # La foto subida por el usuario nunca se elimina
    assert len(activos) == 3  # audio original + foto propia + videoclip final


def test_karaoke_solo_letra_con_video_original_sin_separar_voz(fabrica_entorno) -> None:
    ent = fabrica_entorno()
    c = ent.client
    headers, _ = registrar_y_autenticar(c, correo="lyric@tiluchi.com")
    proy = c.post("/api/v1/proyectos", headers=headers, json={"titulo": "Lyric Video"}).json()
    video = subir_activo_completo(
        c,
        headers,
        proy["id"],
        tipo="ORIGINAL_VIDEO",
        nombre_archivo="tema_oficial.mp4",
        tipo_mime="video/mp4",
        contenido=construir_wav_prueba(3.0),
        duracion_segundos=3.0,
    )

    resp = c.post(
        f"/api/v1/proyectos/{proy['id']}/karaoke",
        headers=headers,
        json={
            "audio_activo_id": video["id"],
            "pausar_revision_letra": False,
            "solo_subtitulos": True,
            "mantener_video_original": True,
            "transcribir_desde": "original",
        },
    )
    assert resp.status_code == 201
    proc_id = resp.json()["proceso_id"]
    assert ejecutar_ciclo_unico() is True
    assert ent.separador.modelos_invocados == []  # No separa voz cuando es solo letra

    det = c.get(f"/api/v1/procesos/{proc_id}", headers=headers).json()
    assert det["estado"] == "COMPLETED"
    assert det["resultado"]["solo_subtitulos"] is True
    assert det["resultado"]["instrumental_activo_id"] is None
    assert det["entrada"]["estilo"]["tipo_fondo"] == "video"
    assert det["entrada"]["estilo"]["fondo_activo_id"] == video["id"]

    activos = c.get(f"/api/v1/proyectos/{proy['id']}/activos", headers=headers).json()
    nombres = [a["nombre_archivo"] for a in activos]
    assert "tema_oficial_con_letra.mp4" in nombres
    assert len(activos) == 2  # solo video original + video final con letra



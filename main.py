import subprocess
import imageio_ffmpeg
import os
import re
import math
import sys
# ==========================================================
# CONFIGURACIÓN
# ==========================================================

input_video = "video.mkv"
texto_archivo = "voz.txt"

output_folder = "clips_verticales"

# Modelo de Piper
modelo_voz = r"voices\es_MX\es_MX-claude-high.onnx"

# Archivo temporal de voz
archivo_voz = "narracion.wav"

# Archivo temporal de subtítulos
archivo_srt = "subtitulos.srt"

# Imagen que aparecerá en la parte inferior
imagen_overlay = "imagen.png"

# Duración máxima de cada Short
duracion_clip = 30

# ==========================================================
# PREPARAR
# ==========================================================

os.makedirs(output_folder, exist_ok=True)

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

# ==========================================================
# COMPROBAR ARCHIVOS
# ==========================================================

if not os.path.exists(input_video):
    raise FileNotFoundError(
        f"No existe el video: {input_video}"
    )

if not os.path.exists(texto_archivo):
    raise FileNotFoundError(
        f"No existe el texto: {texto_archivo}"
    )

if not os.path.exists(modelo_voz):
    raise FileNotFoundError(
        f"No existe el modelo Piper: {modelo_voz}"
    )


if not os.path.exists(imagen_overlay):
    raise FileNotFoundError(
        f"No existe la imagen: {imagen_overlay}"
    )






# ==========================================================
# FUNCIÓN: DURACIÓN
# ==========================================================

def obtener_duracion(archivo):

    resultado = subprocess.run(
        [
            ffmpeg,
            "-i",
            archivo
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    match = re.search(
        r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
        resultado.stderr
    )

    if not match:
        raise Exception(
            f"No se pudo obtener la duración de:\n{archivo}"
        )

    horas = int(match.group(1))
    minutos = int(match.group(2))
    segundos = float(match.group(3))

    return horas * 3600 + minutos * 60 + segundos


# ==========================================================
# 1. GENERAR VOZ IA
# ==========================================================

print()
print("=" * 60)
print("🎙️ GENERANDO VOZ IA")
print("=" * 60)

comando_voz = [
    sys.executable,
    "-m",
    "piper",

    "-m",
    modelo_voz,

    "-i",
    texto_archivo,

    "-f",
    archivo_voz,

    "--sentence-silence",
    "0.15"
]

subprocess.run(
    comando_voz,
    check=True
)

print("✅ Voz IA generada")


# ==========================================================
# 2. OBTENER DURACIONES
# ==========================================================

print()
print("🎬 Analizando video...")

duracion_video = obtener_duracion(input_video)
duracion_voz = obtener_duracion(archivo_voz)

print(
    f"Video: {duracion_video:.2f} segundos"
)

print(
    f"Voz IA: {duracion_voz:.2f} segundos"
)


# ==========================================================
# 3. LEER TEXTO
# ==========================================================

with open(
    texto_archivo,
    "r",
    encoding="utf-8"
) as archivo:

    texto = archivo.read().strip()


if not texto:
    raise Exception(
        "El archivo texto.txt está vacío."
    )


# ==========================================================
# 4. CREAR SUBTÍTULOS
# ==========================================================

print()
print("📝 Creando subtítulos...")


# Dividir por frases
frases = re.split(
    r"(?<=[.!?])\s+",
    texto
)

frases = [
    frase.strip()
    for frase in frases
    if frase.strip()
]


# Si no hay frases, usamos todo el texto
if not frases:
    frases = [texto]


# Cantidad total de palabras
total_palabras = sum(
    len(frase.split())
    for frase in frases
)


# Duración aproximada de cada frase
# basada en cantidad de palabras
tiempo_actual = 0

subtitulos = []

numero_subtitulo = 1


for frase in frases:

    palabras = len(frase.split())

    if total_palabras == 0:
        duracion_frase = 1
    else:
        duracion_frase = (
            duracion_voz *
            palabras /
            total_palabras
        )

    inicio_frase = tiempo_actual

    fin_frase = (
        tiempo_actual +
        duracion_frase
    )

    subtitulos.append(
        (
            numero_subtitulo,
            inicio_frase,
            fin_frase,
            frase
        )
    )

    tiempo_actual = fin_frase

    numero_subtitulo += 1


# ==========================================================
# FUNCIÓN SRT
# ==========================================================

def segundos_a_srt(segundos):

    horas = int(segundos // 3600)

    minutos = int(
        (segundos % 3600) // 60
    )

    segundos_enteros = int(
        segundos % 60
    )

    milisegundos = int(
        round(
            (segundos - int(segundos))
            * 1000
        )
    )

    if milisegundos >= 1000:
        milisegundos = 999

    return (
        f"{horas:02d}:"
        f"{minutos:02d}:"
        f"{segundos_enteros:02d},"
        f"{milisegundos:03d}"
    )


# ==========================================================
# ESCRIBIR SRT
# ==========================================================

with open(
    archivo_srt,
    "w",
    encoding="utf-8"
) as archivo:

    for numero, inicio, fin, frase in subtitulos:

        archivo.write(
            f"{numero}\n"
        )

        archivo.write(
            f"{segundos_a_srt(inicio)} --> "
            f"{segundos_a_srt(fin)}\n"
        )

        archivo.write(
            f"{frase}\n\n"
        )


print(
    f"✅ Subtítulos creados: {archivo_srt}"
)


# ==========================================================
# 5. FILTRO VIDEO VERTICAL
# ==========================================================

filtro_video = """
[0:v]split=2[bg][fg];

[bg]
scale=1080:1920:
force_original_aspect_ratio=increase,
crop=1080:1920,
boxblur=30:15,
setsar=1
[blur];

[fg]
scale=1080:-2,
setsar=1
[video];

[blur][video]
overlay=0:(H-h)/2
[base];

[3:v]
scale=500:-1
[imagen];

[base][imagen]
overlay=(W-w)/2:H-h-80,
format=yuv420p
[outv]
"""



# ==========================================================
# 6. CREAR CLIPS
# ==========================================================

numero_clip = 1
inicio = 0

while inicio < duracion_video:

    duracion = min(
        duracion_clip,
        duracion_video - inicio
    )

    salida = os.path.join(
        output_folder,
        f"video_vertical_{numero_clip:03d}.mp4"
    )

    print()
    print("=" * 60)

    print(
        f"🎬 CLIP {numero_clip}"
    )

    print(
        f"⏱️ {inicio:.2f}s → "
        f"{inicio + duracion:.2f}s"
    )

    print("=" * 60)


    # La narración empieza desde el principio
    # en CADA clip generado=

    voz_inicio = 0
    voz_fin = duracion_voz

    tiene_voz = True


    # ======================================================
    # CASO 1: TODAVÍA HAY VOZ IA
    # ======================================================

    if tiene_voz:

        duracion_voz_clip = (
            voz_fin - voz_inicio
        )


        # ----------------------------------------------
        # VIDEO
        # ----------------------------------------------

        # Entrada 0 = video
        #
        # Entrada 1 = voz IA
        #
        # Entrada 2 = audio original

        comando = [
            ffmpeg,
            "-y",

            # ==========================================
            # VIDEO ORIGINAL
            # ==========================================

            "-ss",
            str(inicio),

            "-i",
            input_video,

            # ==========================================
            # VOZ IA
            # ==========================================

            "-ss",
            str(voz_inicio),

            "-i",
            archivo_voz,

            # ==========================================
            # AUDIO ORIGINAL
            # ==========================================

            "-ss",
            str(inicio),

            "-i",
            input_video,


            # IMAGEN OVERLAY
            "-loop",
            "1",

            "-i",
            imagen_overlay,

            # ==========================================
            # DURACIÓN
            # ==========================================

            "-t",
            str(duracion),

            # ==========================================
            # FILTROS
            # ==========================================

            "-filter_complex",

            filtro_video
            + ";"

            # ------------------------------------------
            # VOZ IA
            # ------------------------------------------

            f"[1:a]"
            f"atrim=duration={duracion_voz_clip},"
            f"asetpts=PTS-STARTPTS"
            f"[ia];"

            # ------------------------------------------
            # AUDIO ORIGINAL
            # ------------------------------------------

            f"[2:a]"            
            f"asetpts=PTS-STARTPTS"
            f"[original];"

            # ------------------------------------------
            # RETRASAR AUDIO ORIGINAL
            # ------------------------------------------

            f"[original]"
            f"adelay={int(duracion_voz_clip * 1000)}:all=1"
            f"[original_delayed];"

            # ------------------------------------------
            # MEZCLAR
            # ------------------------------------------

            "[ia][original_delayed]"
            "amix=inputs=2:"
            "duration=longest:"
            "dropout_transition=0"
            "[audio]"

            # ==========================================
            # VIDEO
            # ==========================================

            + ";"

            # ------------------------------------------
            # SUBTÍTULOS
            # ------------------------------------------

            f"[outv]"
            f"subtitles='{archivo_srt}':"
            f"force_style="
            f"'FontName=Arial,"
            f"FontSize=18,"
            f"Bold=1,"
            f"PrimaryColour=&H00FFFFFF,"
            f"OutlineColour=&H00000000,"
            f"BorderStyle=1,"
            f"Outline=4,"
            f"Shadow=2,"
            f"Alignment=1,"
            f"MarginV=220'"
            f"[finalv]",

            # ==========================================
            # MAP VIDEO
            # ==========================================

            "-map",
            "[finalv]",

            # ==========================================
            # MAP AUDIO
            # ==========================================

            "-map",
            "[audio]",

            # ==========================================
            # VIDEO
            # ==========================================

            "-c:v",
            "libx264",

            "-crf",
            "20",

            "-preset",
            "medium",

            "-pix_fmt",
            "yuv420p",

            # ==========================================
            # AUDIO
            # ==========================================

            "-c:a",
            "aac",

            "-b:a",
            "192k",

            # ==========================================
            # COMPATIBILIDAD
            # ==========================================

            "-movflags",
            "+faststart",

            salida
        ]


    # ======================================================
    # CASO 2: LA VOZ IA YA TERMINÓ
    # ======================================================

    else:

        comando = [
            ffmpeg,
            "-y",

            # ==========================================
            # VIDEO
            # ==========================================

            "-ss",
            str(inicio),

            "-i",
            input_video,

            # ==========================================
            # DURACIÓN
            # ==========================================

            "-t",
            str(duracion),

            # ==========================================
            # VIDEO VERTICAL + SUBTÍTULOS
            # ==========================================

            "-filter_complex",

            filtro_video
            + ";"
            + "[outv]"
            + f"subtitles='{archivo_srt}':"
            + "force_style="
            + "'FontName=Arial,"
            + "FontSize=18,"
            + "Bold=1,"
            + "PrimaryColour=&H00FFFFFF,"
            + "OutlineColour=&H00000000,"
            + "BorderStyle=1,"
            + "Outline=4,"
            + "Shadow=2,"
            + "Alignment=2,"
            + "MarginV=180'"
            + "[finalv]",

            "-map",
            "[finalv]",

            # Audio original
            "-map",
            "0:a?",

            "-c:v",
            "libx264",

            "-crf",
            "20",

            "-preset",
            "medium",

            "-pix_fmt",
            "yuv420p",

            "-c:a",
            "aac",

            "-b:a",
            "192k",

            "-movflags",
            "+faststart",

            salida
        ]


    # ======================================================
    # EJECUTAR
    # ======================================================

    subprocess.run(
        comando,
        check=True
    )

    print(
        f"✅ Creado: {salida}"
    )

    numero_clip += 1

    inicio += duracion_clip


# ==========================================================
# FINAL
# ==========================================================

print()
print("=" * 60)
print("🎉 PROCESO TERMINADO")
print("=" * 60)

print(
    f"Clips creados: {numero_clip - 1}"
)

print(
    f"Carpeta: {output_folder}"
)

print(
    f"🎙️ Voz: {modelo_voz}"
)

print(
    f"📝 Subtítulos: {archivo_srt}"
)
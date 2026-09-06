import subprocess
import imageio_ffmpeg
import os
import re
import sys
import threading
import tkinter as tk

from tkinter import (
    filedialog,
    messagebox,
    ttk
)


# ==========================================================
# CONFIGURACIÓN
# ==========================================================

DURACION_CLIP = 30

ARCHIVO_VOZ = "narracion.wav"
ARCHIVO_SRT = "subtitulos.srt"


# ==========================================================
# FFMPEG
# ==========================================================

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()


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
# SEGUNDOS → SRT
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
# PREPARAR RUTA SRT PARA FFMPEG EN WINDOWS
# ==========================================================

def preparar_ruta_subtitulos(archivo):

    ruta = os.path.abspath(archivo)

    # Convertir \ de Windows a /
    ruta = ruta.replace("\\", "/")

    # Escapar el ":" de C:
    ruta = ruta.replace(":", r"\:")

    # Escapar posibles comillas simples
    ruta = ruta.replace("'", r"\'")

    return ruta


# ==========================================================
# CREAR SUBTÍTULOS
# ==========================================================

def crear_subtitulos(
    texto,
    duracion_voz,
    archivo_srt
):

    frases = re.split(
        r"(?<=[.!?])\s+",
        texto
    )

    frases = [
        frase.strip()
        for frase in frases
        if frase.strip()
    ]

    if not frases:
        frases = [texto]

    total_palabras = sum(
        len(frase.split())
        for frase in frases
    )

    tiempo_actual = 0

    subtitulos = []

    numero_subtitulo = 1

    for frase in frases:

        palabras = len(frase.split())

        if total_palabras == 0:

            duracion_frase = 1

        else:

            duracion_frase = (
                duracion_voz
                * palabras
                / total_palabras
            )

        inicio_frase = tiempo_actual

        fin_frase = (
            tiempo_actual
            + duracion_frase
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


    with open(
        archivo_srt,
        "w",
        encoding="utf-8"
    ) as archivo:

        for (
            numero,
            inicio,
            fin,
            frase
        ) in subtitulos:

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


# ==========================================================
# INTERFAZ
# ==========================================================

class GeneradorShorts:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "🎬 Generador de Shorts IA"
        )

        self.root.geometry(
            "920x760"
        )

        self.root.minsize(
            850,
            700
        )

        self.root.configure(
            bg="#111827"
        )


        # ==================================================
        # VARIABLES
        # ==================================================

        self.video_var = tk.StringVar()

        self.imagen_var = tk.StringVar()

        self.modelo_var = tk.StringVar()

        self.salida_var = tk.StringVar(
            value=os.path.abspath(
                "clips_verticales"
            )
        )

        self.inicio_var = tk.StringVar(
            value="0"
        )

        self.fin_var = tk.StringVar(
            value="30"
        )

        self.duracion_video_var = tk.StringVar(
            value="Duración: --"
        )

        self.estado_var = tk.StringVar(
            value="Listo para comenzar."
        )

        self.progreso_var = tk.DoubleVar(
            value=0
        )


        # ==================================================
        # ESTILOS
        # ==================================================

        estilo = ttk.Style()

        estilo.theme_use(
            "clam"
        )

        estilo.configure(
            "TProgressbar",
            troughcolor="#374151",
            background="#22c55e",
            bordercolor="#374151",
            lightcolor="#22c55e",
            darkcolor="#22c55e",
            thickness=15
        )


        # ==================================================
        # CONTENEDOR PRINCIPAL
        # ==================================================

        contenedor = tk.Frame(
            root,
            bg="#111827"
        )

        contenedor.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )


        # ==================================================
        # ENCABEZADO
        # ==================================================

        tk.Label(
            contenedor,
            text="🎬 GENERADOR DE SHORTS IA",
            font=(
                "Segoe UI",
                24,
                "bold"
            ),
            fg="#f9fafb",
            bg="#111827"
        ).pack(
            pady=(0, 3)
        )

        tk.Label(
            contenedor,
            text="Video vertical • Piper IA • Subtítulos • Audio",
            font=(
                "Segoe UI",
                10
            ),
            fg="#9ca3af",
            bg="#111827"
        ).pack(
            pady=(0, 18)
        )


        # ==================================================
        # PANEL PRINCIPAL
        # ==================================================

        panel = tk.Frame(
            contenedor,
            bg="#1f2937"
        )

        panel.pack(
            fill="both",
            expand=True
        )


        # ==================================================
        # VIDEO
        # ==================================================

        self.crear_seccion(
            panel,
            "①  VIDEO ORIGINAL"
        )

        self.crear_selector(
            panel,
            self.video_var,
            "🎬 Seleccionar video",
            self.seleccionar_video
        )


        # ==================================================
        # TIEMPO
        # ==================================================

        self.crear_seccion(
            panel,
            "②  RANGO DEL VIDEO"
        )

        tiempo = tk.Frame(
            panel,
            bg="#1f2937"
        )

        tiempo.pack(
            fill="x",
            padx=20,
            pady=(0, 10)
        )


        # INICIO

        tk.Label(
            tiempo,
            text="INICIO",
            font=(
                "Segoe UI",
                10,
                "bold"
            ),
            fg="#d1d5db",
            bg="#1f2937"
        ).pack(
            side="left"
        )

        self.entrada_inicio = tk.Entry(
            tiempo,
            textvariable=self.inicio_var,
            width=10,
            font=(
                "Segoe UI",
                11
            ),
            bg="#111827",
            fg="white",
            insertbackground="white",
            relief="flat"
        )

        self.entrada_inicio.pack(
            side="left",
            padx=(8, 25)
        )


        # FIN

        tk.Label(
            tiempo,
            text="FIN",
            font=(
                "Segoe UI",
                10,
                "bold"
            ),
            fg="#d1d5db",
            bg="#1f2937"
        ).pack(
            side="left"
        )

        self.entrada_fin = tk.Entry(
            tiempo,
            textvariable=self.fin_var,
            width=10,
            font=(
                "Segoe UI",
                11
            ),
            bg="#111827",
            fg="white",
            insertbackground="white",
            relief="flat"
        )

        self.entrada_fin.pack(
            side="left",
            padx=8
        )


        tk.Label(
            tiempo,
            textvariable=self.duracion_video_var,
            font=(
                "Segoe UI",
                9
            ),
            fg="#60a5fa",
            bg="#1f2937"
        ).pack(
            side="left",
            padx=20
        )


        # ==================================================
        # IMAGEN
        # ==================================================

        self.crear_seccion(
            panel,
            "③  IMAGEN OVERLAY"
        )

        self.crear_selector(
            panel,
            self.imagen_var,
            "🖼️ Seleccionar imagen",
            self.seleccionar_imagen
        )


        # ==================================================
        # MODELO
        # ==================================================

        self.crear_seccion(
            panel,
            "④  MODELO DE VOZ PIPER"
        )

        self.crear_selector(
            panel,
            self.modelo_var,
            "🗣️ Seleccionar modelo .onnx",
            self.seleccionar_modelo
        )


        # ==================================================
        # TEXTO
        # ==================================================

        self.crear_seccion(
            panel,
            "⑤  TEXTO DE LA NARRACIÓN"
        )

        texto_frame = tk.Frame(
            panel,
            bg="#111827"
        )

        texto_frame.pack(
            fill="x",
            padx=20,
            pady=(0, 10)
        )

        self.texto = tk.Text(
            texto_frame,
            height=6,
            font=(
                "Segoe UI",
                11
            ),
            bg="#111827",
            fg="#f9fafb",
            insertbackground="white",
            selectbackground="#2563eb",
            relief="flat",
            wrap="word",
            padx=10,
            pady=8
        )

        self.texto.pack(
            fill="both",
            expand=True
        )


        # ==================================================
        # CARPETA SALIDA
        # ==================================================

        self.crear_seccion(
            panel,
            "⑥  CARPETA DE SALIDA"
        )

        self.crear_selector(
            panel,
            self.salida_var,
            "📁 Seleccionar carpeta",
            self.seleccionar_salida
        )


        # ==================================================
        # BARRA PROGRESO
        # ==================================================

        progreso_frame = tk.Frame(
            panel,
            bg="#1f2937"
        )

        progreso_frame.pack(
            fill="x",
            padx=20,
            pady=(10, 5)
        )

        self.progress = ttk.Progressbar(
            progreso_frame,
            variable=self.progreso_var,
            maximum=100,
            style="TProgressbar"
        )

        self.progress.pack(
            fill="x"
        )


        # ==================================================
        # ESTADO
        # ==================================================

        tk.Label(
            panel,
            textvariable=self.estado_var,
            font=(
                "Segoe UI",
                10
            ),
            fg="#9ca3af",
            bg="#1f2937"
        ).pack(
            pady=5
        )


        # ==================================================
        # BOTÓN GENERAR
        # ==================================================

        self.boton_generar = tk.Button(
            panel,
            text="🚀  GENERAR SHORTS",
            font=(
                "Segoe UI",
                13,
                "bold"
            ),
            bg="#16a34a",
            fg="white",
            activebackground="#15803d",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=35,
            pady=10,
            command=self.iniciar_generacion
        )

        self.boton_generar.pack(
            pady=(5, 15)
        )


    # ======================================================
    # CREAR SECCIÓN
    # ======================================================

    def crear_seccion(
        self,
        parent,
        texto
    ):

        tk.Label(
            parent,
            text=texto,
            font=(
                "Segoe UI",
                10,
                "bold"
            ),
            fg="#60a5fa",
            bg="#1f2937",
            anchor="w"
        ).pack(
            fill="x",
            padx=20,
            pady=(10, 5)
        )


    # ======================================================
    # SELECTOR
    # ======================================================

    def crear_selector(
        self,
        parent,
        variable,
        texto_boton,
        comando
    ):

        frame = tk.Frame(
            parent,
            bg="#1f2937"
        )

        frame.pack(
            fill="x",
            padx=20,
            pady=(0, 5)
        )

        entrada = tk.Entry(
            frame,
            textvariable=variable,
            font=(
                "Segoe UI",
                10
            ),
            bg="#111827",
            fg="#f9fafb",
            insertbackground="white",
            relief="flat"
        )

        entrada.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=6
        )

        tk.Button(
            frame,
            text=texto_boton,
            command=comando,
            font=(
                "Segoe UI",
                9,
                "bold"
            ),
            bg="#2563eb",
            fg="white",
            activebackground="#1d4ed8",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5
        ).pack(
            side="left",
            padx=(8, 0)
        )


    # ======================================================
    # SELECCIONAR VIDEO
    # ======================================================

    def seleccionar_video(self):

        archivo = filedialog.askopenfilename(
            title="Seleccionar video",
            filetypes=[
                (
                    "Archivos de video",
                    "*.mp4 *.mkv *.avi *.mov *.webm"
                ),
                (
                    "Todos los archivos",
                    "*.*"
                )
            ]
        )

        if not archivo:
            return

        self.video_var.set(
            archivo
        )

        try:

            duracion = obtener_duracion(
                archivo
            )

            self.duracion_video_var.set(
                f"Duración: {duracion:.2f} segundos"
            )

            self.fin_var.set(
                str(
                    min(
                        DURACION_CLIP,
                        int(duracion)
                    )
                )
            )

            self.estado_var.set(
                "✅ Video seleccionado."
            )

        except Exception as e:

            messagebox.showerror(
                "Error",
                str(e)
            )


    # ======================================================
    # SELECCIONAR IMAGEN
    # ======================================================

    def seleccionar_imagen(self):

        archivo = filedialog.askopenfilename(
            title="Seleccionar imagen",
            filetypes=[
                (
                    "Imágenes",
                    "*.png *.jpg *.jpeg *.webp"
                ),
                (
                    "Todos los archivos",
                    "*.*"
                )
            ]
        )

        if archivo:

            self.imagen_var.set(
                archivo
            )

            self.estado_var.set(
                "✅ Imagen seleccionada."
            )


    # ======================================================
    # SELECCIONAR MODELO
    # ======================================================

    def seleccionar_modelo(self):

        archivo = filedialog.askopenfilename(
            title="Seleccionar modelo Piper",
            filetypes=[
                (
                    "Modelo Piper",
                    "*.onnx"
                ),
                (
                    "Todos los archivos",
                    "*.*"
                )
            ]
        )

        if archivo:

            self.modelo_var.set(
                archivo
            )

            self.estado_var.set(
                "✅ Modelo Piper seleccionado."
            )


    # ======================================================
    # SELECCIONAR SALIDA
    # ======================================================

    def seleccionar_salida(self):

        carpeta = filedialog.askdirectory(
            title="Seleccionar carpeta de salida"
        )

        if carpeta:

            self.salida_var.set(
                carpeta
            )


    # ======================================================
    # INICIAR GENERACIÓN
    # ======================================================

    def iniciar_generacion(self):

        hilo = threading.Thread(
            target=self.generar,
            daemon=True
        )

        hilo.start()


    # ======================================================
    # ACTUALIZAR INTERFAZ
    # ======================================================

    def actualizar_estado(
        self,
        texto
    ):

        self.root.after(
            0,
            lambda: self.estado_var.set(
                texto
            )
        )


    def actualizar_progreso(
        self,
        valor
    ):

        self.root.after(
            0,
            lambda: self.progreso_var.set(
                valor
            )
        )


    # ======================================================
    # GENERAR
    # ======================================================

    def generar(self):

        try:

            self.root.after(
                0,
                lambda: self.boton_generar.config(
                    state="disabled"
                )
            )

            self.actualizar_progreso(0)


            # ==================================================
            # DATOS
            # ==================================================

            input_video = self.video_var.get().strip()

            imagen_overlay = self.imagen_var.get().strip()

            modelo_voz = self.modelo_var.get().strip()

            output_folder = self.salida_var.get().strip()

            texto = self.texto.get(
                "1.0",
                tk.END
            ).strip()


            # ==================================================
            # VALIDACIONES
            # ==================================================

            if not input_video:
                raise Exception(
                    "Selecciona un video."
                )

            if not os.path.exists(input_video):
                raise Exception(
                    "El video seleccionado no existe."
                )

            if not imagen_overlay:
                raise Exception(
                    "Selecciona una imagen."
                )

            if not os.path.exists(imagen_overlay):
                raise Exception(
                    "La imagen seleccionada no existe."
                )

            if not modelo_voz:
                raise Exception(
                    "Selecciona el modelo Piper."
                )

            if not os.path.exists(modelo_voz):
                raise Exception(
                    "El modelo Piper no existe."
                )

            if not texto:
                raise Exception(
                    "Escribe la narración."
                )


            # ==================================================
            # INICIO / FIN
            # ==================================================

            try:

                inicio = float(
                    self.inicio_var.get()
                )

                fin = float(
                    self.fin_var.get()
                )

            except ValueError:

                raise Exception(
                    "INICIO y FIN deben ser números."
                )


            if inicio < 0:
                raise Exception(
                    "INICIO no puede ser negativo."
                )

            if fin <= inicio:
                raise Exception(
                    "FIN debe ser mayor que INICIO."
                )


            # ==================================================
            # DURACIÓN VIDEO
            # ==================================================

            duracion_video = obtener_duracion(
                input_video
            )


            if inicio >= duracion_video:

                raise Exception(
                    "INICIO está fuera de la duración del video."
                )


            if fin > duracion_video:

                raise Exception(
                    f"FIN supera la duración del video.\n\n"
                    f"Duración: {duracion_video:.2f} segundos"
                )


            # ==================================================
            # CREAR CARPETA
            # ==================================================

            os.makedirs(
                output_folder,
                exist_ok=True
            )


            # ==================================================
            # VOZ
            # ==================================================

            self.actualizar_estado(
                "🎙️ Generando voz IA..."
            )

            self.actualizar_progreso(5)


            archivo_voz = os.path.join(
                output_folder,
                ARCHIVO_VOZ
            )


            # ==================================================
            # ARCHIVO TEMPORAL PARA PIPER
            # ==================================================

            archivo_texto_piper = os.path.join(
                output_folder,
                "voz.txt"
            )


            with open(
                archivo_texto_piper,
                "w",
                encoding="utf-8"
            ) as archivo:

                archivo.write(texto)


            # ==================================================
            # PIPER
            # ==================================================

            comando_voz = [

                sys.executable,

                "-m",
                "piper",

                "-m",
                modelo_voz,

                "-i",
                archivo_texto_piper,

                "-f",
                archivo_voz,

                "--sentence-silence",
                "0.15"
            ]


            resultado_piper = subprocess.run(
                comando_voz,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )


            if resultado_piper.returncode != 0:

                raise Exception(
                    "Piper produjo un error:\n\n"
                    + resultado_piper.stderr
                )


            # ==================================================
            # COMPROBAR AUDIO
            # ==================================================

            if not os.path.exists(
                archivo_voz
            ):

                raise Exception(
                    "Piper terminó pero no creó el archivo WAV:\n\n"
                    + archivo_voz
                )


            self.actualizar_progreso(20)


            # ==================================================
            # DURACIÓN VOZ
            # ==================================================

            duracion_voz = obtener_duracion(
                archivo_voz
            )


            # ==================================================
            # SUBTÍTULOS
            # ==================================================

            self.actualizar_estado(
                "📝 Creando subtítulos..."
            )


            archivo_srt = os.path.join(
                output_folder,
                ARCHIVO_SRT
            )


            crear_subtitulos(
                texto,
                duracion_voz,
                archivo_srt
            )


            self.actualizar_progreso(25)


            # ==================================================
            # RUTA SRT PARA FFMPEG
            # ==================================================

            srt_ffmpeg = preparar_ruta_subtitulos(
                archivo_srt
            )


            # ==================================================
            # RUTA PARA DEBUG
            # ==================================================

            print()
            print("=" * 60)
            print("SUBTÍTULOS")
            print("=" * 60)
            print("Ruta real:")
            print(archivo_srt)
            print()
            print("Ruta para FFmpeg:")
            print(srt_ffmpeg)
            print("=" * 60)


            # ==================================================
            # FILTRO VIDEO
            # ==================================================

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


            # ==================================================
            # CREAR CLIPS
            # ==================================================

            numero_clip = 1

            inicio_clip = inicio


            while inicio_clip < fin:

                duracion = min(
                    DURACION_CLIP,
                    fin - inicio_clip
                )


                salida = os.path.join(
                    output_folder,
                    f"video_vertical_{numero_clip:03d}.mp4"
                )


                self.actualizar_estado(
                    f"🎬 Generando clip {numero_clip}..."
                )


                # ==================================================
                # NARRACIÓN
                #
                # La voz empieza desde 0 en cada clip.
                # ==================================================

                voz_inicio = 0

                voz_fin = duracion_voz

                duracion_voz_clip = (
                    voz_fin - voz_inicio
                )


                # ==================================================
                # COMANDO FFMPEG
                # ==================================================

                comando = [

                    ffmpeg,

                    "-y",


                    # ------------------------------------------
                    # VIDEO ORIGINAL
                    # ------------------------------------------

                    "-ss",
                    str(inicio_clip),

                    "-i",
                    input_video,


                    # ------------------------------------------
                    # VOZ IA
                    # ------------------------------------------

                    "-ss",
                    str(voz_inicio),

                    "-i",
                    archivo_voz,


                    # ------------------------------------------
                    # AUDIO ORIGINAL
                    # ------------------------------------------

                    "-ss",
                    str(inicio_clip),

                    "-i",
                    input_video,


                    # ------------------------------------------
                    # IMAGEN
                    # ------------------------------------------

                    "-loop",
                    "1",

                    "-i",
                    imagen_overlay,


                    # ------------------------------------------
                    # DURACIÓN
                    # ------------------------------------------

                    "-t",
                    str(duracion),


                    # ------------------------------------------
                    # FILTROS
                    # ------------------------------------------

                    "-filter_complex",

                    filtro_video

                    + ";"

                    # ------------------------------------------
                    # VOZ IA
                    # ------------------------------------------

                    + "[1:a]"
                    + f"atrim=duration={duracion_voz_clip},"
                    + "asetpts=PTS-STARTPTS"
                    + "[ia];"


                    # ------------------------------------------
                    # AUDIO ORIGINAL
                    # ------------------------------------------

                    + "[2:a]"
                    + "asetpts=PTS-STARTPTS"
                    + "[original];"


                    # ------------------------------------------
                    # RETRASAR AUDIO ORIGINAL
                    # ------------------------------------------

                    + "[original]"
                    + f"adelay={int(duracion_voz_clip * 1000)}:all=1"
                    + "[original_delayed];"


                    # ------------------------------------------
                    # MEZCLAR AUDIO
                    # ------------------------------------------

                    + "[ia][original_delayed]"
                    + "amix=inputs=2:"
                    + "duration=longest:"
                    + "dropout_transition=0"
                    + "[audio];"


                    # ------------------------------------------
                    # SUBTÍTULOS
                    # ------------------------------------------

                    + "[outv]"
                    + "subtitles="
                    + f"filename='{srt_ffmpeg}':"
                    + "force_style="
                    + "'FontName=Arial,"
                    + "FontSize=18,"
                    + "Bold=1,"
                    + "PrimaryColour=&H00FFFFFF,"
                    + "OutlineColour=&H00000000,"
                    + "BorderStyle=1,"
                    + "Outline=4,"
                    + "Shadow=2,"
                    + "Alignment=1,"
                    + "MarginV=220'"
                    + "[finalv]",


                    # ------------------------------------------
                    # MAP VIDEO
                    # ------------------------------------------

                    "-map",
                    "[finalv]",


                    # ------------------------------------------
                    # MAP AUDIO
                    # ------------------------------------------

                    "-map",
                    "[audio]",


                    # ------------------------------------------
                    # VIDEO
                    # ------------------------------------------

                    "-c:v",
                    "libx264",

                    "-crf",
                    "20",

                    "-preset",
                    "medium",

                    "-pix_fmt",
                    "yuv420p",


                    # ------------------------------------------
                    # AUDIO
                    # ------------------------------------------

                    "-c:a",
                    "aac",

                    "-b:a",
                    "192k",


                    # ------------------------------------------
                    # COMPATIBILIDAD
                    # ------------------------------------------

                    "-movflags",
                    "+faststart",


                    # ------------------------------------------
                    # SALIDA
                    # ------------------------------------------

                    salida
                ]


                # ==================================================
                # EJECUTAR FFMPEG
                # ==================================================

                resultado = subprocess.run(
                    comando,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )


                if resultado.returncode != 0:

                    raise Exception(
                        "FFmpeg produjo un error:\n\n"
                        + resultado.stderr[-5000:]
                    )


                # ==================================================
                # CLIP TERMINADO
                # ==================================================

                progreso = (
                    (inicio_clip - inicio)
                    / (fin - inicio)
                ) * 100


                self.actualizar_progreso(
                    25 + progreso * 0.75
                )


                inicio_clip += DURACION_CLIP

                numero_clip += 1


            # ==================================================
            # TERMINADO
            # ==================================================

            self.actualizar_progreso(100)

            self.actualizar_estado(
                "🎉 PROCESO TERMINADO"
            )


            cantidad = numero_clip - 1


            messagebox.showinfo(
                "Proceso terminado",
                "🎉 Los Shorts fueron generados correctamente.\n\n"
                f"Clips creados: {cantidad}\n\n"
                f"Carpeta:\n{output_folder}"
            )


        except Exception as e:

            self.actualizar_estado(
                "❌ Error durante el proceso."
            )

            messagebox.showerror(
                "Error",
                str(e)
            )


        finally:

            self.root.after(
                0,
                lambda: self.boton_generar.config(
                    state="normal"
                )
            )


# ==========================================================
# EJECUTAR
# ==========================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = GeneradorShorts(
        root
    )

    root.mainloop()

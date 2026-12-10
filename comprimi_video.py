#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script per comprimere un video portandone la dimensione sotto una soglia
di default di 180 MB. Supporta l'accelerazione GPU (NVIDIA NVENC).

Requisiti:
    - ffmpeg e ffprobe installati e raggiungibili dal PATH di sistema.

Uso da terminale:
    python comprimi_video.py input.mp4 [output.mp4] [--dimensione 180] [--gpu | --cpu]

Esempi:
    python comprimi_video.py video.mp4                 # rileva automaticamente GPU se disponibile
    python comprimi_video.py video.mp4 --gpu           # forza NVENC (GPU NVIDIA)
    python comprimi_video.py video.mp4 --cpu           # forza CPU (libx264)
    python comprimi_video.py video.mp4 out.mp4 --dimensione 175
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


# ---------------------------------------------------------------------------
# Costanti
# ---------------------------------------------------------------------------

DIMENSIONE_TARGET_MB = 180          # Dimensione obiettivo in MB
MARGINE_SICUREZZA = 0.96            # Punta leggermente sotto la soglia (4%)
BITRATE_AUDIO_DEFAULT_KBPS = 128    # Bitrate audio in kbps

CODEC_VIDEO_CPU = "libx264"
CODEC_VIDEO_GPU = "h264_nvenc"
CODEC_AUDIO = "aac"

PRESET_CPU = "medium"               # ultrafast, superfast, veryfast, faster, fast,
                                   # medium (default), slow, slower, veryslow
PRESET_GPU = "p4"                   # p1..p7, default, slow, medium, fast, hp, hq, bd, ...


# ---------------------------------------------------------------------------
# Utilità
# ---------------------------------------------------------------------------

def check_ffmpeg():
    """Verifica che ffmpeg e ffprobe siano disponibili."""
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            print(f"Errore: '{tool}' non trovato. Installalo e aggiungilo al PATH.")
            print("  Ubuntu/Debian: sudo apt install ffmpeg")
            print("  macOS:         brew install ffmpeg")
            print("  Windows:       scaricalo da https://ffmpeg.org/download.html")
            sys.exit(1)


def esegui_comando(comando, descrizione="comando"):
    """Esegue un comando esterno mostrando l'output in caso di errore."""
    try:
        risultato = subprocess.run(
            comando,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return risultato
    except subprocess.CalledProcessError as errore:
        print(f"Errore durante l'esecuzione di '{descrizione}':")
        print(errore.stderr[-2000:] if errore.stderr else str(errore))
        sys.exit(1)


def encoder_disponibile(nome_encoder):
    """Restituisce True se l'encoder ffmpeg indicato è disponibile."""
    risultato = subprocess.run(
        ["ffmpeg", "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
    )
    return nome_encoder in risultato.stdout


def scegli_codec_video(forza_gpu=None):
    """
    Sceglie il codec video in base alla preferenza dell'utente.

    forza_gpu:
        None  -> rilevazione automatica (GPU se disponibile, altrimenti CPU)
        True  -> forza GPU (NVIDIA NVENC)
        False -> forza CPU (libx264)

    Ritorna (codec, preset, usa_gpu).
    """
    if forza_gpu is True:
        if encoder_disponibile(CODEC_VIDEO_GPU):
            return CODEC_VIDEO_GPU, PRESET_GPU, True
        print("Errore: --gpu richiesto ma l'encoder NVIDIA NVENC non è disponibile.")
        sys.exit(1)

    if forza_gpu is False:
        return CODEC_VIDEO_CPU, PRESET_CPU, False

    # Rilevazione automatica
    if encoder_disponibile(CODEC_VIDEO_GPU):
        return CODEC_VIDEO_GPU, PRESET_GPU, True
    return CODEC_VIDEO_CPU, PRESET_CPU, False


def ottieni_durata(file_input):
    """Restituisce la durata del video in secondi usando ffprobe."""
    comando = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_input),
    ]
    risultato = esegui_comando(comando, "ffprobe durata")
    try:
        return float(risultato.stdout.strip())
    except ValueError:
        print("Errore: impossibile leggere la durata del video.")
        sys.exit(1)


def ottieni_dimensione_mb(percorso_file):
    """Restituisce la dimensione del file in MB."""
    return os.path.getsize(percorso_file) / (1024 * 1024)


def calcola_bitrate_video(durata_secondi, dimensione_target_mb):
    """
    Calcola il bitrate video (kbps) necessario per stare sotto la soglia.

    Formule:
        bit_totali  = dimensione_target_mb * 8 * 1024 * 1024
        bitrate_tot = bit_totali / durata_secondi   (bps)
        bitrate_vid = bitrate_tot - bitrate_audio   (bps) -> kbps
    """
    dimensione_sicura_mb = dimensione_target_mb * MARGINE_SICUREZZA
    bit_totali = dimensione_sicura_mb * 8 * 1024 * 1024
    bitrate_totale_bps = bit_totali / durata_secondi
    bitrate_audio_bps = BITRATE_AUDIO_DEFAULT_KBPS * 1000
    bitrate_video_bps = bitrate_totale_bps - bitrate_audio_bps

    if bitrate_video_bps <= 0:
        print("Errore: il video è troppo breve per la dimensione target richiesta.")
        sys.exit(1)

    return max(int(bitrate_video_bps / 1000), 1)  # kbps, minimo 1 kbps


# ---------------------------------------------------------------------------
# Compressione
# ---------------------------------------------------------------------------

def comprimi_video(
    file_input,
    file_output=None,
    dimensione_target_mb=DIMENSIONE_TARGET_MB,
    forza_gpu=None,
):
    """
    Comprime il video così che il file di output sia <= dimensione_target_mb.

    Ritorna il percorso del file di output.
    """
    file_input = Path(file_input)
    if not file_input.is_file():
        print(f"Errore: file non trovato: {file_input}")
        sys.exit(1)

    if file_output is None:
        stelo = file_input.stem
        suffisso = file_input.suffix or ".mp4"
        file_output = file_input.with_name(f"{stelo}_compresso{suffisso}")
    else:
        file_output = Path(file_output)

    # Se l'input è già sotto la soglia, non serve fare nulla
    dimensione_attuale_mb = ottieni_dimensione_mb(file_input)
    if dimensione_attuale_mb <= dimensione_target_mb:
        print(
            f"Il file è già sotto la soglia ({dimensione_attuale_mb:.2f} MB <= "
            f"{dimensione_target_mb} MB). Nessuna compressione necessaria."
        )
        shutil.copy2(file_input, file_output)
        return file_output

    check_ffmpeg()

    # Scelta codec (CPU o GPU)
    codec_video, preset, usa_gpu = scegli_codec_video(forza_gpu)
    tipo = "GPU (NVIDIA NVENC)" if usa_gpu else "CPU (libx264)"
    print(f"Codifica      : {tipo}")

    durata = ottieni_durata(file_input)
    bitrate_video = calcola_bitrate_video(durata, dimensione_target_mb)

    print(f"File di input : {file_input}")
    print(f"Dimensione    : {dimensione_attuale_mb:.2f} MB")
    print(f"Durata        : {durata:.2f} s")
    print(f"Target        : <= {dimensione_target_mb} MB")
    print(f"Bitrate video : {bitrate_video} kbps")
    print(f"Bitrate audio : {BITRATE_AUDIO_DEFAULT_KBPS} kbps")
    print(f"Preset        : {preset}")
    print(f"Output        : {file_output}")
    print("-" * 60)

    # Usiamo un file temporaneo per l'output, poi lo spostiamo al posto giusto
    with tempfile.NamedTemporaryFile(
        suffix=file_output.suffix, delete=False
    ) as tmp:
        file_temporaneo = Path(tmp.name)

    comando = [
        "ffmpeg",
        "-y",                              # sovrascrive senza chiedere
        "-i", str(file_input),
        "-c:v", codec_video,
        "-preset", preset,
    ]

    if usa_gpu:
        # NVENC usa il rate-control VBR per rispettare il bitrate target
        comando += ["-rc", "vbr"]

    comando += [
        "-b:v", f"{bitrate_video}k",
        "-maxrate", f"{bitrate_video}k",
        "-bufsize", f"{bitrate_video * 2}k",
        "-c:a", CODEC_AUDIO,
        "-b:a", f"{BITRATE_AUDIO_DEFAULT_KBPS}k",
        "-movflags", "+faststart",
        str(file_temporaneo),
    ]

    esegui_comando(comando, "ffmpeg compressione")

    dimensione_output_mb = ottieni_dimensione_mb(file_temporaneo)
    print(f"Dimensione output: {dimensione_output_mb:.2f} MB")

    if dimensione_output_mb > dimensione_target_mb:
        print(
            "Avviso: il file supera ancora la soglia. "
            "Provo con un bitrate più basso (secondo passaggio)."
        )
        # Secondo tentativo con bitrate ridotto del 15%
        nuovo_bitrate = int(bitrate_video * 0.85)
        idx_bitrate = comando.index(f"{bitrate_video}k")
        comando[idx_bitrate] = f"{nuovo_bitrate}k"
        idx_maxrate = comando.index(f"{bitrate_video * 2}k") if f"{bitrate_video * 2}k" in comando else None
        if idx_maxrate is not None:
            comando[idx_maxrate] = f"{nuovo_bitrate * 2}k"
        esegui_comando(comando, "ffmpeg secondo passaggio")
        dimensione_output_mb = ottieni_dimensione_mb(file_temporaneo)
        print(f"Dimensione output (2° tentativo): {dimensione_output_mb:.2f} MB")

    # Sposta il temporaneo nella posizione finale
    shutil.move(str(file_temporaneo), str(file_output))

    print("-" * 60)
    print(f"Completato: {file_output} ({ottieni_dimensione_mb(file_output):.2f} MB)")
    return file_output


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Comprime un video portandolo sotto una dimensione target (default 180 MB)."
    )
    parser.add_argument(
        "input",
        help="Percorso del file video di input.",
    )
    parser.add_argument(
        "output",
        nargs="?",
        help="Percorso del file video di output (opzionale).",
    )
    parser.add_argument(
        "--dimensione",
        type=float,
        default=DIMENSIONE_TARGET_MB,
        help=f"Dimensione target in MB (default {DIMENSIONE_TARGET_MB}).",
    )
    gruppo_hw = parser.add_mutually_exclusive_group()
    gruppo_hw.add_argument(
        "--gpu",
        action="store_true",
        help="Forza l'uso della GPU (NVIDIA NVENC) se disponibile.",
    )
    gruppo_hw.add_argument(
        "--cpu",
        action="store_true",
        help="Forza l'uso della CPU (libx264).",
    )
    args = parser.parse_args()

    forza_gpu = None
    if args.gpu and args.cpu:
        print("Errore: non specificare contemporaneamente --gpu e --cpu.")
        sys.exit(1)
    if args.gpu:
        forza_gpu = True
    elif args.cpu:
        forza_gpu = False

    comprimi_video(args.input, args.output, args.dimensione, forza_gpu)


if __name__ == "__main__":
    main()

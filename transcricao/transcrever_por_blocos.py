#!/usr/bin/env python3
# transcreve_chunks_fw_sublime.py
#
# Requisitos:
#   - ffmpeg no PATH
#   - pip install -U faster-whisper tqdm
#
# Uso no Sublime:
#   Edita AUDIO_FILE e faz Build.

import os
import shutil
import subprocess
from pathlib import Path
from typing import List

from tqdm import tqdm
from faster_whisper import WhisperModel

# ====== EDITA AQUI ======
AUDIO_FILE = "exemplo.mp3"
OUTDIR = None
CHUNK_MIN = 5
MODEL_NAME = "large-v3-turbo"   # se não existir na tua versão, cai para large-v3
FALLBACK_MODEL = "large-v3"
DEVICE = "cpu"
COMPUTE_TYPE = "int8_float32"
CPU_THREADS = max(1, (os.cpu_count() or 2) - 1)
VAD_FILTER = True
# ========================


def run(cmd: List[str]) -> None:
    # Ler stdout/stderr como bytes para evitar UnicodeDecodeError no Windows
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        # tenta mostrar algo legível
        out = proc.stdout.decode("utf-8", errors="replace")
        err = proc.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(
            "Comando falhou:\n"
            f"{' '.join(cmd)}\n\n"
            f"STDOUT:\n{out}\n\nSTDERR:\n{err}"
        )


def ensure_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg não encontrado no PATH. Instala-o e tenta de novo.")


def convert_to_wav_16k_mono(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(src),
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(dst),
    ]
    run(cmd)


def split_wav_into_chunks(src_wav: Path, chunk_seconds: int, chunks_dir: Path) -> List[Path]:
    chunks_dir.mkdir(parents=True, exist_ok=True)
    out_pattern = str(chunks_dir / "chunk_%03d.wav")
    cmd = [
        "ffmpeg", "-y",
        "-i", str(src_wav),
        "-f", "segment",
        "-segment_time", str(chunk_seconds),
        "-reset_timestamps", "1",
        "-c", "copy",
        out_pattern,
    ]
    run(cmd)

    chunk_files = sorted(chunks_dir.glob("chunk_*.wav"))
    if not chunk_files:
        raise RuntimeError("Não foram gerados chunks. Verifica se o WAV convertido é válido.")
    return chunk_files


def make_model() -> WhisperModel:
    # Tenta MODEL_NAME; se falhar por nome inválido, usa FALLBACK_MODEL
    try:
        return WhisperModel(
            MODEL_NAME,
            device=DEVICE,
            compute_type=COMPUTE_TYPE,
            cpu_threads=CPU_THREADS,
        )
    except ValueError as e:
        msg = str(e)
        if "Invalid model size" in msg:
            print(f"[AVISO] Modelo '{MODEL_NAME}' não suportado pela tua versão de faster-whisper.")
            print(f"        A usar fallback: '{FALLBACK_MODEL}'.")
            return WhisperModel(
                FALLBACK_MODEL,
                device=DEVICE,
                compute_type=COMPUTE_TYPE,
                cpu_threads=CPU_THREADS,
            )
        raise


def transcribe_chunks(chunk_files: List[Path], txt_dir: Path) -> Path:
    txt_dir.mkdir(parents=True, exist_ok=True)
    model = make_model()

    full_path = txt_dir.parent / "transcript_full.txt"
    with full_path.open("w", encoding="utf-8") as full_out:
        for wav_path in tqdm(chunk_files, desc="Transcrever chunks"):
            out_txt = txt_dir / f"{wav_path.stem}.txt"

            segments, _info = model.transcribe(
                str(wav_path),
                vad_filter=VAD_FILTER,
                beam_size=5,
                temperature=0.0,
                condition_on_previous_text=True,
            )

            with out_txt.open("w", encoding="utf-8") as f:
                for seg in segments:
                    line = seg.text.strip()
                    if line:
                        f.write(line + "\n")

            full_out.write(f"\n===== {wav_path.name} =====\n")
            full_out.write(out_txt.read_text(encoding="utf-8"))

    return full_path


def main() -> None:
    ensure_ffmpeg()

    src = Path(AUDIO_FILE).expanduser().resolve()
    if not src.exists():
        raise FileNotFoundError(f"Não existe: {src}")

    outdir = Path(OUTDIR).expanduser().resolve() if OUTDIR else src.with_name(src.stem + "_asr")
    converted_dir = outdir / "00_converted"
    chunks_dir = outdir / "01_chunks"
    txt_dir = outdir / "02_txt"

    converted_wav = converted_dir / f"{src.stem}_16k_mono.wav"

    print(f"[1/3] Converter -> {converted_wav}")
    convert_to_wav_16k_mono(src, converted_wav)

    chunk_seconds = max(30, CHUNK_MIN * 60)
    print(f"[2/3] Dividir em chunks de {chunk_seconds}s -> {chunks_dir}")
    chunk_files = split_wav_into_chunks(converted_wav, chunk_seconds, chunks_dir)

    print(f"[3/3] Transcrever com {MODEL_NAME} -> {txt_dir}")
    full_txt = transcribe_chunks(chunk_files, txt_dir)

    print(f"OK: {full_txt}")
    print(f"Pasta: {outdir}")


if __name__ == "__main__":
    main()

import math, os, sys
from faster_whisper import WhisperModel
from tqdm import tqdm

# ficheiro de entrada
audio = sys.argv[1] if len(sys.argv) > 1 else "exemplo.wav"

# modelo large-v2 em CPU
model = WhisperModel(
    "large-v2",
    device="cpu",
    compute_type="int8_float32",   # mais estável em CPU
    cpu_threads=max(1, os.cpu_count() - 1)
)

segments, info = model.transcribe(
    audio,
    language="pt",
    task="transcribe",
    vad_filter=True,
    vad_parameters={"min_silence_duration_ms": 700},
    beam_size=5,
    patience=1.0,
    temperature=[0.0, 0.2, 0.4, 0.6],
    condition_on_previous_text=False,
    compression_ratio_threshold=2.2,
    no_speech_threshold=0.6,
    log_prob_threshold=-1.0
)

pbar = tqdm(total=math.ceil(info.duration), unit="s", desc="Transcrevendo")
last = 0.0
with open("output_DILIGE_11-06_large.txt", "w", encoding="utf-8") as f:
    for seg in segments:
        pbar.update(max(0, seg.end - last))
        last = seg.end
        line = seg.text.strip()
        print(f"[{seg.start:.2f}-{seg.end:.2f}] {line}")
        f.write(line + "\n")
pbar.close()

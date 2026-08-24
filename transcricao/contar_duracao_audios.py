from pathlib import Path
from collections import defaultdict
from mutagen import File as MutagenFile

# Extensões de áudio a considerar
AUDIO_EXTENSIONS = {
    ".mp3", ".wav", ".m4a", ".flac", ".ogg", ".wma", ".aac", ".opus", ".aiff", ".alac"
}

def format_seconds(total_seconds: float) -> str:
    total_seconds = int(round(total_seconds))
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def get_audio_duration(file_path: Path) -> float:
    try:
        audio = MutagenFile(file_path)
        if audio is not None and audio.info is not None:
            return float(audio.info.length)
    except Exception:
        pass
    return 0.0

def main():
    root = Path(__file__).resolve().parent

    audio_files = []
    total_duration = 0.0

    # Repetidos pelo nome completo (incluindo extensão)
    duplicates_full_name = defaultdict(list)

    # Repetidos pelo nome-base (sem extensão), apanhando formatos diferentes
    duplicates_stem = defaultdict(list)

    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS:
            audio_files.append(path)

            duration = get_audio_duration(path)
            total_duration += duration

            duplicates_full_name[path.name.lower()].append(path)
            duplicates_stem[path.stem.lower()].append(path)

    repeated_full_name = {
        name: paths
        for name, paths in duplicates_full_name.items()
        if len(paths) > 1
    }

    repeated_stem = {
        stem: paths
        for stem, paths in duplicates_stem.items()
        if len(paths) > 1
    }

    report_lines = []
    report_lines.append(f"Pasta analisada: {root}")
    report_lines.append("")
    report_lines.append(f"N.º de ficheiros de som: {len(audio_files)}")
    report_lines.append(f"Tempo total dos ficheiros de som: {format_seconds(total_duration)}")
    report_lines.append("")

    report_lines.append("=== FICHEIROS REPETIDOS PELO NOME COMPLETO ===")
    if repeated_full_name:
        for name, paths in sorted(repeated_full_name.items()):
            report_lines.append(f"\n{name}  ({len(paths)} ocorrências)")
            for p in paths:
                report_lines.append(f"  - {p}")
    else:
        report_lines.append("Nenhum.")

    report_lines.append("")
    report_lines.append("=== FICHEIROS COM O MESMO NOME-BASE (MESMO EM FORMATOS DIFERENTES) ===")
    if repeated_stem:
        for stem, paths in sorted(repeated_stem.items()):
            exts = sorted({p.suffix.lower() for p in paths})
            report_lines.append(f"\n{stem}  ({len(paths)} ocorrências | formatos: {', '.join(exts)})")
            for p in paths:
                report_lines.append(f"  - {p}")
    else:
        report_lines.append("Nenhum.")

    report_text = "\n".join(report_lines)

    print(report_text)

    output_file = root / "relatorio_audio.txt"
    output_file.write_text(report_text, encoding="utf-8")
    print(f"\nRelatório guardado em: {output_file}")

if __name__ == "__main__":
    main()
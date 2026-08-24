from pathlib import Path
import re
from docx import Document

# ====== CONFIG ======
DOCX_FILENAME = "exemplo.docx"   # <-- alterar
# Pontuação aceite como "antecedente de mas" (ajuste se quiser)
PUNCT = set(".?!;:,…—–-()[]{}\"'«»“”‘’/")

# ====================
WORD_RE = re.compile(r'(?<!\w)mas(?!\w)')  # "mas" como palavra inteira


def prev_nonspace_char(s: str, idx: int):
    """Devolve (char, posição) do caractere não-espaço mais próximo à esquerda de idx; ou (None, None)."""
    j = idx
    while j >= 0 and s[j].isspace():
        j -= 1
    if j < 0:
        return None, None
    return s[j], j


def make_excerpt(s: str, start: int, end: int, window: int = 45) -> str:
    a = max(0, start - window)
    b = min(len(s), end + window)
    left = ("…" if a > 0 else "")
    right = ("…" if b < len(s) else "")
    return f"{left}{s[a:b]}{right}"


def main():
    docx_path = Path(__file__).with_name(DOCX_FILENAME)
    if not docx_path.exists():
        raise FileNotFoundError(f"Não encontrei o ficheiro: {docx_path}")

    doc = Document(docx_path)

    findings = []
    for p_idx, p in enumerate(doc.paragraphs, start=1):
        text = p.text
        if not text:
            continue

        for m in WORD_RE.finditer(text):
            start, end = m.span()

            # Ignorar "Mas" (capitalizado)
            # (O regex apanha só "mas", mas deixo a verificação por segurança.)
            token = text[start:end]
            if token != "mas":
                continue

            prev_ch, _ = prev_nonspace_char(text, start - 1)
            preceded_by_punct = (prev_ch in PUNCT)

            if not preceded_by_punct:
                findings.append({
                    "paragraph": p_idx,
                    "position": start,
                    "prev_char": prev_ch,
                    "excerpt": make_excerpt(text, start, end),
                })

    if not findings:
        print("OK: não encontrei ocorrências de 'mas' (minúsculo) sem pontuação imediatamente antes.")
        return

    print(f"ENCONTRADO: {len(findings)} ocorrência(s) de 'mas' sem pontuação imediatamente antes:\n")
    for i, f in enumerate(findings, start=1):
        prev = f["prev_char"]
        prev_show = repr(prev) if prev is not None else "(início)"
        print(f"{i:>3}. Parágrafo {f['paragraph']} | pos {f['position']} | antes: {prev_show}")
        print(f"     {f['excerpt']}\n")


if __name__ == "__main__":
    main()

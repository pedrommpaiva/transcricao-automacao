import json
import urllib.parse
import urllib.request
from datetime import datetime
from docx import Document

# === AJUSTA ISTO ===
DOCX_PATH = "exemplo.docx"
OUT_TXT   = "relatorio.txt"

# LanguageTool local
LT_URL = "http://127.0.0.1:8010/v2/check"
LANG = "pt-PT"

# (Opcional) filtrar regras de estilo/wordiness
STYLE_PREFIXES = ("PT_WORDINESS_", "PT_STYLE_", "PT_REDUNDANCY_")


def docx_to_text_with_map(docx_path: str):
    """
    Extrai parágrafos do .docx para um texto único (separado por '\n').
    Devolve (text, para_starts, paras).
    """
    doc = Document(docx_path)
    paras = [p.text for p in doc.paragraphs]
    text = ""
    para_starts = []
    for i, t in enumerate(paras):
        para_starts.append(len(text))
        text += t
        if i != len(paras) - 1:
            text += "\n"
    return text, para_starts, paras


def post_to_languagetool(text: str) -> dict:
    data = urllib.parse.urlencode({"text": text, "language": LANG}).encode("utf-8")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # sem proxy
    req = urllib.request.Request(LT_URL, data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with opener.open(req, timeout=30) as resp:
        payload = resp.read().decode("utf-8")
    return json.loads(payload)


def offset_to_para_col(offset: int, para_starts: list[int], paras: list[str]):
    # Encontra o último parágrafo cujo start <= offset
    lo, hi = 0, len(para_starts) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if para_starts[mid] <= offset:
            lo = mid + 1
        else:
            hi = mid - 1
    para_idx = max(0, hi)
    col = offset - para_starts[para_idx] + 1  # 1-based
    # clamp (offset pode cair no '\n' entre parágrafos)
    if col < 1:
        col = 1
    if col > len(paras[para_idx]) + 1:
        col = len(paras[para_idx]) + 1
    return para_idx + 1, col  # 1-based


def main() -> int:
    try:
        text, para_starts, paras = docx_to_text_with_map(DOCX_PATH)
    except Exception as e:
        print(f"Erro a abrir DOCX: {DOCX_PATH}\n{e}")
        return 1

    # abre ficheiro de output (tee)
    f = open(OUT_TXT, "w", encoding="utf-8")

    def emit(s: str = ""):
        print(s)
        f.write(s + "\n")

    emit(f"Ficheiro: {DOCX_PATH}")
    emit(f"Relatório: {datetime.now().isoformat(timespec='seconds')}")
    emit("")

    if not text.strip():
        emit("DOCX sem texto (ou só espaços).")
        f.close()
        return 0

    # um único pedido (como no script que “funcionava bem”)
    try:
        obj = post_to_languagetool(text)
    except Exception as e:
        emit(f"Erro ao contactar LanguageTool em {LT_URL}:\n{e}")
        f.close()
        return 2

    matches = obj.get("matches", [])

    # filtrar regras de estilo (opcional)
    filtered = []
    for m in matches:
        rule_id = ((m.get("rule") or {}).get("id") or "")
        if rule_id.startswith(STYLE_PREFIXES):
            continue
        filtered.append(m)
    matches = filtered

    if not matches:
        emit("Sem sugestões.")
        f.close()
        return 0

    emit(f"{len(matches)} sugestão(ões):\n")

    for m in matches:
        off = int(m.get("offset", 0))
        length = int(m.get("length", 0))
        message = (m.get("message") or "").strip()
        rule_id = ((m.get("rule") or {}).get("id") or "")
        replacements = [r.get("value", "") for r in (m.get("replacements") or [])][:5]

        frag = text[off: off + length]
        pnum, col = offset_to_para_col(off, para_starts, paras)

        emit(f"Parágrafo {pnum}, col {col}  |  Regra: {rule_id}")
        emit(f"Trecho: {frag!r}")
        if message:
            emit(f"Nota:   {message}")
        if replacements:
            emit("Sugestões: " + ", ".join(replacements))
        emit("-" * 60)

    f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

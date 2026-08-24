# list_heading3.py
from collections import OrderedDict, Counter
from docx import Document

# >>> coloca aqui o nome do ficheiro .docx <<<
FILENAME = "exemplo.docx"

HEADING3_NAMES = {"Heading 3", "Título 3"}
HEADING3_IDS = {"Heading3"}

def iter_paragraphs(doc):
    for p in doc.paragraphs:
        yield p
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    yield p

def is_heading3(p):
    try:
        s = p.style
        return (
            (s and getattr(s, "style_id", "") in HEADING3_IDS)
            or (s and getattr(s, "name", "") in HEADING3_NAMES)
        )
    except Exception:
        return False

def main():
    doc = Document(FILENAME)
    h3_texts = [p.text.strip() for p in iter_paragraphs(doc) if is_heading3(p) and p.text.strip()]
    unique_in_order = list(OrderedDict.fromkeys(h3_texts))
    counts = Counter(h3_texts)

    print(f"Arquivo: {FILENAME}")
    print(f"Total de Heading 3: {len(h3_texts)}")
    print(f"Únicos: {len(unique_in_order)}\n")
    for t in unique_in_order:
        print(f"{t}\t({counts[t]})")

if __name__ == "__main__":
    main()

# track_changes_body_only_timestamp_boundary.py
# Extract grouped track changes from ALL .docx in folder, but ONLY from body-text paragraphs,
# and treat HH:MM:SS timestamps as HARD BOUNDARIES:
# - timestamps never appear in windows
# - windows do not cross a timestamp boundary
# - timestamp-only changes are ignored
# FIX: Timestamps are now REMOVED from the final CSV output windows

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
import xml.etree.ElementTree as ET
import csv

WINDOW_WORDS = 5
OUTPUT_CSV = "corrections_report_ALL.csv"

TS_RE = re.compile(r"(?<!\d)(?:\d\s*\d)\s*[:：﹕]\s*(?:\d\s*\d)\s*[:：﹕]\s*(?:\d\s*\d)(?!\d)")

TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+|\.{3}|…|[^\sA-Za-zÀ-ÖØ-öø-ÿ0-9_]", re.UNICODE)
WORD_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9_]+$", re.UNICODE)

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

HEADING_STYLE_RE = re.compile(r"^(heading|t[ií]tulo|titulo|title)\s*\d+$", re.IGNORECASE)
BODY_STYLE_WHITELIST = {
    "Normal", "normal",
    "Body Text", "BodyText", "body text",
    "Corpo de Texto", "CorpoDeTexto", "corpo de texto",
    "Texto do Corpo", "texto do corpo",
}

def get_paragraph_style_val(p: ET.Element) -> str | None:
    pPr = p.find("w:pPr", NS)
    if pPr is None:
        return None
    pStyle = pPr.find("w:pStyle", NS)
    if pStyle is None:
        return None
    return pStyle.attrib.get(f"{{{NS['w']}}}val")

def is_body_paragraph(p: ET.Element) -> bool:
    style = get_paragraph_style_val(p)
    if style is None:
        return True

    s = style.strip()
    if not s:
        return True

    s_norm = s.replace("_", " ").replace("-", " ").strip()
    s_compact = re.sub(r"\s+", " ", s_norm)
    s_no_space = re.sub(r"\s+", "", s_norm)

    if HEADING_STYLE_RE.match(s_compact) or HEADING_STYLE_RE.match(s_no_space):
        return False
    if s_no_space.lower().startswith("heading"):
        if re.fullmatch(r"heading\d+", s_no_space.lower()):
            return False
    if s_no_space.lower().startswith(("título", "titulo", "title")):
        if re.fullmatch(r"(t[ií]tulo|titulo|title)\d+", s_no_space.lower()):
            return False

    if s in BODY_STYLE_WHITELIST or s_compact in BODY_STYLE_WHITELIST:
        return True

    return True


@dataclass(frozen=True)
class Pos:
    seg: int
    word: int


@dataclass
class Stream:
    tokens: list[str]
    pos: list[Pos | None]
    seg_word_counts: dict[int, int]

    cur_seg: int
    cur_word: int

    def __init__(self) -> None:
        self.tokens = []
        self.pos = []
        self.seg_word_counts = {}
        self.cur_seg = 0
        self.cur_word = 0
        self.seg_word_counts[self.cur_seg] = 0

    def _new_segment(self) -> None:
        self.cur_seg += 1
        self.cur_word = 0
        self.seg_word_counts[self.cur_seg] = 0

    def add_text_with_timestamp_boundaries(self, text: str) -> None:
        if not text:
            return

        parts = TS_RE.split(text)
        matches = TS_RE.findall(text)

        for i, part in enumerate(parts):
            self._add_plain_text(part)
            if i < len(matches):
                self._new_segment()

    def _add_plain_text(self, text: str) -> None:
        """
        Add plain text to the stream.

        FIX: Word track changes frequently split a word across runs (e.g. 'p' + 'ilhas').
        If we tokenise fragments as separate WORD tokens, detokenize() will insert a space,
        producing 'p ilhas'. To prevent this, we detect when a WORD token immediately follows
        another WORD token *with no whitespace between them in the original text chunk* and
        glue it to the previous token instead of starting a new word.
        """
        if not text:
            return

        last_end = 0
        for m in TOKEN_RE.finditer(text):
            tok = m.group(0)
            gap = text[last_end:m.start()]
            has_space = any(ch.isspace() for ch in gap)

            if WORD_RE.match(tok):
                if (
                    not has_space
                    and self.tokens
                    and WORD_RE.match(self.tokens[-1])
                    and len(self.tokens[-1]) == 1
                    and self.pos[-1] is not None
                    and isinstance(self.pos[-1], Pos)
                    and self.pos[-1].seg == self.cur_seg
                    and self.pos[-1].word == self.cur_word
                ):
                    self.tokens[-1] += tok
                else:
                    self.cur_word += 1
                    self.seg_word_counts[self.cur_seg] = self.cur_word
                    self.tokens.append(tok)
                    self.pos.append(Pos(self.cur_seg, self.cur_word))
            else:
                self.tokens.append(tok)
                self.pos.append(Pos(self.cur_seg, self.cur_word) if self.cur_word > 0 else None)

            last_end = m.end()

    def window(self, center_start: Pos, center_end: Pos, window_words: int) -> str:
        if center_start.seg != center_end.seg:
            seg = center_start.seg
            start_w = max(1, center_start.word - window_words)
            end_w = center_start.word + window_words
        else:
            seg = center_start.seg
            start_w = max(1, center_start.word - window_words)
            end_w = center_end.word + window_words

        max_w = self.seg_word_counts.get(seg, 0)
        if max_w <= 0:
            return ""
        end_w = min(end_w, max_w)

        start_idx = None
        end_idx = None

        for i, p in enumerate(self.pos):
            if isinstance(p, Pos) and p.seg == seg and p.word >= start_w:
                start_idx = i
                break
        for i in range(len(self.pos) - 1, -1, -1):
            p = self.pos[i]
            if isinstance(p, Pos) and p.seg == seg and p.word <= end_w:
                end_idx = i
                break

        if start_idx is None or end_idx is None or start_idx > end_idx:
            return ""

        # ===========================
        # FIX: Remove timestamps from the window tokens before detokenizing
        # ===========================
        window_tokens = self.tokens[start_idx:end_idx + 1]
        filtered_tokens = []
        i = 0
        while i < len(window_tokens):
            # Check if this token starts a timestamp pattern
            if i + 4 < len(window_tokens):
                # Try to match: digit(s) : digit(s) : digit(s)
                candidate = "".join(window_tokens[i:i+5])
                if TS_RE.search(candidate):
                    # Skip these tokens
                    i += 5
                    continue
            filtered_tokens.append(window_tokens[i])
            i += 1

        return detokenize(filtered_tokens)


@dataclass
class Anchor:
    before_pos: Pos
    after_pos: Pos
    kind: str  # I / D / M


def detokenize(tokens: list[str]) -> str:
    if not tokens:
        return ""
    no_space_before = {".", ",", ";", ":", "!", "?", "…", ")", "]", "}", "%"}
    no_space_after = {"(", "[", "{", "«", '"', "'"}

    out = []
    prev = ""
    for t in tokens:
        if not out:
            out.append(t)
        else:
            if t in no_space_before or (t == "." and prev == "."):
                out.append(t)
            elif prev in no_space_after:
                out.append(t)
            else:
                out.append(" " + t)
        prev = t

    s = "".join(out)
    s = re.sub(r"\s+", " ", s).strip()
    # Glue hyphen between letters (fixes 'recolhê - las' -> 'recolhê-las')
    s = re.sub(r"([A-Za-zÀ-ÖØ-öø-ÿ])\s*-\s*([A-Za-zÀ-ÖØ-öø-ÿ])", r"\1-\2", s)
    
    # ===========================
    # FIX: Final cleanup - remove any remaining timestamps
    # ===========================
    s = TS_RE.sub("", s)
    s = re.sub(r"\s+", " ", s).strip()
    
    return s


def iter_paragraph_nodes(root: ET.Element):
    yield from root.findall(".//w:p", NS)


def extract_text_from_change(change_elem: ET.Element, del_mode: bool) -> str:
    if del_mode:
        texts = [t.text or "" for t in change_elem.findall(".//w:delText", NS)]
    else:
        texts = [t.text or "" for t in change_elem.findall(".//w:t", NS)]

    if change_elem.find(".//w:tab", NS) is not None:
        texts.append(" ")

    return "".join(texts)


def is_timestamp_only(s: str) -> bool:
    """Return True if the string contains only a HH:MM:SS timestamp (plus whitespace/brackets/punct)."""
    if not s or not s.strip():
        return True

    cleaned = s.strip()

    # Common wrappers around timestamps in transcripts: [00:12:34], (00:12:34)
    cleaned = cleaned.strip("[](){}")

    # Fast path: pure timestamp (allow internal spaces like '0 0 : 1 2 : 3 4')
    if TS_RE.fullmatch(cleaned):
        return True

    # General path: if removing timestamps + trivial punct leaves nothing, treat as timestamp-only
    t = TS_RE.sub(" ", s)
    t = re.sub(r"[\s\-\–\—\":;,.()_\[\]{}]+", "", t)
    
    # NEW: If only digits and colons remain, it's likely a timestamp fragment
    if re.fullmatch(r"\d+", t):
        return True
    
    return t == ""


def is_within_timestamp(change_text: str, paragraph_context: str) -> bool:
    """
    Check if a change is part of a timestamp by looking at the surrounding context.
    Returns True if the change appears to be modifying digits within a HH:MM:SS pattern.
    """
    if not change_text or not change_text.strip():
        return False
    
    # If the change is only digits or colons, check if it's near a timestamp pattern
    cleaned = re.sub(r"[\s\-\–\—\[\]{}()]+", "", change_text)
    if re.fullmatch(r"[\d:]+", cleaned):
        # Look for timestamp patterns in the paragraph context
        # If we find timestamps, assume single digit changes are part of them
        if TS_RE.search(paragraph_context):
            return True
    
    return False


def paragraph_to_streams_and_anchors(p: ET.Element) -> tuple[Stream, Stream, list[Anchor]]:
    before = Stream()
    after = Stream()
    anchors: list[Anchor] = []

    def add_run_text(run_elem: ET.Element, to_before: bool, to_after: bool, del_mode: bool = False):
        if del_mode:
            texts = [t.text or "" for t in run_elem.findall(".//w:delText", NS)]
        else:
            texts = [t.text or "" for t in run_elem.findall(".//w:t", NS)]
        if run_elem.find(".//w:tab", NS) is not None:
            texts.append(" ")
        joined = "".join(texts)
        if to_before:
            before.add_text_with_timestamp_boundaries(joined)
        if to_after:
            after.add_text_with_timestamp_boundaries(joined)

    # NEW: Extract all paragraph text to check context
    para_text = "".join(p.itertext())

    for child in list(p):
        tag = child.tag

        if tag.endswith("}ins"):
            ins_text = extract_text_from_change(child, del_mode=False)
            # Check if change is timestamp-only OR if it's in a timestamp context
            if is_timestamp_only(ins_text) or is_within_timestamp(ins_text, para_text):
                continue

            anchors.append(Anchor(
                before_pos=Pos(before.cur_seg, before.cur_word),
                after_pos=Pos(after.cur_seg, after.cur_word),
                kind="I"
            ))
            for r in child.findall(".//w:r", NS):
                add_run_text(r, to_before=False, to_after=True, del_mode=False)

        elif tag.endswith("}del"):
            del_text = extract_text_from_change(child, del_mode=True)
            # Check if change is timestamp-only OR if it's in a timestamp context
            if is_timestamp_only(del_text) or is_within_timestamp(del_text, para_text):
                continue

            anchors.append(Anchor(
                before_pos=Pos(before.cur_seg, before.cur_word),
                after_pos=Pos(after.cur_seg, after.cur_word),
                kind="D"
            ))
            for r in child.findall(".//w:r", NS):
                add_run_text(r, to_before=True, to_after=False, del_mode=True)

        else:
            if tag.endswith("}r"):
                add_run_text(child, to_before=True, to_after=True, del_mode=False)
            else:
                for r in child.findall(".//w:r", NS):
                    add_run_text(r, to_before=True, to_after=True, del_mode=False)

    if anchors:
        merged: list[Anchor] = []
        for a in anchors:
            if merged and a.before_pos == merged[-1].before_pos and a.after_pos == merged[-1].after_pos:
                merged[-1].kind = "M"
            else:
                merged.append(a)
        anchors = merged

    return before, after, anchors


def group_anchors(anchors: list[Anchor], distance_words: int) -> list[list[Anchor]]:
    if not anchors:
        return []

    anchors_sorted = sorted(anchors, key=lambda a: (a.after_pos.seg, a.after_pos.word))
    groups: list[list[Anchor]] = []
    current = [anchors_sorted[0]]

    for a in anchors_sorted[1:]:
        prev = current[-1]
        same_seg = (a.after_pos.seg == prev.after_pos.seg)
        close = (a.after_pos.word - prev.after_pos.word) <= distance_words
        if same_seg and close:
            current.append(a)
        else:
            groups.append(current)
            current = [a]
    groups.append(current)
    return groups


def extract_rows_from_docx(docx_path: Path, global_instance_start: int) -> tuple[list[dict], int]:
    try:
        with zipfile.ZipFile(docx_path, "r") as z:
            xml_bytes = z.read("word/document.xml")
    except Exception:
        return [], global_instance_start

    root = ET.fromstring(xml_bytes)

    rows: list[dict] = []
    global_instance_id = global_instance_start
    per_doc_instance_id = 0

    for para_index, p in enumerate(iter_paragraph_nodes(root), start=1):
        if not is_body_paragraph(p):
            continue

        before_stream, after_stream, anchors = paragraph_to_streams_and_anchors(p)
        if not anchors:
            continue

        groups = group_anchors(anchors, distance_words=WINDOW_WORDS)

        for g in groups:
            global_instance_id += 1
            per_doc_instance_id += 1

            seg_b = g[0].before_pos.seg
            seg_a = g[0].after_pos.seg

            min_before = Pos(seg_b, min(a.before_pos.word for a in g))
            max_before = Pos(seg_b, max(a.before_pos.word for a in g))
            min_after  = Pos(seg_a, min(a.after_pos.word for a in g))
            max_after  = Pos(seg_a, max(a.after_pos.word for a in g))

            before_win = before_stream.window(min_before, max_before, WINDOW_WORDS)
            after_win  = after_stream.window(min_after,  max_after,  WINDOW_WORDS)

            kinds = "".join(sorted({a.kind for a in g}))
            rows.append({
                "docx": docx_path.name,
                "global_instance_id": global_instance_id,
                "doc_instance_id": per_doc_instance_id,
                "paragraph_index": para_index,
                "n_changes": len(g),
                "kinds": kinds,
                "before_window": before_win,
                "after_window": after_win,
            })

    return rows, global_instance_id


def main():
    base_dir = Path(__file__).resolve().parent
    docx_files = sorted([p for p in base_dir.glob("*.docx") if not p.name.startswith("~$")])

    if not docx_files:
        print("No .docx files found in the script folder.")
        return

    all_rows: list[dict] = []
    global_id = 0

    for docx_path in docx_files:
        rows, global_id = extract_rows_from_docx(docx_path, global_instance_start=global_id)
        all_rows.extend(rows)
        print(f"{docx_path.name}: {len(rows)} instances")

    out_path = base_dir / OUTPUT_CSV
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "docx",
                "global_instance_id",
                "doc_instance_id",
                "paragraph_index",
                "n_changes",
                "kinds",
                "before_window",
                "after_window",
            ],
        )
        w.writeheader()
        w.writerows(all_rows)

    print(f"\nProcessed files: {len(docx_files)}")
    print(f"Total instances: {len(all_rows)}")
    print(f"Wrote: {out_path}")


if __name__ == "__main__":
    main()
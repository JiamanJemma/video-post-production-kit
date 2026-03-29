#!/usr/bin/env python3
"""
SRT subtitle optimization helper

1. Fixes common Whisper speech recognition errors
2. Segments lines to max N characters (default: 13)
3. Preserves English words intact (won't split "NotebookLM")

⚠️ This is a helper tool. Always review output for semantic completeness.
   Automated segmentation can't understand context — use LLM for final pass.
"""
import re
import sys


# ── Typo corrections (extend as needed) ──────────────
TYPOS = {
    # Add your own Whisper error patterns here
    # "wrong": "correct",
}


def parse_srt(text):
    entries = []
    blocks = re.split(r'\n\n+', text.strip())
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) < 3:
            continue
        m = re.match(
            r'(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})',
            lines[1]
        )
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0]*3600000 + g[1]*60000 + g[2]*1000 + g[3]
        e = g[4]*3600000 + g[5]*60000 + g[6]*1000 + g[7]
        t = re.sub(r'\s+', '', ' '.join(lines[2:]).strip())
        entries.append((s, e, t))
    return entries


def ms_to_srt(ms):
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def tokenize(text):
    """Split: Chinese chars individually, English/digits as whole words"""
    tokens = []
    i = 0
    while i < len(text):
        if re.match(r'[a-zA-Z0-9]', text[i]):
            j = i
            while j < len(text) and re.match(r'[a-zA-Z0-9._\-]', text[j]):
                j += 1
            tokens.append(text[i:j])
            i = j
        else:
            tokens.append(text[i])
            i += 1
    return tokens


def smart_split(tokens, max_chars=13):
    chunks = []
    current = ""
    for tok in tokens:
        if len(current) + len(tok) > max_chars:
            if current:
                chunks.append(current)
            current = tok
        else:
            current += tok
    if current:
        chunks.append(current)

    # Merge tiny trailing fragments
    merged = []
    for c in chunks:
        if merged and len(c) <= 3 and len(merged[-1]) + len(c) <= max_chars + 3:
            merged[-1] += c
        else:
            merged.append(c)
    return merged


def process(input_path, output_path, max_chars=13):
    with open(input_path, 'r') as f:
        raw = f.read()

    entries = parse_srt(raw)

    # Fix typos
    fixed = []
    for s, e, t in entries:
        for k, v in TYPOS.items():
            t = t.replace(k, v)
        fixed.append((s, e, t))

    # Segment
    out = []
    for start_ms, end_ms, text in fixed:
        tokens = tokenize(text)
        chunks = smart_split(tokens, max_chars)
        if len(chunks) == 1:
            out.append((start_ms, end_ms, chunks[0]))
        else:
            total_chars = sum(len(c) for c in chunks)
            duration = end_ms - start_ms
            cursor = start_ms
            for chunk in chunks:
                chunk_dur = int(duration * len(chunk) / total_chars)
                chunk_end = min(cursor + chunk_dur, end_ms)
                out.append((cursor, chunk_end, chunk))
                cursor = chunk_end

    with open(output_path, 'w') as f:
        for i, (s, e, t) in enumerate(out, 1):
            f.write(f"{i}\n{ms_to_srt(s)} --> {ms_to_srt(e)}\n{t}\n\n")

    print(f"✅ Generated {len(out)} subtitles → {output_path}")

    over = [(i+1, t) for i, (_, _, t) in enumerate(out) if len(t) > 15]
    if over:
        print(f"⚠️ Lines over 15 chars ({len(over)}):")
        for idx, t in over:
            print(f"  [{idx}] {t} ({len(t)} chars)")
    print("\n⚠️ Please review for semantic completeness!")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"Usage: python3 {sys.argv[0]} <input.srt> <output.srt> [max_chars=13]")
        sys.exit(1)
    mc = int(sys.argv[3]) if len(sys.argv) > 3 else 13
    process(sys.argv[1], sys.argv[2], mc)

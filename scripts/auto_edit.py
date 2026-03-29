#!/usr/bin/env python3
"""
Auto-edit script template: silence removal + multi-track sync trimming
For: talking-head + screen-recording tutorial videos

Edit the [CONFIG] section before running.
"""
import re
import subprocess
import os

# ── [CONFIG] Edit these ──────────────────────────────
BASE_DIR = "/path/to/footage"                           # ← your footage directory
OUT_DIR = BASE_DIR
CAM_FILE = os.path.join(BASE_DIR, "cam.MOV")            # ← talking-head file
SCREEN_FILE = os.path.join(BASE_DIR, "screen.mp4")      # ← screen recording

# Silence removal params
MIN_SILENCE_TO_CUT = 2.0   # Only cut silences > 2s
PADDING = 0.30              # 0.3s buffer at cut boundaries

# Manual cuts: retakes or bad segments (start_sec, end_sec)
DELETE_RANGES = [
    # (0.0, 77.4),     # Example: delete first retake
]

# Audio alignment offset (screen starts X seconds after camera)
SCREEN_OFFSET = 0.0    # ← set to your actual offset


# ── Step 1: Silence Detection ────────────────────────
silence_file = os.path.join(OUT_DIR, "silence_raw.txt")

if not os.path.exists(silence_file):
    print("📋 Step 1: Detecting silence...")
    cmd = [
        "ffmpeg", "-i", CAM_FILE,
        "-af", "silencedetect=noise=-30dB:d=0.5",
        "-f", "null", "-"
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    with open(silence_file, "w") as f:
        f.write(proc.stderr)
    print(f"   ✅ Silence data saved: {silence_file}")
else:
    print("📋 Step 1: Using existing silence data")

with open(silence_file) as f:
    raw = f.read()

starts = [float(m) for m in re.findall(r'silence_start: ([\d.]+)', raw)]
ends_dur = re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', raw)

silences = []
for i, (end, dur) in enumerate(ends_dur):
    s = starts[i] if i < len(starts) else float(end) - float(dur)
    silences.append((s, float(end), float(dur)))

print(f"   Found {len(silences)} silence segments")


# ── Step 2: Get Duration ─────────────────────────────
def get_duration(filepath):
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", filepath],
        capture_output=True, text=True
    )
    return float(r.stdout.strip())

total_duration = get_duration(CAM_FILE)
print(f"   Camera duration: {total_duration:.1f}s")


# ── Step 3: Calculate Keep Segments ──────────────────
print("✂️  Step 3: Calculating segments to keep...")

big_silences = [(s, e) for s, e, d in silences if d > MIN_SILENCE_TO_CUT]
all_cuts = DELETE_RANGES + big_silences
all_cuts.sort(key=lambda x: x[0])

merged_cuts = []
for start, end in all_cuts:
    if merged_cuts and start <= merged_cuts[-1][1]:
        merged_cuts[-1] = (merged_cuts[-1][0], max(merged_cuts[-1][1], end))
    else:
        merged_cuts.append((start, end))

keep_segments = []
prev_end = 0.0
for cut_start, cut_end in merged_cuts:
    actual_cut_start = cut_start + PADDING
    actual_cut_end = cut_end - PADDING
    if actual_cut_start > prev_end + 0.05:
        keep_segments.append((prev_end, actual_cut_start))
    prev_end = actual_cut_end

if prev_end < total_duration:
    keep_segments.append((prev_end, total_duration))

final_segments = [keep_segments[0]]
for seg in keep_segments[1:]:
    if seg[0] - final_segments[-1][1] < 0.1:
        final_segments[-1] = (final_segments[-1][0], seg[1])
    else:
        final_segments.append(seg)

total_kept = sum(e - s for s, e in final_segments)
print(f"   Keep segments: {len(final_segments)}")
print(f"   Kept duration: {total_kept:.1f}s ({total_kept/60:.1f}min)")
print(f"   Cut duration: {total_duration - total_kept:.1f}s")


# ── Step 4: Build FFmpeg Filters ─────────────────────
def build_trim_filter(segments, has_audio=True):
    """Precise mode using trim+atrim+concat (DO NOT use -ss -to)"""
    vparts, aparts = [], []
    for i, (s, e) in enumerate(segments):
        vparts.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{i}];")
        if has_audio:
            aparts.append(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS[a{i}];")
    n = len(segments)
    if has_audio:
        concat_in = "".join(f"[v{i}][a{i}]" for i in range(n))
        concat = f"{concat_in}concat=n={n}:v=1:a=1[outv][outa]"
        return "\n".join(vparts + aparts) + "\n" + concat
    else:
        concat_in = "".join(f"[v{i}]" for i in range(n))
        concat = f"{concat_in}concat=n={n}:v=1:a=0[outv]"
        return "\n".join(vparts) + "\n" + concat


screen_total_dur = get_duration(SCREEN_FILE)
screen_segments = []
for s, e in final_segments:
    ss = s - SCREEN_OFFSET
    se = e - SCREEN_OFFSET
    if se <= 0 or ss >= screen_total_dur:
        continue
    ss = max(0.0, ss)
    se = min(se, screen_total_dur)
    if se - ss > 0.05:
        screen_segments.append((ss, se))


# ── Step 5: Execute ──────────────────────────────────
cam_out = os.path.join(OUT_DIR, "cam_clean.mp4")
screen_out = os.path.join(OUT_DIR, "screen_clean.mp4")

print(f"\n🎥 Step 5a: Cutting camera...")
cam_filter = build_trim_filter(final_segments, has_audio=True)
cam_cmd = [
    "ffmpeg", "-y", "-i", CAM_FILE,
    "-filter_complex", cam_filter,
    "-map", "[outv]", "-map", "[outa]",
    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
    "-c:a", "aac", "-b:a", "192k", "-r", "30",
    cam_out
]
proc = subprocess.run(cam_cmd, capture_output=True, text=True)
if proc.returncode == 0:
    print(f"   ✅ Camera done! Duration: {get_duration(cam_out):.1f}s")
else:
    print(f"   ❌ Camera failed: {proc.stderr[-300:]}")

print(f"\n🖥️  Step 5b: Cutting screen...")
screen_filter = build_trim_filter(screen_segments, has_audio=True)
screen_cmd = [
    "ffmpeg", "-y", "-i", SCREEN_FILE,
    "-filter_complex", screen_filter,
    "-map", "[outv]", "-map", "[outa]",
    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
    "-c:a", "aac", "-b:a", "192k", "-r", "30",
    screen_out
]
proc = subprocess.run(screen_cmd, capture_output=True, text=True)
if proc.returncode != 0:
    print("   ⚠️ Screen may have no audio, trying video-only...")
    screen_filter_vo = build_trim_filter(screen_segments, has_audio=False)
    screen_cmd_vo = [
        "ffmpeg", "-y", "-i", SCREEN_FILE,
        "-filter_complex", screen_filter_vo,
        "-map", "[outv]",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-r", "30", "-an", screen_out
    ]
    proc = subprocess.run(screen_cmd_vo, capture_output=True, text=True)

if proc.returncode == 0:
    print(f"   ✅ Screen done! Duration: {get_duration(screen_out):.1f}s")
else:
    print(f"   ❌ Screen failed: {proc.stderr[-300:]}")


# ── Step 6: Audio Volume Boost ───────────────────────
print(f"\n🔊 Step 6: Boosting audio...")
louder_out = os.path.join(OUT_DIR, "cam_clean_louder.mp4")
loud_cmd = [
    "ffmpeg", "-y", "-i", cam_out,
    "-af", "volume=10",     # +20dB — adjust for your mic
    "-c:v", "copy",
    louder_out
]
proc = subprocess.run(loud_cmd, capture_output=True, text=True)
if proc.returncode == 0:
    print(f"   ✅ Audio boosted: {louder_out}")
else:
    print(f"   ❌ Boost failed: {proc.stderr[-300:]}")


print("\n🎉 Done!")
print(f"   Camera: {cam_out}")
print(f"   Camera (louder): {louder_out}")
print(f"   Screen: {screen_out}")
print(f"\n📝 Next: Generate subtitles:")
print(f"   whisper {louder_out} --model medium --language zh --output_format srt")

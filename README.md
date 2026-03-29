# 🎬 Video Post-Production Kit

A complete toolkit for post-producing **talking-head + screen-recording** tutorial videos.

Automates the tedious parts: silence removal, multi-track sync, subtitle generation, and visual composition — so you can focus on content.

## Pipeline (9 Phases)

```
Record talking-head + screen capture → Put in folder
      ↓
Phase 1: AI analyzes footage, proposes edit plan
      ↓
Phase 2: FFmpeg rough cut (silence removal, audio sync, volume normalization)
      ↓
Phase 3: Whisper subtitle generation
      ↓
Phase 4: Fine editing driven by waveform + subtitles
      ↓
Phase 5: AI subtitle optimization (typo correction + semantic segmentation)
      ↓
Phase 6: Remotion visual composition (PiP, B-roll overlays, animated subtitles)
      ↓
Phase 7: Auto-generate progress bar chapter nodes
      ↓
Phase 8: Review adjustments → Render export
      ↓
Phase 9: Multi-platform copy generation
```

## Quick Start

### 1. Rough Cut

```bash
# Edit the config section in auto_edit.py first
python3 scripts/auto_edit.py
```

This will:
- Detect silences (>2s) in your talking-head audio
- Calculate audio offset between camera and screen recording
- Trim both tracks in sync using `trim+atrim+concat` filters
- Boost audio volume

### 2. Generate Subtitles

```bash
whisper cam_clean_louder.mp4 --model medium --language zh --output_format srt
```

### 3. Optimize Subtitles

```bash
python3 scripts/format_srt.py input.srt output.srt 13
```

This does rough segmentation (max 13 chars per line). For best results, review the output manually for semantic completeness.

### 4. Remotion Composition

Copy `templates/remotion-pip-layout.tsx` into your Remotion project and customize:
- `TIMELINE` — when to switch between full-screen and PiP
- `BROLL_POPUPS` — overlay cards at key moments
- `SRT_FILE` / `CAM_FILE` / `SCREEN_FILE` — your media files

## File Structure

```
├── SKILL.md                          # Full workflow documentation
├── scripts/
│   ├── auto_edit.py                  # Rough cut: silence detection + multi-track sync
│   └── format_srt.py                 # Subtitle helper: typo fix + segmentation
└── templates/
    └── remotion-pip-layout.tsx        # Remotion template: PiP + B-roll + subtitles
```

## Key Gotchas

- **Must use `trim+atrim+concat`** for cutting, NOT `-ss -to` (causes A/V desync)
- **Use Whisper `medium` model** for Chinese — `small` has too many errors
- **Subtitle segmentation can't be fully automated** — English words get split, semantics break mid-sentence
- **Remotion render mode doesn't follow symlinks** — use real files in `public/`
- **Audio gain must be done in FFmpeg** — Remotion's `volume` prop doesn't work in all players

## Tech Stack

- **FFmpeg** — silence detection, multi-track sync, audio boost
- **Whisper** — speech-to-text (medium model)
- **Remotion** — React-based video composition
- **Python** — automation scripts

## Customization

This is a **framework** — customize it for your content:

1. Replace the B-roll images with your own brand assets
2. Adjust `MIN_SILENCE_TO_CUT` and `PADDING` for your speaking style
3. Modify the Remotion template colors and layout ratios
4. Add your platform-specific publishing rules

## License

MIT

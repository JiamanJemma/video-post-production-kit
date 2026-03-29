---
name: video-post-production-kit
description: Video post-production toolkit for talking-head + screen-recording tutorial videos.
---

# Video Post-Production Kit

## Complete Pipeline (9 Phases)

### Phase 1: AI Edit Plan

Analyze raw footage and propose an edit plan:
- Silence detection results
- Audio offset calculation
- Suggested cuts
- Estimated final duration

**Wait for user confirmation before executing.**

### Phase 2: FFmpeg Rough Cut

1. Silence detection: `silencedetect=noise=-30dB:d=0.5`
2. Audio sync via waveform cross-correlation
3. Multi-track trim using `trim+atrim+concat` (NOT `-ss -to`)
4. Volume normalization

Key parameters:
- `MIN_SILENCE_TO_CUT`: 2.0s (adjust for speaking speed)
- `PADDING`: 0.30s (buffer at cut boundaries)
- `DELETE_RANGES`: manual marking for retakes

### Phase 3: Whisper Subtitles

```bash
whisper cam_clean_louder.mp4 --model medium --language zh --output_format srt
```

Use `medium` model — `small` has too many errors for Chinese.

### Phase 4: Fine Editing (Waveform + Subtitle Driven)

Goal: improve viewer experience, eliminate stuttering
- Analyze audio waveforms for unnatural pauses
- Cross-reference subtitle timestamps for pacing
- Re-cut with precise split points

### Phase 5: AI Subtitle Optimization

Use LLM API for:
1. **Typo correction** — auto-detect speech recognition errors
2. **Semantic segmentation** — max 13 Chinese characters per line, preserve English words intact, maintain sentence completeness

### Phase 6: Remotion Composition

Layout system:
- `camera-full`: talking head fills screen
- `pip`: 66% screen recording + 28% camera thumbnail
- Spring-animated transitions

B-roll overlays:
- Frosted glass cards + mascot
- Auto-positioned based on layout mode
- Timing auto-calibrated from subtitle content

Subtitle animation:
- Per-character fade-in + rise + scale
- Glow effect on appearance

### Phase 7: Progress Bar Nodes

Auto-generate chapter markers from:
- B-roll popup timestamps
- Subtitle topic transitions

### Phase 8: Review → Render

```bash
npx remotion render CompositionName --codec h264 --crf 18
```

### Phase 9: Multi-Platform Copy

Generate platform-specific titles, descriptions, and tags.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| A/V desync | Use `trim+atrim+concat`, not `-ss -to` |
| Low audio | FFmpeg `volume=10`, not Remotion volume prop |
| Render 404 | Replace symlinks with real files in `public/` |
| Subtitle split errors | Use LLM for semantic segmentation |

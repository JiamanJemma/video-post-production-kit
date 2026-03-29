/**
 * Remotion PiP + B-roll + Subtitle Animation Template
 *
 * For: talking-head + screen-recording tutorial videos
 *
 * Usage:
 * 1. Copy to your Remotion project src/ directory
 * 2. Edit the [CONFIG] section constants
 * 3. Place your media in public/
 * 4. Register the composition in Root.tsx
 *
 * Dependencies:
 *   npm install @remotion/captions
 */
import React, { useState, useEffect, useCallback } from "react";
import {
  AbsoluteFill,
  useCurrentFrame,
  useVideoConfig,
  spring,
  interpolate,
  staticFile,
  Video,
  Img,
  useDelayRender,
} from "remotion";
import { parseSrt } from "@remotion/captions";
import type { Caption } from "@remotion/captions";

// ══════════════════════════════════════════════════════
// [CONFIG] — Customize for your video
// ══════════════════════════════════════════════════════

/** Total duration in frames = seconds × fps */
const TOTAL_DURATION = 214 * 30;

/** Frame where summary segment begins (screen fades out) */
const SUMMARY_START = 6240;

/** Subtitle file in public/ */
const SRT_FILE = "subtitles.srt";

/** Camera video in public/ */
const CAM_FILE = "cam_clean_louder.mp4";

/** Screen recording in public/ */
const SCREEN_FILE = "screen_clean.mp4";

/** Font family */
const FONT = "'PingFang SC', 'Noto Sans SC', sans-serif";

// ══════════════════════════════════════════════════════
// B-roll popup config
// ══════════════════════════════════════════════════════

interface BRollPopup {
  frame: number;
  duration: number;
  emoji: string;
  text: string;
  image?: string;  // optional mascot/icon in public/
}

const BROLL_POPUPS: BRollPopup[] = [
  // Add your own popups here
  // { frame: 480, duration: 90, emoji: "📋", text: "Import Sources" },
];

// ══════════════════════════════════════════════════════
// Layout timeline: full-screen ↔ PiP switching
// ══════════════════════════════════════════════════════

type LayoutState = "camera-full" | "pip";

const TIMELINE: { frame: number; layout: LayoutState }[] = [
  { frame: 0, layout: "camera-full" },
  // { frame: 330, layout: "pip" },
  // Add your own layout switches
];

// ══════════════════════════════════════════════════════
// Component
// ══════════════════════════════════════════════════════

export const TutorialVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // --- Subtitle parsing ---
  const [captions, setCaptions] = useState<Caption[] | null>(null);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender());

  const fetchCaptions = useCallback(async () => {
    try {
      const response = await fetch(staticFile(SRT_FILE));
      const text = await response.text();
      const { captions: parsed } = parseSrt({ input: text });
      setCaptions(parsed);
      continueRender(handle);
    } catch (e) {
      cancelRender(e);
    }
  }, [continueRender, cancelRender, handle]);

  useEffect(() => { fetchCaptions(); }, [fetchCaptions]);

  // --- Layout calculation ---
  let currentIdx = 0;
  for (let i = TIMELINE.length - 1; i >= 0; i--) {
    if (frame >= TIMELINE[i].frame) { currentIdx = i; break; }
  }

  const currentLayout = TIMELINE[currentIdx].layout;
  let pipness = currentLayout === "pip" ? 1 : 0;

  if (currentIdx > 0) {
    const s = spring({
      frame: frame - TIMELINE[currentIdx].frame,
      fps,
      config: { damping: 20, mass: 1.2, stiffness: 80 },
    });
    const prev = TIMELINE[currentIdx - 1].layout;
    if (currentLayout === "pip" && prev !== "pip") {
      pipness = interpolate(s, [0, 1], [0, 1]);
    } else if (currentLayout === "camera-full" && prev !== "camera-full") {
      pipness = interpolate(s, [0, 1], [1, 0]);
    }
  }

  const camWidth = interpolate(pipness, [0, 1], [100, 28]);
  const camRight = interpolate(pipness, [0, 1], [0, 2]);

  const isSummary = frame >= SUMMARY_START;
  const screenOp = isSummary
    ? interpolate(frame, [SUMMARY_START, SUMMARY_START + 20], [1, 0],
        { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
    : interpolate(pipness, [0, 0.4], [0, 1], { extrapolateRight: "clamp" });
  const screenScale = interpolate(pipness, [0, 1], [0.95, 1]);

  const activePopup = BROLL_POPUPS.find(
    (p) => frame >= p.frame && frame < p.frame + p.duration
  );

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#000" }}>
      <AbsoluteFill style={{
        background: "linear-gradient(135deg, #0f0c29 0%, #1a1145 40%, #24243e 100%)",
      }}>
        {/* Screen recording */}
        <AbsoluteFill style={{
          justifyContent: "flex-start", alignItems: "flex-start",
          paddingLeft: "3%", paddingTop: "8%",
          opacity: screenOp, transform: `scale(${screenScale})`,
        }}>
          <div style={{
            width: "66%", aspectRatio: "16 / 9",
            borderRadius: 20, overflow: "hidden",
            boxShadow: "0 20px 60px rgba(0,0,0,0.5)",
            border: "3px solid rgba(255,255,255,0.15)",
          }}>
            <Video src={staticFile(SCREEN_FILE)} muted
              style={{ width: "100%", height: "100%", objectFit: "contain" }} />
          </div>
        </AbsoluteFill>

        {/* Camera (full ↔ PiP) */}
        <div style={{
          position: "absolute",
          right: `${camRight}%`,
          top: `${interpolate(pipness, [0, 1], [0, 6])}%`,
          width: `${camWidth}%`,
          height: `${interpolate(pipness, [0, 1], [100, 82])}%`,
          borderRadius: interpolate(pipness, [0, 1], [0, 24]),
          overflow: "hidden", zIndex: 20,
        }}>
          <Video src={staticFile(CAM_FILE)}
            style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        </div>
      </AbsoluteFill>

      {/* B-roll overlay */}
      {activePopup && (() => {
        const localF = frame - activePopup.frame;
        const fadeIn = interpolate(localF, [0, 12], [0, 1],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const fadeOut = interpolate(localF, [activePopup.duration - 15, activePopup.duration], [1, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const opacity = Math.min(fadeIn, fadeOut);
        const slideY = interpolate(localF, [0, 15], [30, 0],
          { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

        return (
          <AbsoluteFill style={{ pointerEvents: "none" }}>
            <div style={{
              position: "absolute", left: "37%", top: "5%",
              opacity, transform: `translate(-50%, ${slideY}px)`,
              display: "flex", alignItems: "center", gap: 16, zIndex: 30,
            }}>
              <div style={{
                background: "rgba(255,255,255,0.85)",
                borderRadius: 30, padding: "20px 48px",
                backdropFilter: "blur(24px)",
                boxShadow: "0 24px 60px rgba(0,0,0,0.1)",
                display: "flex", alignItems: "center", gap: 20,
              }}>
                <span style={{ fontSize: 44 }}>{activePopup.emoji}</span>
                <span style={{
                  fontFamily: FONT, fontSize: 36, fontWeight: 800,
                  color: "#1d1d1f", letterSpacing: 1.5,
                }}>{activePopup.text}</span>
              </div>
              {activePopup.image && (
                <div style={{ width: 140, height: 140 }}>
                  <Img src={staticFile(activePopup.image)}
                    style={{ width: "100%", height: "100%", objectFit: "contain" }} />
                </div>
              )}
            </div>
          </AbsoluteFill>
        );
      })()}

      {/* Subtitles */}
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        <div style={{
          position: "absolute", bottom: 40, left: "3%", width: "66%",
          display: "flex", justifyContent: "center", zIndex: 100,
        }}>
          {captions?.filter((sub) => {
            const sf = (sub.startMs / 1000) * fps;
            const ef = (sub.endMs / 1000) * fps;
            return frame >= sf && frame <= ef;
          }).map((sub, i) => {
            const subStart = (sub.startMs / 1000) * fps;
            return (
              <div key={i} style={{ padding: "8px 24px" }}>
                <span style={{
                  fontFamily: FONT, fontSize: 38, fontWeight: 700,
                  color: "#FFF", letterSpacing: 2,
                  textShadow: "0 2px 12px rgba(0,0,0,0.5), 0 1px 4px rgba(0,0,0,0.8)",
                }}>
                  {sub.text.split("").map((char, ci) => {
                    const cs = subStart + ci * 3;
                    const op = interpolate(frame, [cs, cs + 12], [0, 1],
                      { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
                    const y = interpolate(frame, [cs, cs + 15], [16, 0],
                      { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
                    return (
                      <span key={ci} style={{
                        opacity: op, display: "inline-block",
                        transform: `translateY(${y}px)`,
                      }}>{char}</span>
                    );
                  })}
                </span>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

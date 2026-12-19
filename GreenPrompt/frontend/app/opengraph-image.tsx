import { ImageResponse } from "next/og";
import { headline } from "@/lib/registry";

export const alt = "GreenPrompt: measured energy for language-model prompts";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  const h = headline();
  const stats = [
    [`${Math.round(h.ratioMin)}–${Math.round(h.ratioMax)}×`, "output vs input token cost"],
    [`${h.spread.toFixed(1)}×`, "spread in energy per correct answer"],
    [`${h.nModels}`, "open models measured"],
  ];
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", padding: 72, background: "#faf9f6", color: "#16181d" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16, fontSize: 34, fontWeight: 600 }}>
          <div style={{ width: 44, height: 44, borderRadius: 10, background: "#0f6e4f" }} />
          GreenPrompt
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 68, fontWeight: 700, lineHeight: 1.08, letterSpacing: -1.5 }}>Know the energy of a prompt</div>
          <div style={{ fontSize: 68, fontWeight: 700, lineHeight: 1.08, letterSpacing: -1.5, color: "#0f6e4f" }}>before you send it.</div>
        </div>
        <div style={{ display: "flex", gap: 56 }}>
          {stats.map(([v, l]) => (
            <div key={l} style={{ display: "flex", flexDirection: "column", borderLeft: "3px solid #0f6e4f", paddingLeft: 20 }}>
              <div style={{ fontSize: 44, fontWeight: 700 }}>{v}</div>
              <div style={{ fontSize: 22, color: "#4a4f59" }}>{l}</div>
            </div>
          ))}
        </div>
      </div>
    ),
    size
  );
}

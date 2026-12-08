// tier: CORE. STRETCH (S10) only: duration.twinkle and tramTailPx. DECK ONLY, not built in the app: pitch. This file is the source of the values; rules and reasons: docs/design/DESIGN.md.
// contracts/design/tokens.ts
export const tokens = {
  color: { ink:"#07090F", midnight:"#0D1526", surface:"#131C30", lineFaint:"#1E2840",
    text:"#FFF4DC", muted:"#9AA6BF", mapLabel:"#7A8499",
    bulb:"#FFE8B0", bulbIdle:"#6E6654", cable:"#2A3350", amber:"#FFB547", ruby:"#FF4D6A", emerald:"#3DDC97",
    ice:"#8FD3FF", gold:"#F5C542", lavender:"#C9B8FF", dead:"#2A2F3A", night:"#030408" },
  state: { ok:"#3DDC97", degraded:"#FFB547", failed:"#FF4D6A", modelled:"#C9B8FF", real:"#3DDC97", forecast:"#8FD3FF", select:"#FFF4DC", jamText:"#FF6B7D" },
  // fairy lights: sizes are px at zoom 13, scaled by sizeFar at zoom 10 and sizeNear at zoom 16 (rules: docs/design/DESIGN.md, "Fairy-light rules")
  light: { stringWire:"#5A4520", stringGlow:"#FFB03A", stringBulb:"#FFE3A3", stringGapM:55, glowCapFar:0.5, sizeFar:0.42, sizeNear:2.1,
    stopBulb:"#FFC95E", stopR:2.9, stopHaloR:9, stopHaloO:0.55, stopSplitM:110, stopRankFar:5, stopRankMid:4, stopZMid:11.5, stopZMinor:12.6,
    fillerR:1.3, fillerO:0.8, tramBulb:"#FFFFFF", tramGlow:"#FFF6DC", tramR:3, tramHaloR:6.5, tramHaloO:0.95, tramTailPx:4.5,
    jam:"#FF2740", jamHot:"#FFD0D6", jamOut:"#4A0F1A", jamGlowW:16, jamGlowO:0.62, jamBulbR:2.4, jamHaloR:8, stuckR:3.4, stuckHaloR:15,
    deadW:3, queueW:6, jamPulseMs:1200, snowO:0.5, metroO:0.45 },
  basemap: { earth:"#030408", landuse:"#030408", water:"#0A1120", roadMinor:"#030408", roadMajor:"#0A0D16", roadCasing:"#030408",
    rail:"#0A0D16", boundary:"#030408", text:"#4E586E", textHalo:"#030408" },
  mode: { metroA:"#3DDC97", metroB:"#E6E04A", metroC:"#FF7A59", tram:"#FFE8B0", bus:"#8FD3FF",
    rail:"#C9B8FF", trolleybus:"#5FE3D0", ferry:"#6FA8FF" },
  font: { ui:"Sofia Sans Semi Condensed", num:"Sofia Sans Semi Condensed", heroPx:84, heroWeight:800, heroLineHeight:0.85 },
  budget: { goldElementsMax:1 },
  space: [0,4,8,12,16,24,32,48], tap:56,
  radius: { sm:6, md:12, lg:20, sheet:24 },
  duration: { instant:120, fast:200, base:320, slow:600, snowdrift:1200, twinkle:[1800,3600] },
  phone: { pixelRatioCap:2, pollMs:10000, sheetPeekPx:132, sheetHalfVh:48, sheetHalfBlockVh:60, sheetFullVh:88, barPx:6, thumbPx:24, markMinPx:6,
    sheetWPx:390, columnWPx:420, budgetJsKbGz:620, budgetFirstViewMiB:1.2 },
  // DECK ONLY (Meet, 360p): not built in the app; the deck copies these values.
  pitch: { viewport:[1920,1080], bodyPx:54, titlePx:112, numPx:300, numLongPx:200, urlPx:118, lineMinPx:9,
    barPx:18, thumbPx:54, markMinPx:9, minEaseMs:600, qrMinVh:70, qrHoldS:12,
    labelPx:54, cardTitlePx:96, haloR:36, stopHaloR:64, haloO:0.6, stopHaloO:0.8, cableO:0.45, dimO:0.4 },
  snowdrift: { stepsMin:[10,20,30], labels:["+10","+20","+30"] },
} as const;

# Illustration Prompt Blueprints (Text-Free Hybrid Pipeline)

Always generate illustrations **without any embedded text, letters, numbers, arrows with labels, or watermarks**, and match the exact solid backdrop color of the target HTML theme container.

## 1. `medical-poster` Hero Illustration (1:1 Square, `#faf9f4`)

```text
Bright, crisp 1:1 editorial flat-shaded 2.5D health-infographic hero illustration on a SOLID UNIFORM warm off-white background (#faf9f4), showing [CORE SUBJECT AND MECHANISM]. Clean rounded contours, gentle daylight studio shading, warm coral, sage green, and soft amber accents. Generous empty margins around subject, no frame or border. ABSOLUTELY ZERO text, letters, numbers, labels, or watermarks.
```

## 2. `medical-poster` Left / Right Spot Icons (1:1 Square, `#f1f7f3` / `#fef3ed`)

- **Recommended / Positive Left Icon**: solid uniform `#f1f7f3` pale mint background.
- **Caution / Negative Right Icon**: solid uniform `#fef3ed` pale peach background.
- Keep object centered with ~18% padding so scaling inside the comparison card looks balanced and clean.

## 3. `mint-card` Center Comparison Sketch (3:4 or 4:3, `#f7f3e7`)

```text
Charming 2D hand-drawn botanical watercolor and warm charcoal-brown ink comparison illustration on a SOLID UNIFORM warm cream sketchbook paper backdrop (#f7f3e7). Left side in a soft sage-green watercolor wash shows [POSITIVE HABIT/ACTION]; right side in a muted pale peach-gray wash shows [CONTRAST HABIT]. Keep subjects cleanly centered in the middle band with generous empty paper around head and feet. ABSOLUTELY ZERO text, letters, numbers, or speech bubbles.
```

## 4. `editorial-cover` & X Articles 3D Cutaway Visuals

- **For X Articles 5:2 Banner & 16:9 Inline Visuals**: ALWAYS request **16:9 HORIZONTAL LANDSCAPE** with left-to-right physiological flow.
- **For Xiaohongshu 3:4 Vertical Covers & Inline Visuals**: request **3:4 VERTICAL PORTRAIT**.
- **Signature Bright Editorial 3D Palette**: sunlit warm ivory-cream studio backdrop (`#f4efe3` to `#e7ddcc`), soft coral-terracotta organs/vessels, botanical sage-green barriers/transporters, luminous translucent amber-gold glucose/nutrient spheres. Avoid dark black medical-horror voids, harsh neon sci-fi glow, or graphic gore.
- **Mandatory Negative Prompt**: `ABSOLUTELY ZERO text, ZERO letters, ZERO numbers, ZERO arrows, ZERO UI icons, ZERO watermarks`.

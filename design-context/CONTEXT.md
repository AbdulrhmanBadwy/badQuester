# QUEST (`badQuaster`) — Design Agent Handoff & Context Pack

Use this folder (`design-context/`) to onboard any design or UI implementation agent working on **badQuester / QUEST**.

---

## 1. Stitch MCP Identifiers (for agents connected to Stitch)
- **MCP Server**: `stitch-badwayer`
- **Project Name**: `projects/3688530182790443697` (`badQuaster`)
- **Project ID**: `3688530182790443697`
- **Design System Asset**: `assets/canvas_node_node_11003524345302837091` (`QUEST — Design System`)

| # | Screen Title | Stitch Screen ID | Dimensions | Local HTML File |
|---|--------------|------------------|------------|-----------------|
| 01 | `01 — Dashboard` | `node_10820161305528560080` | `1440 × 1205` | `screens/01-dashboard.html` |
| 02 | `02 — Quest Management` | `node_14119951257773856696` | `1440 × 1024` | `screens/02-quest-management.html` |
| 03 | `03 — Create / Edit Quest` | `node_15001948782297253299` | `1440 × 1388` | `screens/03-create-edit-quest.html` |
| 04 | `04 — Quest Details` | `node_1574765131359601873` | `1440 × 1024` | `screens/04-quest-details.html` |
| 05 | `05 — Statistics & Progress` | `node_10820161305528558710` | `1440 × 1122` | `screens/05-statistics-progress.html` |
| 06 | `06 — Achievements` | `node_1735960499435861424` | `1440 × 1024` | `screens/06-achievements.html` |
| 07 | `07 — Settings` | `node_4994457823384891017` | `1440 × 1601` | `screens/07-settings.html` |

---

## 2. Local Files Included in `design-context/`
- **`DESIGN.md`**: Canonical theme rules ("QUEST Neo-Brutalist Command Center") covering colors, typography (`Space Grotesk`, `Plus Jakarta Sans`, `JetBrains Mono`), spacing, `0px` sharp corners, `2px solid #0A0A0A` borders, hard unblurred offset shadows, voice/copy conventions, and Do's/Don'ts.
- **`tokens.json`**: Structured JSON design tokens (colors, typography scale, spacing, border radius).
- **`components/`**: Canonical HTML sticker sheets:
  - `components/badge.html` (`badge-numeric`, `badge-status-*`, `badge-dot`)
  - `components/button.html` (`button-primary`, `button-secondary`, `button-destructive`, `button-icon`, `button-with-icon`)
  - `components/card.html` (`card-elevated`, `card-action`, `card-interactive`)
  - `components/input-field.html` (`input-field-text`, `input-field-icon`)
  - `components/tabs.html` (`tabs-horizontal`, `tabs-with-icon`)
- **`screens/`**: Full self-contained HTML implementations of all 7 desktop screens. Use `screens/01-dashboard.html` as the canonical reference for the `240px` left sidebar and header navigation shell.
- **`project-thumbnail.jpg`**: Visual overview thumbnail from Stitch.

---

## 3. Non-Negotiable Visual Guardrails
1. **Strictly `0px` corners (`rounded-none`)** on every container, button, badge, input, checkbox, avatar, and progress bar.
2. **Borders & Depth**: `2px solid #0A0A0A` borders + hard offset shadows (`4px 4px 0px #0A0A0A` on cards/modals, `2px 2px 0px #0A0A0A` on buttons/controls with `2px` X/Y press translation). **Zero** blur, soft shadows, glassmorphism, or CSS gradients.
3. **Palette**: Archival Cream (`#FAF7F0`) background, Crisp White (`#FFFFFF`) cards, Ink (`#0A0A0A`), Primary Yellow (`#FFD400`) focal accents/underlines, Secondary Blue (`#2563EB`), Success (`#16A34A` / `#DCFCE7`), Error (`#DC2626` / `#FEE2E2`).
4. **Typography & Icons**: `Space Grotesk` headlines/eyebrows, `Plus Jakarta Sans` body/labels, `JetBrains Mono` (`tabular-nums`) for XP/levels/streaks/metrics/dates, and `2px`-stroke square/miter Lucide inline SVGs (never emojis).

---

## 4. Prompt Template for Instructing Another Design Agent

Copy and adapt this prompt when asking another agent to update or add designs:

```text
Read design-context/CONTEXT.md and design-context/DESIGN.md first, and check design-context/components/*.html for canonical component markup.
(If using Stitch MCP: connect to server `stitch-badwayer`, project `3688530182790443697`, design system `assets/canvas_node_node_11003524345302837091`.)

Keep the persistent 240px left sidebar and top shell consistent with `design-context/screens/01-dashboard.html`.

Target Screen(s):
- [e.g., `design-context/screens/02-quest-management.html` / Stitch screen `node_14119951257773856696`, OR "Create new screen 08 — ..."]

Requested Updates:
1. [Describe layout/section addition or change]
2. [Describe data fields, metrics, or actions needed]
3. [Describe states: active, empty, completed, overdue, etc.]

Guardrails:
- Enforce strictly 0px corners (`rounded-none`), `2px solid #0A0A0A` borders, and hard offset shadows (`4px` cards / `2px` controls, no blur or gradients).
- Preserve `Space Grotesk` / `Plus Jakarta Sans` / `JetBrains Mono` hierarchy and `2px`-stroke Lucide outline icons (no emojis).
```

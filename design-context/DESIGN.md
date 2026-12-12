---
name: "QUEST Neo-Brutalist Command Center"
description: "Modern Neo-Brutalist Tech-Editorial design system for QUEST, featuring 0px sharp corners, 2px solid black borders, hard offset shadows, and high-contrast yellow-on-cream editorial typography."
---

## Overview

QUEST is a personal quest and productivity command center built on a **Modern Neo-Brutalist Tech-Editorial** aesthetic. It turns personal goals into structured missions and measurable progress without childish gamification or generic SaaS softness. The interface pairs warm archival cream (`#FAF7F0`) and crisp white (`#FFFFFF`) surfaces with razor-sharp `2px` `#0A0A0A` borders, hard unblurred offset shadows, and high-voltage yellow (`#FFD400`) focal accents. Every screen feels authoritative, tactile, and engineered for clarity.

## Colors

Black-and-white contrast forms the structural foundation, with Primary Yellow (`#FFD400`) reserved for active states, primary actions, XP progress indicators, and headline underline highlights. Semantic greens and reds are used strictly for completion, success, and overdue/error states.

```yaml
colors:
  main-bg: "#FAF7F0"
  card-bg: "#FFFFFF"
  secondary-bg: "#F3F4F6"
  ink: "#0A0A0A"
  on-ink: "#FFFFFF"
  primary-yellow: "#FFD400"
  on-primary-yellow: "#0A0A0A"
  secondary-blue: "#2563EB"
  on-secondary-blue: "#FFFFFF"
  success-green: "#16A34A"
  success-bg: "#DCFCE7"
  on-success-bg: "#0A0A0A"
  error-red: "#DC2626"
  on-error-red: "#FFFFFF"
  error-bg: "#FEE2E2"
  on-error-bg: "#0A0A0A"
```

## Typography

Three Google Fonts establish a strict editorial-technical hierarchy:
- **Space Grotesk** (700–800) for display headlines, section titles, and widely tracked uppercase eyebrow labels. Important headline words are accented with a thick `#FFD400` underline (`decoration-4 underline-offset-4` or bottom highlight bar).
- **Plus Jakarta Sans** (400–700) for body copy, quest descriptions, form labels, and navigation items.
- **JetBrains Mono** (500–700) for XP values, levels, streaks, percentages, dates, and tabular metrics (`tabular-nums`).

All icons use inline Lucide-style outline `<svg>` elements with a uniform `2px` stroke width (`stroke-linecap="square"`, `stroke-linejoin="miter"`). Never use rounded icon fills or emojis as icons.

```yaml
typography:
  display-lg:
    fontFamily: "Space Grotesk"
    fontSize: 40px
    fontWeight: 800
    lineHeight: 44px
    letterSpacing: -1px
  display-lg-mobile:
    fontFamily: "Space Grotesk"
    fontSize: 28px
    fontWeight: 800
    lineHeight: 32px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Space Grotesk"
    fontSize: 30px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.75px
  headline-md:
    fontFamily: "Space Grotesk"
    fontSize: 22px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: -0.5px
  headline-sm:
    fontFamily: "Space Grotesk"
    fontSize: 18px
    fontWeight: 700
    lineHeight: 24px
    letterSpacing: -0.25px
  body-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  label-eyebrow:
    fontFamily: "Space Grotesk"
    fontSize: 11px
    fontWeight: 700
    lineHeight: 16px
    letterSpacing: 1.5px
  label-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 13px
    fontWeight: 700
    lineHeight: 18px
    letterSpacing: 0.25px
  mono-lg:
    fontFamily: "JetBrains Mono"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.5px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 16px
    fontWeight: 700
    lineHeight: 22px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.25px
```

## Layout & Spacing

QUEST is a desktop-first application designed for `1440px` viewports with clean responsive adaptations for `1280px`, `1024px`, and `768px`. A persistent `240px` left sidebar (`<aside>`) anchors the navigation shell on desktop (`lg:` and above) and collapses into a toggleable drawer/header bar below `1024px`. The main content area uses a fluid 12-column CSS Grid with `24px` gutters and `32px` page padding on desktop (`24px` on tablet). Every spacing token is a multiple of `4px`.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 32px
```

## Elevation & Depth

No soft shadows, blur, gradients, or glassmorphism are permitted anywhere in the system. Depth is created exclusively through crisp `2px solid #0A0A0A` borders and hard, unblurred offset shadows:
- **Primary cards & modals**: `shadow-[4px_4px_0px_#0A0A0A]`
- **Compact buttons, badges, inputs, and active nav items**: `shadow-[2px_2px_0px_#0A0A0A]`
- **Pressed / active button state**: Translates `2px` on X and Y with shadow removed (`translate-x-[2px] translate-y-[2px] shadow-none`) for a mechanical click feel.

## Shapes

Every container, card, button, input, tab, badge, progress bar, and modal uses **strictly `0px` border radius** (90-degree corners). Never use rounded pills or circular UI containers.

```yaml
rounded:
  none: 0px
  DEFAULT: 0px
  sm: 0px
  md: 0px
  lg: 0px
  xl: 0px
  full: 0px
```

## Motion & Micro-interaction

Interactions are crisp, mechanical, and immediate. Hover and active states snap within `100ms` using `transform` and `background-color` only. Avoid decorative loops, bounce curves, or layout-animating transitions.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

QUEST speaks with a direct, tactical, editorial voice: concise, action-oriented, and free of fluff.
- **Terminology**: Missions are called **Quests**; sub-items are **Subtasks**; rewards are **XP**; consecutive active days are **Streaks**.
- **Capitalisation**: Major display headlines and section eyebrows are uppercase (`READY FOR YOUR NEXT QUEST?`, `YOUR PROGRESS`). Card titles and body copy use sentence case or clean title case.
- **Actions**: Use verb-first labels (`+ CREATE NEW QUEST`, `SAVE QUEST ->`, `COMPLETE QUEST`).
- **Numbers & Dates**: Format XP with commas and `XP` suffix (`12,450 XP`), percentages as integers (`72%`), and dates in crisp ISO-editorial format (`DEC 08, 2026`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`

## Do's and Don'ts

- **DO** use `0px` border radius on every element, including checkboxes, badges, avatars, and progress bars.
- **DO** apply `2px solid #0A0A0A` borders and hard offset shadows (`4px 4px 0px #0A0A0A` for cards, `2px 2px 0px #0A0A0A` for buttons/controls).
- **DO** use yellow (`#FFD400`) square eyebrow markers next to section headers and thick yellow underlines on key headline words.
- **DON'T** use `rounded-*` (other than `rounded-none`), `shadow-sm/md/lg`, `backdrop-blur`, CSS gradients, or circular badges.
- **DON'T** use emojis as UI icons; use crisp `2px`-stroke Lucide-style inline SVGs.

---
trigger: always_on
---

# badQuester Performance Standards

Treat performance as a strict requirement for all new features, refactors, and UI changes. Check every implementation plan against these rules before writing code:

1. Minimize widget and HWND overhead: Keep per-component widget counts low, avoid unnecessary wrapper frames, and never tear down and rebuild entire screens when the underlying state has not changed.
2. Clean rendering and layout: Keep inactive screens unmapped (`grid_remove()`), build dirty screens off-screen before mapping them, avoid multi-pass `<Configure>` layout reflows, and progressively render or batch large lists.
3. Cache data and static assets: Reuse state tokens and cached data instead of repeated disk reads or JSON parsing per UI action. Cache decoded images and audio buffers instead of reloading them on every refresh.
4. Keep the UI thread responsive: Avoid blocking I/O or heavy loops on the main Tkinter thread. Keep audio and interactive feedback preloaded and low-latency.
5. Verify performance upfront: Account for widget count, disk I/O, and rendering cost in every implementation plan before editing code, and preserve strict 3-layer isolation (`src/ui` never imports `src.storage`; `models/services/storage` never import `tkinter` or `src.ui`).

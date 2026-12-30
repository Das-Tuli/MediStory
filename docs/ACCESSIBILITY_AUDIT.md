# MediStory accessibility audit (WCAG 2.1 AA)

Status: **code fixes done and statically checked; axe and NVDA runs still need to be done on a machine with the running app.**
This report separates what was verified from what was not, so nothing here claims a result that was not measured.

## 1. What was verified (and how)

| Check | Tool | Result |
|---|---|---|
| Colour contrast of every theme colour pair (text 4.5:1, UI graphics 3:1), in all three panels | `python scripts/contrast_check.py` (WCAG relative-luminance formula) | 0 failing pairs after the fixes below |
| Template lint: alt text, labels, icon-only buttons, positive tabindex, clickable non-buttons, low-contrast utilities | `python scripts/a11y_lint.py` | 0 problems in 51 templates after the fixes below |

Both scripts exit with code 1 on failure, so they can run in CI.

## 2. Problems found and fixed

| # | WCAG | Problem | Fix |
|---|---|---|---|
| 1 | 1.4.3 | White text on the red patient accent (4.38:1) and blue doctor accent (4.10:1) buttons | Darker accent-500 in both themes (5.29:1 and 5.93:1) |
| 2 | 1.4.3 | White on emerald-600 (3.77:1) and amber-500/600 (2.15 / 3.19:1) buttons | emerald-700 and amber-700 with darker hovers |
| 3 | 1.4.3 | Timestamps and hints in slate-400 (2.56:1) | slate-500 (4.76:1) |
| 4 | 1.4.3 | Login and register buttons and links in red-500 / sky-600 | red-700 / sky-700 |
| 5 | 1.4.3, 1.4.11 | Translucent white text on gradient banners; pale amber rating stars (1.7:1) | Solid white on a darker gradient; amber-600 stars, filled vs outline glyph so state is not colour-only |
| 6 | 2.4.1 | No way to skip the sidebar | "Skip to main content" link, `<main id="main">` target |
| 7 | 2.4.7 | Focus outline could be removed by utility classes | Global 3px `:focus-visible` outline in the theme colour |
| 8 | 4.1.2, 2.1.1 | Story scenes used `role="tab"` without arrow keys or `aria-controls` | Full tabs pattern: arrow keys, Home/End, roving tabindex, `aria-controls`, labelled tabpanels |
| 9 | 4.1.2 | Login/register role switch used `role="tab"` with no tabpanel | Plain buttons with `aria-pressed` in a labelled group |
| 10 | 1.1.1 | Scene images had only a generic alt | Doctors can write a description (`image_alt`); fallback is the scene title |
| 11 | 1.2.2 | Scene videos had no captions | Optional WebVTT upload (validated), `<track kind="captions">`, and a visible note when captions are missing |
| 12 | 3.3.1, 3.3.3 | Form errors not tied to their fields | `aria-invalid`, `aria-describedby`, `role="alert"` on each error; help text linked |
| 13 | 3.3.2 | "Required" shown only by a red asterisk | Asterisk plus screen-reader text "(required)" |
| 14 | 1.3.1 | Search inputs without labels | `aria-label` on each |
| 15 | 4.1.3 | Chat messages and scene counter not announced | `role="log"` / `aria-live="polite"` |
| 16 | 2.3.3 | Animations ignore the user's motion setting | `prefers-reduced-motion` rule |

## 3. Still to do on a running app (not yet performed)

These need a browser and, for the last one, a screen reader. Record the results in section 4.

1. **axe DevTools / axe-core** on each page type below, in desktop and 375 px mobile widths. Target: 0 serious or critical violations.
   Pages: login, register, patient dashboard, diseases list, disease detail, stories list, story detail (open a scene with video), saved, requests, questions, doctors, messages, profile; doctor dashboard, disease form, story form, scene form (with assist panel), verification; admin dashboard, doctor list, doctor review.
   Quick CLI alternative: `npx @axe-core/cli http://127.0.0.1:8000/ --exit` (needs network to install; pages behind login need a Playwright script that signs in first).
2. **Lighthouse accessibility** score for the same pages (Chrome DevTools, Lighthouse tab). Target: 95 or higher.
3. **Keyboard-only pass** (unplug the mouse): Tab order follows the visual order; every control is reachable and operable; focus is always visible; the skip link works; scene tabs respond to arrow keys; the messenger can be used with Tab, Enter and Ctrl+Enter.
4. **NVDA + Firefox (Windows)** scripted tasks. Pass means the task is completable without sight:
   - Log in as a patient, find "Hypertension", open it, read the symptoms heading by heading (`H` key).
   - Open a story, move between scenes with arrow keys, confirm the image description and narration are read.
   - Like a story and save it; confirm the state change is announced ("pressed").
   - Submit the "Ask a doctor" form with an empty question; confirm the error is announced and focus is on or near it.
   - Open Messages, select a conversation, send a message, confirm the reply or the new message is announced.
   - As a doctor, upload a scene with image description, video and captions.
   - As an administrator, approve a doctor.
5. **Zoom and reflow:** 200% browser zoom and 320 px width: no horizontal scrolling of the page, no overlapping content (WCAG 1.4.4, 1.4.10).
6. **Text spacing bookmarklet** (WCAG 1.4.12) on a story page.

## 4. Results log (fill in)

| Date | Page / task | Tool | Result | Issue and fix |
|---|---|---|---|---|
| | | | | |

## 5. Known limitations

- Captions and image descriptions depend on doctors providing them. The form asks for them, but does not force them.
- The video player is the browser's native one, so its accessibility follows the browser.
- Rich-text content is plain text, so heading structure inside long explanations is not possible yet.
- Messages poll every 5 seconds; a screen-reader user hears new messages via the live region, but a push-based design would be calmer.

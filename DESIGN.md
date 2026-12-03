# OFFLINE — Design System (`DESIGN.md`)

> **Brand:** OFFLINE  
> **Tagline:** *Less scrolling. More living.*  
> **Mood:** Independent lifestyle magazine meets a thoughtful local city guide.  
> **Audience:** Indian college students and young professionals (ages 20–30, strictly 18+), launching in Chennai.

---

## 1. Philosophy & Visual Principles

OFFLINE is built around turning online curiosity into calm, real-world meetings. The interface intentionally avoids generic dating-app clichés—no swipe-card stacks, no neon pinks or AI-purple gradients, no inflated SaaS rounded pills, and no noisy gamification.

1. **Calm editorial rhythm:** Generous whitespace, warm paper backgrounds, serif moments for human stories, and restrained borders let people read rather than scan-and-discard.
2. **Product differentiators lead visually:** **Discover** (editorial profiles + thoughtful prompt replies) and **Plan** (local-guide date itineraries) carry the richest visual character, photography, and storytelling.
3. **Approachable & safe:** Privacy controls, location-sharing consent, and safety tools are clear, calm, and deliberate—never buried or alarming.
4. **Clear separation of intent:** Romantic discovery uses warm terracotta (`#C8644B`) and soft peach (`#F1D5C5`); **Friends** community events use grounded sage (`#7A8A72`) with event-board structure.

---

## 2. Design Tokens

### Color Tokens

| Token | Hex | Role |
| :--- | :--- | :--- |
| `--color-bg` | `#F7F2EA` | Warm linen paper page canvas |
| `--color-surface` | `#FFFDF9` | Card, sheet, and control surface |
| `--color-ink` | `#1C1B19` | Primary headings, body text, strong outlines |
| `--color-muted` | `#706C66` | Secondary descriptions, metadata, timestamps (high-contrast variant `#59554F` for 12–13px sidebar labels) |
| `--color-primary` | `#C8644B` | Primary terracotta actions, active romantic focus |
| `--color-primary-hover` | `#AB503C` | Primary hover & pressed state |
| `--color-sage` | `#7A8A72` | Friends activity accents, calm guidance, secondary status |
| `--color-peach` | `#F1D5C5` | Soft peach highlight for active selections & warm emphasis |
| `--color-border` | `#DED8CF` | Thin `1px` structural hairline borders |
| `--color-error` | `#B83C38` | Validation errors, destructive confirmation |
| `--color-success` | `#52745B` | Mutual approvals, verified states, open spots |

### Typography

- **Display & Editorial Serif:** `"DM Serif Display", Georgia, serif`
  - Used for brand wordmark, page display titles, profile names, prompt answers, itinerary headlines, and pull-quotes.
- **UI, Navigation & Body Sans:** `"Inter", system-ui, -apple-system, sans-serif`
  - Weights limited to `400` (regular), `500` (medium), and `600` (semibold). Avoid heavy `700+` display blocks and avoid excessive all-caps micro-labels; prefer clean sentence case.
- **Type Hierarchy:**
  - **Display Heading:** `32px–44px` (`DM Serif Display`, `line-height: 1.12`, `letter-spacing: -0.015em`)
  - **Section Title:** `20px–24px` (`DM Serif Display`, `line-height: 1.22`)
  - **Body Copy:** `15px–16px` (`Inter`, `line-height: 1.6`, `#1C1B19`)
  - **Metadata & Navigation Labels:** `13px–14px` (`Inter`, `font-weight: 500`, `#59554F` / `#706C66`)
  - **Small Labels / Tags:** `12px` (`Inter`, `font-weight: 500`, sentence case, accessible contrast)

### Spacing, Radius & Elevation

- **Spacing Scale:** `8px` rhythm (`8px`, `16px`, `24px`, `32px`, `40px`, `48px`).
  - Maintain `24px–32px` breathing room between profile sections (bio, gallery, prompts, interests).
- **Corner Radii:**
  - Cards & media containers: `12px` (`--radius-card`)
  - Controls (buttons, inputs, selects, tags, nav items): `10px` (`--radius-control`)
- **Borders & Shadows:**
  - Default surface separation uses `1px solid #DED8CF`.
  - Avoid heavy drop shadows; reserve subtle elevation (`0 2px 10px -4px rgba(28, 27, 25, 0.06)`) only for hovered cards or modal sheets.

---

## 3. Layout & Navigation Patterns

- **Mobile-First Single Column + Minimal Bottom Navigation:**
  - Clean sticky header (`OFFLINE` + quick utility icons for Incoming Notes, Safety, Settings).
  - Persistent bottom navigation (`Discover`, `Connect`, `Plan`, `Friends`, `Profile`) on `#FFFDF9` with `1px solid #DED8CF` top hairline and warm `#C8644B` / `#F1D5C5` active indicator.
- **Desktop Curated Magazine Grid + Collapsible Minimized Icon Sidebar:**
  - Left navigation sidebar (`248px` wide) includes a dedicated **collapse/expand button** (`PanelLeftClose` / `PanelLeftOpen`) that smoothly transitions (`200ms ease-out`) into a minimized `76px` icon-only rail (persisted in `localStorage`) with tooltips and notification badges so readers get generous breathing room without losing 1-click navigation.
  - Navigation is intentionally streamlined into 5 single-purpose spaces: **Discover** (profiles), **Likes** (incoming notes + subtle 3-chat notice), **Chat** (unified conversation list + in-chat **Plan a date** button), **Friends** (activity board), and **Profile** (profile, edit, settings, safety).

---

## 4. Component Specifications

1. **Buttons (`components/ui/Button.tsx`):**
   - `primary`: Solid `#C8644B`, `#FFFDF9` text, hover `#AB503C`, `10px` radius.
   - `secondary`: Transparent or `#FFFDF9`, `1px solid #1C1B19` (or `#DED8CF` subtle variant), hover `#F1D5C5/35`.
   - `tertiary`: Text-only `#1C1B19` / `#706C66` with gentle hover surface `#F1D5C5/30`.
   - `sage`: `#7A8A72` support action for Friends community flows.
2. **Cards (`components/ui/Card.tsx`):**
   - `#FFFDF9` surface, `1px solid #DED8CF`, `12px` radius, `20px–24px` padding, optional subtle hover transition.
3. **Tags (`components/ui/Tag.tsx`):**
   - Quiet `10px` rounded chips with `1px solid #DED8CF` outline, `#FFFDF9` or `#F7F2EA` surface, switching to `#F1D5C5/50` + `#C8644B` border (or `#7A8A72` in Plan/Friends) when active.
4. **Editorial Photo Gallery (`components/ui/EditorialGallery.tsx`):**
   - Hero-plus-supporting layout: one large lead photograph (`aspect-[4/5]` or `aspect-[16/11]`) accompanied by smaller supporting portrait/moment frames, soft natural cropping (`object-cover`), and direct photo-comment triggers in Discover/Full Profile.
5. **Profile Prompt Cards (`components/ui/PromptCard.tsx`):**
   - Distinct `#FFFDF9` / `#F7F2EA` editorial inset card with generous padding (`20px`), `13px` muted question label, `"DM Serif Display"` `18px–20px` answer, and a calm `"Leave a note on this"` action button.
6. **Conversation Slot Meter (`components/SlotMeter.tsx`):**
   - Friendly 3-segment visual progress meter explaining *"3 intentional conversations"* as calm focus rather than an error alarm (`#C8644B` active, `#7A8A72` paused/holding, `#DED8CF` open).
7. **Local Guide Itinerary (`pages/PlanDatePage.tsx`):**
   - Editorial header with neighborhood midpoint & travel durations for both participants.
   - Vertical timeline (`time` -> `venue photography` -> `venue name & address` -> `maps link & hours` -> `estimated cost` -> warm `"Why this works"` note).
   - Clear Demo Mode vs Live Places provenance notice, mutual approval tracker, and revision notes.
8. **Friends Community Cards (`pages/FriendsFeedPage.tsx`):**
   - Visually distinct `#7A8A72` sage community event framing (category badge, neighborhood, date/time, spots filled `2/4`, host info), clearly separated from romantic profiles.

---

## 5. Interaction, Motion & Accessibility

- Transitions: `150ms–250ms` with `cubic-bezier(0.22, 1, 0.36, 1)` (`ease-out`) on buttons, sidebar collapse, hover states, and modal overlays. No decorative-only animation.
- Respect `@media (prefers-reduced-motion: reduce)` in global CSS.
- Accessible `2px solid #C8644B` (`outline-offset: 2px`) keyboard focus rings across all interactive elements.
- Deliberate two-step or explicit confirmation for safety actions (Report, Block, Account Deletion).

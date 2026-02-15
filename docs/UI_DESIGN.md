# RecAIPe UI/UX Design System

**Last Updated:** 2026-02-15

## Design Philosophy

RecAIPe aims for a **modern, sleek, minimalist** interface with:

- **Clarity**: Information hierarchy and visual balance
- **Efficiency**: Quick actions, minimal clicks to core features
- **Delightfulness**: Smooth animations, thoughtful details
- **Accessibility**: WCAG 2.1 AA compliance, keyboard navigation
- **Responsiveness**: Seamless experience across mobile, tablet, desktop

---

## Color Palette

### Primary Colors

| Name | Hex | RGB | Usage |
|------|-----|-----|-------|
| **Slate 900** | `#0f172a` | `15, 23, 42` | Primary text, dark backgrounds |
| **Slate 100** | `#f1f5f9` | `241, 245, 249` | Light backgrounds |
| **Slate 50** | `#f8fafc` | `248, 250, 252` | Very light backgrounds |

### Accent Colors

| Name | Hex | RGB | Usage |
|------|-----|-----|-------|
| **Teal 500** | `#14b8a6` | `20, 184, 166` | CTA buttons, hover states |
| **Teal 600** | `#0d9488` | `13, 148, 136` | Darker teal for active states |
| **Emerald 500** | `#10b981` | `16, 185, 129` | Success states, positive actions |
| **Emerald 600** | `#059669` | `5, 150, 105` | Darker emerald for active |

### Semantic Colors

| Name | Hex | Usage |
|------|-----|-------|
| **Success Green** | `#10b981` | Confirmations, completions |
| **Error Red** | `#ef4444` | Errors, destructive actions |
| **Warning Amber** | `#f59e0b` | Warnings, cautions |
| **Info Blue** | `#3b82f6` | Information, help |

### Dark Mode

Dark mode inverts the palette:
- **Dark Background**: `#0f172a` (Slate 900)
- **Dark Text**: `#f1f5f9` (Slate 100)
- **Accent**: Remains `#14b8a6` (Teal 500)

---

## Typography

### Font Family

- **Headers**: `"Inter", system-ui, sans-serif` (geometric, modern)
- **Body**: `"Inter", system-ui, sans-serif` (readable, clean)
- **Monospace**: `"JetBrains Mono", monospace` (code, quantities)

### Font Scale

```
H1: 32px / 40px (bold 700)        - Page titles
H2: 28px / 36px (bold 700)        - Section headers
H3: 24px / 32px (semibold 600)    - Subsection headers
H4: 20px / 28px (semibold 600)    - Component headers
Body: 16px / 24px (regular 400)   - Main text
Small: 14px / 20px (regular 400)  - Secondary text
Tiny: 12px / 16px (regular 400)   - Labels, captions
```

### Font Weights

- **700**: Bold (headers)
- **600**: Semibold (subheaders, emphasis)
- **500**: Medium (button text)
- **400**: Regular (body text)

---

## Spacing System

**8px grid**: All spacing is a multiple of 8px for consistency.

```
xs: 4px    (small gaps)
sm: 8px    (component padding)
md: 16px   (section padding)
lg: 24px   (large gaps)
xl: 32px   (page padding)
2xl: 48px  (major sections)
```

### Common Spacing Patterns

- **Card padding**: 16px (md)
- **Button padding**: 12px horizontal, 10px vertical
- **Page padding**: 32px (xl) on desktop, 16px (md) on mobile
- **Component gap**: 8px (sm)
- **Section gap**: 24px (lg) or 32px (xl)

---

## Component Library

### Buttons

**Primary Button** (Main CTA)
```
Background: Teal 500
Text: White
Padding: 12px 24px
Border Radius: 8px
Font: Semibold 16px
Hover: Teal 600, shadow-md
Active: Teal 700, shadow-sm
Disabled: Slate 300, cursor-not-allowed

Example: "Generate Meal Plan", "Save Recipe"
```

**Secondary Button** (Alternative action)
```
Background: Slate 100
Text: Slate 900
Border: 1px Slate 300
Padding: 12px 24px
Border Radius: 8px
Hover: Slate 50, border-Slate 400
Active: Slate 200

Example: "Cancel", "Skip"
```

**Ghost Button** (Tertiary, minimal)
```
Background: Transparent
Text: Teal 600
Padding: 12px 12px
Border Radius: 8px
Hover: Slate 100
Active: Slate 200

Example: "Delete", "Clear"
```

**Icon Button** (Compact actions)
```
Size: 40px × 40px
Icon size: 20px
Border Radius: 8px
Hover: Slate 100
Active: Slate 200

Example: Favorite heart, Share button
```

### Cards

**Recipe Card**
```
Structure:
  ├─ Image (200px × 200px, cover)
  ├─ Title (H4, 20px)
  ├─ Meta (16px, secondary text)
  │  └─ "30 min • Serves 4 • Italian"
  └─ Footer with actions

Padding: 12px
Border Radius: 12px
Background: Slate 50 / Dark: Slate 800
Border: 1px Slate 200 / Dark: Slate 700
Shadow: 0 1px 3px rgba(0,0,0,0.1)
Hover Shadow: 0 4px 12px rgba(0,0,0,0.15)

Transition: 300ms ease
```

**Stat Card** (Dashboard)
```
┌──────────────────┐
│ 47               │
│ Total Recipes    │
└──────────────────┘

Number: 32px Bold Teal 600
Label: 14px Slate 600
Padding: 20px
Border Radius: 12px
Background: Slate 50 / Dark: Slate 800
```

### Input Fields

**Text Input**
```
Padding: 12px 16px
Border: 2px Slate 300
Border Radius: 8px
Font: 16px
Placeholder: Slate 500

Focus: Border Teal 500, shadow-teal-soft
Error: Border Error Red 500
Success: Border Emerald 500

Height: 44px (touch-friendly)
```

**Select/Dropdown**
```
Same as text input
Icon: Chevron down, 20px
Hover: Background Slate 50
```

**Textarea**
```
Min height: 120px
Same styling as text input
Resizable: both (user control)
```

**Checkbox/Radio**
```
Size: 20px × 20px
Checked: Background Teal 500, white checkmark
Border Radius: 4px (checkbox), 50% (radio)
Hover: Border Teal 500
Disabled: Opacity 50%
```

### Modals & Dialogs

**Confirmation Dialog**
```
Max width: 400px
Padding: 32px
Border Radius: 12px
Background: White / Dark: Slate 800
Shadow: 0 20px 25px rgba(0,0,0,0.15)

Title: H3, 24px
Description: Body text, 16px
Actions: 2 buttons (Teal primary, Slate secondary)

Backdrop: Black, opacity 50%
Animation: Scale up + fade in (200ms)
```

**Toast Notification**
```
Position: Bottom right, 20px margin
Width: Max 400px
Padding: 16px
Border Radius: 8px
Background: Slate 900 (dark)
Text: White

Types:
├─ Success: Emerald 500 border/icon
├─ Error: Error Red 500 border/icon
├─ Info: Blue 500 border/icon
└─ Warning: Amber 500 border/icon

Auto-close: 4s
Swipe-to-dismiss: Yes
```

### Navigation

**Sidebar** (Desktop)
```
Width: 260px
Background: Slate 50 / Dark: Slate 900
Border right: 1px Slate 200 / Dark: Slate 700
Padding: 16px
Fixed position

Logo section: 48px height, centered
Navigation items:
  ├─ Text: 14px
  ├─ Padding: 12px 16px
  ├─ Border Radius: 8px
  ├─ Icon: 20px, left margin
  ├─ Hover: Slate 100 / Dark: Slate 800
  ├─ Active: Teal 500 background, white text
  └─ Gap between items: 4px

Collapse on mobile (hamburger menu)
```

**Header** (Top bar)
```
Height: 60px
Background: White / Dark: Slate 800
Border bottom: 1px Slate 200 / Dark: Slate 700
Padding: 0 20px
Display: flex, space-between

Left: Logo/back button
Center: Page title
Right: User menu (avatar, settings)

Sticky position (scroll doesn't hide)
```

**Breadcrumbs**
```
Font: 14px
Color: Slate 600
Separator: "/"
Current page: Bold, Teal 600

Example: Home / Recipes / Pasta Carbonara
```

### Tables

```
Header row: Bold 14px, Slate 600
Body rows: Regular 14px, Slate 900 / Dark: Slate 100
Row height: 48px (touch-friendly)

Hover row: Slate 50 / Dark: Slate 700
Striped: Optional, alt rows Slate 25

Padding: 12px horizontal
Borders: 1px Slate 200 / Dark: Slate 700
Border radius: 8px on table itself

Sticky header: Yes, when scrolling
```

---

## Page Layouts

### Home/Dashboard

```
┌─────────────────────────────────────────────┐
│  Logo        Welcome back, Sarah!   Settings │ (Header)
├─────────────────────────────────────────────┤
│                                             │
│ 📖 Quick Start                              │
│ ┌─────────────────────────────────────────┐ │
│ │ "Add a Recipe"  "Generate Meal Plan"   │ │
│ │ "Browse Recipes"                        │ │
│ └─────────────────────────────────────────┘ │
│                                             │
│ 📊 Overview                                 │
│ ┌──────────┬──────────┬──────────┐          │
│ │47 Total  │12 Fav    │Italian   │          │
│ │Recipes   │Recipes   │Top Cui   │          │
│ └──────────┴──────────┴──────────┘          │
│                                             │
│ 🍳 Upcoming Meals (This Week)               │
│ ┌──────────────────────────────────────┐    │
│ │ Monday                                │    │
│ │ Breakfast: Pancakes                   │    │
│ │ Lunch: Caesar Salad                   │    │
│ │ Dinner: Spaghetti Carbonara           │    │
│ └──────────────────────────────────────┘    │
│                                             │
│ ⭐ Recently Added                           │
│ ┌────────┐ ┌────────┐ ┌────────┐           │
│ │ Recipe │ │ Recipe │ │ Recipe │ ...       │
│ └────────┘ └────────┘ └────────┘           │
│                                             │
└─────────────────────────────────────────────┘
```

### Recipe Listing

```
┌─────────────────────────────────────────┐
│  🔍 Search...        [Filters ↓]         │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│ Filters                                  │
│ ☐ Vegetarian ☐ Vegan ☐ Gluten-free    │
│ ☐ Dairy-free  ☐ Nut-free                │
│                                          │
│ Cuisine:                                 │
│ ☐ Italian ☐ Asian ☐ Mediterranean      │
│ ☐ Mexican ☐ Indian ☐ American           │
│                                          │
│ Cook Time:                               │
│ [0 min ← → 60 min]                       │
│ ✕ [Clear all]                            │
└─────────────────────────────────────────┘

┌────────┐  ┌────────┐  ┌────────┐
│ Recipe │  │ Recipe │  │ Recipe │
│  Card  │  │  Card  │  │  Card  │
└────────┘  └────────┘  └────────┘

┌────────┐  ┌────────┐  ┌────────┐
│ Recipe │  │ Recipe │  │ Recipe │
│  Card  │  │  Card  │  │  Card  │
└────────┘  └────────┘  └────────┘

[← 1 2 3 4 → ]  Show 20 per page ▼
```

### Recipe Detail

```
┌──────────────────────────────────────┐
│  ← Back                        ♡ ⋯   │
├──────────────────────────────────────┤
│                                      │
│  [Large recipe image - 600×400]      │
│                                      │
│  Spaghetti Carbonara                 │
│  Italian • Serves 4 • 25 min         │
│                                      │
│  [Add to Meal Plan] [Share] [Edit]   │
│                                      │
├──────────────────────────────────────┤
│                                      │
│  INGREDIENTS                         │
│  ☐ 400g spaghetti                   │
│  ☐ 200g pancetta, diced             │
│  ☐ 4 egg yolks                      │
│  ☐ 100g Pecorino Romano, grated     │
│  ☐ Salt and black pepper            │
│                                      │
│  INSTRUCTIONS                        │
│  1. Boil water in large pot (10 min) │
│     Once boiling, add salt...        │
│                                      │
│  2. Cook pancetta in skillet (5 min) │
│     Stir occasionally...             │
│                                      │
│  3. Cook pasta (9 min)               │
│     Drain, reserve 1 cup pasta water │
│                                      │
├──────────────────────────────────────┤
│ 💬 Notes                             │
│ "I added garlic and it was amazing!" │
│                                      │
│ [Add Note]                           │
└──────────────────────────────────────┘
```

### Meal Plan Generator

```
┌─────────────────────────────────────────┐
│  Generate Weekly Meal Plan              │
├─────────────────────────────────────────┤
│                                         │
│  Preferences:                           │
│                                         │
│  Dietary Restrictions:                  │
│  ☐ Vegetarian ☐ Vegan ☐ Gluten-free  │
│                                         │
│  Allergies: [Search ingredients...]    │
│  ✕ Peanuts  ✕ Shellfish                │
│                                         │
│  Preferred Cuisines:                    │
│  ☐ Italian ☐ Asian ☐ Mediterranean    │
│                                         │
│  Max Cook Time: 45 minutes ← → 60      │
│                                         │
│  Number of Meals per Day:               │
│  ☑ Breakfast ☑ Lunch ☑ Dinner         │
│                                         │
│  [Generate Plan]                        │
│                                         │
└─────────────────────────────────────────┘

(Loading state shows spinner + message)
"Creating your personalized meal plan..."

(Result shows 7-day calendar view)
```

### Shopping List

```
┌──────────────────────────────────────┐
│ Shopping List                    ↧    │
│ Generated from: "Meal Plan 1"         │
├──────────────────────────────────────┤
│  📋 6 items | 2 checked               │
├──────────────────────────────────────┤
│                                      │
│  PRODUCE                             │
│  ☑ 4 tomatoes              [S M L]  │
│  ☐ 1 onion                 [S M L]  │
│  ☐ Fresh basil             [S M L]  │
│                                      │
│  DAIRY & EGGS                        │
│  ☑ Milk (1 liter)          [S M L]  │
│  ☐ Mozzarella (500g)       [S M L]  │
│                                      │
│  PANTRY                              │
│  ☐ Olive oil (1L)          [S M L]  │
│                                      │
├──────────────────────────────────────┤
│  [Print]  [Export CSV]  [Share]      │
└──────────────────────────────────────┘
```

---

## Animations & Transitions

### Page Transitions

```css
/* Fade in on entry */
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
duration: 200ms
timing: ease-in

/* Slide in from right */
@keyframes slideInFromRight {
  from { transform: translateX(20px); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}
duration: 300ms
timing: ease-out
```

### Micro-interactions

**Button Hover**
```css
Scale: 1.02
Shadow: Increase
Duration: 150ms
Timing: ease-out
```

**Recipe Card Hover**
```css
Lift: -4px (translateY)
Shadow: Increase
Duration: 200ms
Timing: ease-out
```

**Checkbox Toggle**
```css
Scale: 1.1 (on check)
Duration: 100ms
Timing: ease-out
```

**Toast Notification**
```
Enter: Slide up + fade in (300ms)
Exit: Slide down + fade out (300ms)
Duration in view: 4s (auto-dismiss)
```

---

## Responsive Design Breakpoints

```
Mobile:    < 640px    (max 1 column)
Tablet:    640px-1024px (max 2 columns)
Desktop:   > 1024px   (max 3+ columns)
```

### Layout Adjustments

**Mobile** (< 640px)
- Single column layouts
- Full-width inputs & buttons
- Hamburger menu (sidebar hidden)
- Larger touch targets (48px minimum)
- Stacked modals (full-screen friendly)

**Tablet** (640px-1024px)
- 2-column layouts where applicable
- Sidebar collapses to icon nav
- Grid cards show 2 per row
- Modals centered but narrower

**Desktop** (> 1024px)
- Full sidebar visible
- Multi-column layouts
- Grid cards show 3 per row
- Wider modals (max-width: 600px)

---

## Accessibility Guidelines

### WCAG 2.1 AA Compliance

1. **Color Contrast**
   - Text: Minimum 4.5:1 ratio (normal), 3:1 (large)
   - All colors tested with WCAG contrast checker

2. **Keyboard Navigation**
   - Tab order: logical, left-to-right, top-to-bottom
   - Focus indicators: 2px outline, Teal 500
   - Skip to main content link: Hidden, visible on focus
   - Modals: Tab loops within modal, ESC closes

3. **Screen Reader Support**
   - Semantic HTML (`<button>`, `<nav>`, `<main>`)
   - ARIA labels for icons: `aria-label="Edit recipe"`
   - Form labels: `<label for="input_id">`
   - Live regions for async updates: `aria-live="polite"`

4. **Motion**
   - Prefers reduced motion respected: `@media (prefers-reduced-motion)`
   - No critical animations removed
   - Animations can be disabled globally

5. **Images & Icons**
   - Alt text on all images
   - Icon-only buttons have aria-labels
   - SVG icons wrapped in `<svg role="img">`

---

## Dark Mode Implementation

Using TailwindCSS `dark:` prefix:

```html
<!-- Light mode (default) -->
<div class="bg-slate-50 text-slate-900">
  
  <!-- Dark mode override -->
  <div class="dark:bg-slate-900 dark:text-slate-100">
```

**Automatic Switching:**
- System preference (default)
- Manual toggle in settings
- Stored in localStorage for persistence

---

## Icon System

Using **Lucide React** icons (20px default size):

```
Icons used throughout:
├─ Navigation: Home, Recipes, Settings, LogOut
├─ Actions: Plus, Edit, Delete, Copy, Share
├─ Status: Check, X, AlertCircle, Info
├─ Objects: Heart, Clock, Users, UtensilsCrossed
└─ UI: ChevronDown, Search, Menu, Moon/Sun
```

---

## Component Development Checklist

When creating a new component, ensure:

- [ ] Responsive design (mobile, tablet, desktop)
- [ ] Light & dark mode support
- [ ] Keyboard accessible (Tab, Enter, ESC)
- [ ] Screen reader labels (aria-label/role)
- [ ] Loading state (spinner or skeleton)
- [ ] Error state (clear error message)
- [ ] Focus states visible (2px outline)
- [ ] Hover/active states defined
- [ ] Animations smooth & purposeful
- [ ] Touch-friendly (44px+ minimum)
- [ ] Type-safe (TypeScript props)
- [ ] Unit & E2E tests included

---

## Design Tools & Resources

- **Figma File**: [Link to design system]
- **Color Tools**: [Contrast checker](https://webaim.org/resources/contrastchecker/)
- **Icon Library**: [Lucide Icons](https://lucide.dev)
- **Component Library**: [shadcn/ui](https://ui.shadcn.com)
- **Accessibility**: [WCAG 2.1](https://www.w3.org/WAI/WCAG21/quickref/)

---

## Related Documents

- [ROADMAP.md](ROADMAP.md) - UI/UX polish phase
- [ARCHITECTURE.md](ARCHITECTURE.md) - Component structure

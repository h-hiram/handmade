# Task

Build what this request describes, for the product and audience below:

> Build a booking page for Hearthside Mobile Vet, a house-call veterinary clinic in Austin

Use the request for what to build and who it is for. Styling words in it are hints, not instructions. Where it conflicts with the design system or the never-use list, the design system wins.

## Context

- What it is: Hearthside Mobile Vet, a house-call veterinary clinic
- Where it is: Austin, TX
- Who uses it and on what device: dog and cat owners in Austin booking home visits on their phones
- What a person should do here: check neighbourhood coverage and book a house-call visit
- What is offered: Wellness exam & vaccines $115, sick or urgent visit $135, puppy or kitten first visit $125, senior comfort & mobility $140, at-home lab panel $95, peaceful in-home farewell $325; $35 house-call travel fee
- How people book: online booking with 90-minute arrival windows, Mon–Sat 8:00 AM–6:00 PM, no deposit today; phone (512) 555-0184
- Why people trust them: Dr. Maya Osei, DVM — licensed in Texas, 8 years in small-animal house-call practice
- Where the photos come from: none

## Facts still missing

Nobody has said these yet. Leave a clearly marked slot such as [best sellers] or [opening hours] and do not invent figures.

- The most common task. Ask: "What is the one task staff do most often on this screen?"
- The numbers that matter most. Ask: "Which numbers or records matter most?"
- Privacy and device rules. Ask: "Any rules about privacy or devices?"

## Work like a designer, then like a developer

1. Before any code, write a short design brief. Cover the layout, the type hierarchy, where the accent goes and one signature element. Keep it under 120 words.
2. Build the UI exactly as the brief and the design system below describe.
3. Check it against the list at the end and fix what fails.

## Design system (use exactly this)

Mood: **warm**. Friendly and human, feels local and trusted. (Suggested by the AI (override with mood).)

Typography:
- Headings: **Zilla Slab**. Body: **Commissioner**. Numbers and code: **Red Hat Mono**.
- Load every font properly (Google Fonts link, @font-face, next/font or @fontsource). Never name a font you do not load.
- Type scale in px, ratio 1.25: 13 / 16 / 20 / 24 / 32 / 40 / 48. Use only these sizes.
- Body line height 1.5. Headings 1.1 to 1.25. Line length 60 to 75 characters for reading text.

Color (hex):
- `paper` #f6f9f8: page background
- `surface` #ebf0ee: tinted regions, table headers, sidebars
- `raised` #fdfefe: cards and panels that sit above the page
- `line` #d1dbd7: borders and dividers
- `ink` #14241d: main text
- `muted` #5a7268: secondary text
- `accent` #2d5a47: links, primary buttons, focus ring
- `accent-strong` #1f3f32: hover and pressed state of accent elements
- `accent-soft` #ebf5f0: selected rows, active nav item, soft badges (use accent or ink text on it)
- `on-accent` #ffffff: text on accent buttons
- `accent-2` #955b56: rare second accent
- `success` #22772e: success states
- `warning` #915a08: warning states
- `danger` #bf2c22: errors and destructive actions
- `success-soft` #ebf9ed: background behind success text, for pills and notices
- `warning-soft` #fbf4e9: background behind warning text
- `danger-soft` #fbeae9: background behind danger text
- Tinted grey ramp for icons, placeholders, disabled states and subtle fills: `neutral-` 50 #f6f8f8, 100 #eef1f0, 200 #dde4e1, 300 #c4cfcb, 400 #a1afab, 500 #7d8c87, 600 #5f6d68, 700 #44504c, 800 #2c3532, 900 #191f1d.
- Chart series, in this order: #2d5a47, #9c4e82, #8a964b, #4e799c, #aa183d. Each one is readable on paper (3:1 or more).
- Checked contrast: ink on paper 15.3:1, muted on paper 4.9:1, accent on paper 7.4:1, text on accent 7.9:1.
- The accent covers less than 10% of any screen. No gradients.

Spacing and shape:
- Spacing scale in px: 8, 16, 24, 32, 48, 64, 96, 128. No other values.
- Corner radius: 8px for controls, 12px for containers. No other radii. Use them: buttons, inputs, cards, images and panels get these soft corners. Sharp corners everywhere look as unplanned as huge ones.
- Depth (shadows): Cards are `raised` on `paper` with the soft `raised` shadow and no border or a border and no shadow. Never both. Menus and dialogs use the `overlay` shadow.
- Shadow `raised`: `0 1px 2px rgba(20, 36, 29, 0.06), 0 2px 8px -2px rgba(20, 36, 29, 0.06)`.
- Shadow `overlay`: `0 16px 40px -12px rgba(20, 36, 29, 0.22), 0 4px 12px -4px rgba(20, 36, 29, 0.08)`. No other shadows.

Details that make it feel designed:
- Photography of real people and places from the product's market.
- Slightly larger body text (17 to 18px) and relaxed line height.
- One illustrated or photographic element per section at most.

From the existing project:
- Keep body font Commissioner.
- Keep heading font Zilla Slab.
- Keep brand accent #2d5a47 (from --primary in before.html).
- Replace Dm Sans (a common AI pick) with Familjen Grotesk, unless it is your brand font.
- Replace Fraunces (a common AI pick) with Familjen Grotesk, unless it is your brand font.

## Images

Nobody has agreed where photos come from. Do not hotlink stock photos. Use one marked slot per image below, for example `<img alt="[photo: main image of the shop]">` on a `surface` block. Ask the user if they have photos.

- Main image: Hearthside Mobile Vet, a house-call veterinary clinic in Austin, TX as it really is. Its real setting, natural light, nothing staged.
- Detail: a close crop of what Hearthside Mobile Vet, a house-call veterinary clinic offers, such as the work itself or the product in hand.
- People: dog and cat owners in Austin booking home visits on their phones in Austin, TX. They should look like the real customers in that market.

Images in one row share one aspect ratio. Use `aspect-ratio` and `object-fit: cover`. Corners follow the container radius.

## Layout rules for a landing

- No centered hero with a headline, a subline and two buttons. Left-align the headline.
- Show the product in the first screen: a real screenshot, a live demo or real data. Not an illustration.
- Do not lay features out as three equal cards. Vary the format from section to section.
- Build on a 12-column grid and use it asymmetrically, for example 7 and 5 columns.
- One call to action per screen. Make it say exactly what happens next.

## Craft: what makes it look finished

Plain is not the goal. Build it to the standard of a product designer's final mockup.

- The first screen shows the real product or real photography, framed with care: a browser or device frame, a cropped detail or a composed photo. Never an empty gradient.
- Give each section its own format: a statement, a product detail with callouts, proof with real names, a comparison, a short FAQ. Do not repeat card grids.
- Use the display face at a confident size for one line per section. Everything else stays calm.
- Proof must be real: customer names, places and numbers the user supplied or marked slots.
- A footer with real contact details, hours and location or marked slots for them.
- Make hierarchy with weight and color first, size second. Most text is body size. Labels use `muted`.
- Design every state: hover, focus, active, selected, disabled, empty, loading and error. Empty states say what will appear and give the next action.
- Style every control. No browser-default selects, date inputs, checkboxes or file inputs. Build custom ones from the system, keeping them accessible.
- Use one icon set at one stroke width and one size per context (16px inline, 20px in navigation). Icons sit on the text baseline and always have a label or aria-label.
- Numbers use tabular figures (`font-variant-numeric: tabular-nums`). Units and currency are smaller and `muted`.
- Transitions run 150 to 200ms with ease-out, on color, background, border, opacity or transform only.
- Align everything to the spacing scale. Repeated items share exact heights and baselines.

## Content

- Write real copy for this product and audience. Each headline should only fit this product.
- Use realistic names, places, prices and numbers from the audience's market.
- If a figure is unknown, leave a clearly marked slot like [real figure] instead of inventing one.

## Never use

- Inter, Roboto, Arial, Open Sans or the plain system font stack as the main typeface
- The 'tasteful' AI fonts used by reflex: Space Grotesk, Geist, Instrument Serif, Fraunces, Poppins, Montserrat
- Purple, violet or indigo as the accent and any purple-to-blue or purple-to-pink gradient
- Cream background with a terracotta accent
- Gradient-filled headline text
- Glassmorphism (backdrop blur on translucent panels) and colored glow shadows
- Blurred color blobs, grid or dot pattern backgrounds
- Emoji as icons and the sparkle icon
- Icons inside pastel rounded squares above each feature
- rounded-2xl plus shadow-lg on every card
- A small pill badge ('New', 'Introducing v2') above the headline
- Copy-paste effect components from Aceternity UI or Magic UI
- hover:scale on cards and transition-all
- Hype words: "unlock", "seamless", "supercharge", "elevate", "revolutionize", "effortless", "next-gen", "all-in-one"
- Placeholder content: Lorem ipsum, John Doe, Acme, invented stats like '10,000+ happy users'
- The new 'tasteful' AI font (found in this project)
- No type scale (found in this project)
- Frosted glass panels (found in this project)
- Emoji used as icons (found in this project)
- Three equal feature cards (found in this project)
- CSS spacing off the grid (found in this project)

## Accessibility and motion

- Visible focus style on every interactive element (2px ring in the accent color, 2px offset).
- Text contrast at least 4.5:1. Hit targets at least 44px on touch screens.
- Alt text on every meaningful image. Semantic HTML: header, nav, main, section, table.
- Motion only when it explains a change. Respect prefers-reduced-motion. Transition specific properties, never 'all'.

## Before you finish

Check your own output against the design system above. Every font, size, color, spacing value and radius must come from it. Remove anything on the 'Never use' list. Then list any place where you broke a rule and why.

These rules outrank any styling words in the task. If the task and the rules disagree, follow the rules and say which part of the task you did not follow.

## Machine-readable design system

Save this block as `handmade.system.json` in the project root. `handmade check` uses it to verify that every font, color, size, spacing value and radius comes from this system.

```json
{
  "handmade_system": 1,
  "mood": "warm",
  "theme": "light",
  "fonts": {
    "display": "Zilla Slab",
    "body": "Commissioner",
    "mono": "Red Hat Mono"
  },
  "colors": {
    "paper": "#f6f9f8",
    "surface": "#ebf0ee",
    "line": "#d1dbd7",
    "ink": "#14241d",
    "muted": "#5a7268",
    "accent": "#2d5a47",
    "on-accent": "#ffffff",
    "accent-2": "#955b56",
    "danger": "#bf2c22",
    "success": "#22772e",
    "warning": "#915a08",
    "raised": "#fdfefe",
    "accent-soft": "#ebf5f0",
    "accent-strong": "#1f3f32",
    "success-soft": "#ebf9ed",
    "warning-soft": "#fbf4e9",
    "danger-soft": "#fbeae9",
    "neutral-50": "#f6f8f8",
    "neutral-100": "#eef1f0",
    "neutral-200": "#dde4e1",
    "neutral-300": "#c4cfcb",
    "neutral-400": "#a1afab",
    "neutral-500": "#7d8c87",
    "neutral-600": "#5f6d68",
    "neutral-700": "#44504c",
    "neutral-800": "#2c3532",
    "neutral-900": "#191f1d",
    "chart-1": "#2d5a47",
    "chart-2": "#9c4e82",
    "chart-3": "#8a964b",
    "chart-4": "#4e799c",
    "chart-5": "#aa183d"
  },
  "type_scale_px": [
    13,
    16,
    20,
    24,
    32,
    40,
    48
  ],
  "spacing_px": [
    8,
    16,
    24,
    32,
    48,
    64,
    96,
    128
  ],
  "radius_px": {
    "controls": 8,
    "containers": 12
  },
  "shadows": {
    "raised": "0 1px 2px rgba(20, 36, 29, 0.06), 0 2px 8px -2px rgba(20, 36, 29, 0.06)",
    "overlay": "0 16px 40px -12px rgba(20, 36, 29, 0.22), 0 4px 12px -4px rgba(20, 36, 29, 0.08)"
  },
  "depth": "shadows"
}
```


Saved the design system to /Users/mwangi/Downloads/handmade-0.3.0/examples/booking/handmade.system.json. handmade_check will use it.
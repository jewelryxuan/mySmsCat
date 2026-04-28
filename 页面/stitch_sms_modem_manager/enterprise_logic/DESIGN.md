---
name: Enterprise Logic
colors:
  surface: '#f9f9f9'
  surface-dim: '#dadada'
  surface-bright: '#f9f9f9'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f3f3'
  surface-container: '#eeeeee'
  surface-container-high: '#e8e8e8'
  surface-container-highest: '#e2e2e2'
  on-surface: '#1a1c1c'
  on-surface-variant: '#414755'
  inverse-surface: '#2f3131'
  inverse-on-surface: '#f1f1f1'
  outline: '#727786'
  outline-variant: '#c1c6d7'
  surface-tint: '#0059c7'
  primary: '#0057c2'
  on-primary: '#ffffff'
  primary-container: '#006ef2'
  on-primary-container: '#fefcff'
  inverse-primary: '#afc6ff'
  secondary: '#266d00'
  on-secondary: '#ffffff'
  secondary-container: '#85fa51'
  on-secondary-container: '#287100'
  tertiary: '#b71423'
  on-tertiary: '#ffffff'
  tertiary-container: '#db3239'
  on-tertiary-container: '#fffbff'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#d9e2ff'
  primary-fixed-dim: '#afc6ff'
  on-primary-fixed: '#001a43'
  on-primary-fixed-variant: '#004398'
  secondary-fixed: '#88fd54'
  secondary-fixed-dim: '#6de039'
  on-secondary-fixed: '#062100'
  on-secondary-fixed-variant: '#1a5200'
  tertiary-fixed: '#ffdad7'
  tertiary-fixed-dim: '#ffb3ae'
  on-tertiary-fixed: '#410005'
  on-tertiary-fixed-variant: '#930016'
  background: '#f9f9f9'
  on-background: '#1a1c1c'
  surface-variant: '#e2e2e2'
typography:
  h1:
    fontFamily: Inter
    fontSize: 30px
    fontWeight: '600'
    lineHeight: 38px
  h2:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  h3:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 22px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 20px
  label-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 14px
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 12px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  unit: 4px
  margin-page: 24px
  gutter-grid: 16px
  padding-card: 20px
  sidebar-width: 240px
  sidebar-collapsed: 64px
---

## Brand & Style

This design system is built upon a **Corporate Modern** aesthetic, prioritizing clarity, efficiency, and data density. It is designed for enterprise users who require a high degree of "information scent" and a reliable, predictable interface for managing complex workflows. 

The visual language draws inspiration from the Ant Design philosophy—balancing technical rigor with human-centric accessibility. The UI evokes a sense of stability and institutional trust through a structured grid, ample but controlled whitespace, and a high-contrast color palette that guides the eye toward critical actions and status indicators.

## Colors

The color palette centers on a **Primary Deep Blue** (#1677ff) to signify professionalism and action. The interface relies on a tiered neutral system to establish hierarchy:
- **Background:** A soft **Light Gray** (#f5f5f5) provides a low-strain canvas for high-density information.
- **Surface:** Pure white (#ffffff) is reserved for cards and interactive components to create "islands" of focus.
- **Semantic Feedback:** **Success Green** (#52c41a) and **Error Red** (#ff4d4f) are used strictly for status updates and destructive actions to maintain their psychological impact.
- **Text:** Dark Charcoal (#262626) for primary legibility and Mid-Gray (#8c8c8c) for meta-information and labels.

## Typography

This design system utilizes **Inter** for its exceptional legibility and systematic structure. The type scale is optimized for dashboard environments where horizontal space is at a premium.

- **Headlines:** Use a semi-bold weight (600) to anchor sections and page titles.
- **Body Text:** The default size is set to 14px (body-md) to ensure high data density without compromising readability.
- **Labels:** Medium weight (500) is used for button labels and form headers to distinguish them from static body text.
- **Monospace (Optional):** For data tables and ID strings, use a system monospace font to ensure character alignment.

## Layout & Spacing

The layout philosophy follows a **fixed-sidebar with fluid-content** model. The primary navigation is anchored to the left, providing a consistent entry point across all modules.

- **Sidebar:** Fixed width of 240px with a high-contrast treatment (either dark or very light) to separate navigation from data.
- **Main Canvas:** Uses a 12-column fluid grid. Content is organized into cards separated by 16px gutters.
- **Rhythm:** An 8px/4px base unit ensures consistent vertical rhythm. Standard page margins are set to 24px to provide a breathable frame for dense data tables.

## Elevation & Depth

Hierarchy is established through **Ambient Shadows** and tonal layering. Rather than heavy skeuomorphism, the design system uses depth to indicate interactivity and focus.

- **Level 0 (Background):** The Light Gray (#f5f5f5) base layer.
- **Level 1 (Cards/Surface):** Pure white surfaces with a very soft, diffused shadow (0px 2px 8px rgba(0, 0, 0, 0.06)). This elevation is used for the primary workspace.
- **Level 2 (Dropdowns/Modals):** Floating elements use a more pronounced shadow (0px 4px 12px rgba(0, 0, 0, 0.12)) and a 1px border (#d9d9d9) to ensure separation from the card layer.
- **Interactions:** Buttons should have a subtle shadow that disappears on "press" to simulate physical tactile feedback.

## Shapes

The shape language is defined by a consistent **8px (0.5rem)** radius. This "Rounded" setting strikes a balance between the clinical feel of sharp corners and the overly playful nature of pill shapes.

- **Standard Components:** Buttons, Input fields, and Checkboxes utilize the 8px radius.
- **Large Containers:** Dashboard cards and modals also adhere to the 8px radius for consistency.
- **Small Elements:** Tooltips and tags may use a smaller 4px radius to maintain visual proportion.

## Components

- **Buttons:** Primary buttons use a solid Deep Blue fill with white text. Secondary buttons use a white background with a light gray border and blue text. All buttons feature a 0.3s transition on hover.
- **Cards:** The core container of the dashboard. Includes a mandatory padding of 20px and an optional 1px border if placed on white backgrounds.
- **Input Fields:** Use a 1px border (#d9d9d9). On focus, the border changes to Primary Blue with a subtle blue "glow" (outline-offset).
- **Sidebar Navigation:** Active states are indicated by a 3px vertical "accent bar" on the left edge and a light blue background tint (#e6f4ff).
- **Data Tables:** Row heights should be kept compact (40px-48px). Use a subtle divider line (#f0f0f0) rather than zebra striping to maintain a clean aesthetic.
- **Chips/Tags:** Used for status. They should feature low-saturation background tints of the semantic colors (e.g., light green background for Success Green text).
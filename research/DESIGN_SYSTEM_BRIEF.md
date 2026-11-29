# Milestone 8A design-system brief

No application colours, fonts, themes, navigation styling or page layouts are selected in M7. The manuscript's academic typography and scientific plots do not establish an application brand. The researcher will direct the visual identity through references, concepts, screenshots and iterative review.

M8A should explore a small set of distinct creative directions for a premium scientific instrument, then agree information architecture, interaction principles and a design system before extensive frontend implementation. Functional modules are Predict, Discover, Explore, Chemical Space, Experimental Planner and Research; their grouping and navigation remain open. User approval of a concrete visual direction is required before M8B.

The future `DESIGN_SYSTEM.md` should define reusable tokens/components for colour and contrast, typography, spacing, surfaces/borders, buttons, form controls, navigation, scientific data tables, periodic-table cells, chemical graph nodes/edges, uncertainty/interval presentation, motion, accessibility, responsive behaviour and light/dark decisions. Do not fill those sections with arbitrary defaults now.

Scientific conventions should remain consistent across any aesthetic: formulas and units stay legible; numerical precision reflects the task; predicted versus measured and in-sample versus new-query states remain distinct; interval methods name their compatible point; unsupported capabilities display a reason rather than a zero; colours never carry meaning alone. Canonical identities/provenance may be revealed progressively without overwhelming the primary interaction. The engine returns data, not chart layout or final presentation strings.

Plan keyboard-accessible selection/periodic-table/graph interactions, screen-reader equivalents for charts, visible focus, text explanations for uncertainty, reduced-motion support and useful empty/loading/error states. Explain known-training, unseen-element, missing-feature and numerical-support flags without inventing a universal reliability threshold. A PCA view must not imply a confidence landscape.

M8B should connect the approved design to live inference through a thin transport. M8C supports substantial researcher-led redesign with stable Git checkpoints. M8D refines scientific interaction, motion, accessibility, responsiveness and performance. Neither decorative animation nor stylistic consistency may erase scientific qualifications. Final theme, typography, page structure and visual concepts remain decisions for the researcher.

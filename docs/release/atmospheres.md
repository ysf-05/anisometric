# Material Atmospheres · design review

**17 December 2026.** The three studies run inside the development server. The normal site keeps the approved home composition, the existing Research narrative and the standard investigation and discovery workspaces. The studies are a choice for the researcher before a wider implementation.

## Try the same work in each environment

Start the existing authorised local application with its normal verified scientific service. Append the paths below to the development origin. The example links request one genuine investigation or one candidate screen and default to bundled structure lookup. They require the local models. No individual predictions are embedded in these studies.

| Direction | Investigate | Discover | What to judge |
| --- | --- | --- | --- |
| Optical Depth | `/?studio=optical&sample=zno#analysis` | `/?studio=optical&sample=pool#discover` | Does the dark stage keep attention on the sites? Can you read a close group of estimates easily? |
| Mineral Dawn | `/?studio=dawn&sample=zno#analysis` | `/?studio=dawn&sample=pool#discover` | Does the left specimen plate work better alongside the reading column? Try checking an interval in bright light. |
| Crystalline Atmospheres | `/?studio=crystal&sample=zno#analysis` | `/?studio=crystal&sample=pool#discover` | Does the side rail keep the specimen clear? Does the warm horizon help you move from the question to the distribution? |

Use the header swatches or Personalise to change direction while retaining the same calculation. In Investigate, rotate the model, hide an element, check its atomic fraction, then inspect the source. On a phone the prediction shortcut jumps past the structure record. In Discover, select an estimate, move one position with the keyboard, open Investigate and return. Edit the objective to change the shaded window. Changing the input list clears the old curve.

The horizontal axis represents the unadjusted prediction in the displayed units. The vertical axis counts valid input rows whose estimate is at or below the indicated value. A tie creates a single larger step. The arrow controls can reach every row, including aliases. Failed rows remain in the original results. The shaded band is an inclusive target range when applicable. Eligibility, uncertainty and ranking have their own existing controls. A point inside the band is insufficient to establish suitability.

## Artwork and optics

The six WebP files in [the study directory](../../apps/anisometric/src/studio) are original illustrations generated with OpenAI image generation for this review. They are independent of the scientific source data. They make no claim about a compound, its appearance, a crystal system or any experimental observation. There are no assets from the visual reference site.

| Artwork | Investigate | Discover |
| --- | --- | --- |
| Optical Depth | metal.webp · stepped, iridescent metallic growth | optical.webp · blue cleavage and a refracted edge |
| Mineral Dawn | frost.webp · polarised-light-inspired dendrites | dawn.webp · champagne quartz facets |
| Crystalline Atmospheres | crystal.webp · illuminated microscopic landscape | opal.webp · spectral light on a fracture |

The originals were encoded at 1902 × 827 or 1942 × 809. Only the selected workspace image is requested on first entry, about 79–207 KiB. The backgrounds use CSS masking. The chamber uses a separate light on the existing Three.js geometry and a pointer-responsive rim outside the WebGL canvas. No displacement filter touches a site, label, interval or axis. Reduced transparency removes the backdrop. The fallback remains readable without blur. A second WebGL pass and a new animation runtime would add cost without making the object easier to inspect.

## Motion and performance review

| Priority | Interaction | Implementation and check |
| --- | --- | --- |
| 1 | Carry a selection into Investigate | Native View Transitions share the formula heading for pointer activation. No model request waits on animation. Keyboard, reduced motion and unsupported browsers update directly. The formula moves for 270 ms and the page fades for 180 ms. |
| 2 | Inspect an estimate | Pointer motion previews the nearest value on the true horizontal scale. Selection updates the same row index and canonical identifier as the interval list. No visual interpolation of predictions. |
| 3 | Inspect a site | Manual orbit stays immediate. Opt-in rotation pauses outside the viewport and when the document is hidden. The ornamental rim is independent of the camera. |

In local Chromium with software WebGL, the three 1.3-second samples produced 77, 78 and 76 browser animation callbacks respectively. The 95th percentile callback gaps were 18, 30 and 18 ms. The viewer limits automatic rotation to 30 updates per second. These short runs measure browser scheduling. They do not establish GPU throughput, sustained mobile performance or remote inference latency. All three paused off-screen, resumed on return and suppressed the image under emulated reduced transparency.

Review captures cover 320, 390, 768, 820 and 1440 CSS pixels on both workspaces in each direction. Live captures and scientific outputs stay outside the repository. The [browser checks](../../apps/anisometric/tests/browser/atmospheres.spec.ts) cover a single prediction across changes of direction, the exact selected row on return, ties and errors, keyboard use, rotation and a narrow layout. The [release checks](readiness.md) and [deployment constraints](domain.md) still apply.

## After the researcher chooses

1. **Turn the chosen pair into a shared system.** Keep the chosen light and dark surfaces independent of chemical colour encoding. Move the selected tokens and motion into the existing application styles. Remove the development picker, example triggers and unused images. Preserve the wireframes and the order of Research experiments. Recheck focus, sticky controls, long formulas, print and all failure states.
2. **Link the investigation.** Carry the active candidate by response, row and canonical identity from search through Discover and Compare. Link the atomic fraction inspector to site visibility only on explicit action. Keep descriptor values drawn from supported outputs. Never infer missing positions or transfer site labels between independent structures.
3. **Build the Explore atlas.** Use one selection across the chemical map, network, periodic table and table rows. A movable lens should report actual visible row counts, element filters and range boundaries. Provide a keyboard-accessible equivalent. During a projection change keep scales visible and let points move only when a valid ID connects both endpoints. Otherwise fade between labelled views.
4. **Synchronise Compare.** Offer linked camera orientation with separate reset and an explicit scale choice. Use common numeric axes for compatible units, label unavailable intervals and retain independent citations. Preserve Projects as a compact list. Test export, restoration, invalid earlier runs and storage isolation.
5. **Verify before release.** Compare responses against the frozen local service, including malformed inputs, ties, missing structures and conditional temperature estimates. Measure on real mobile hardware and Safari as well as desktop Chromium. Compare cold loads and interactions against the unstyled route. Check keyboard-only and screen-reader workflows. Keep the public build free of private files and unapproved endpoints. No changes to DNS, service plans or repository visibility are part of this study.

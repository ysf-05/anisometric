# Material Atmospheres

On 17 December 2026 the researcher chose Mineral Dawn for light mode and Optical Depth for dark mode after reviewing three studies. Both share a layout, Newsreader headings, Geist controls and Geist Mono readouts. The controls call these appearances Light and Dark. Personalise remains available at narrow widths. Both use the original light investigation layout with a large specimen on the left, camera controls underneath and an open evidence column on the right. Narrow screens stack these regions with a shortcut to the estimate. A saved preference takes priority over system appearance. The former blue and purple accent choices are retired.

## Reviewing the workspaces

| Workspace | Interaction to check | Light and dark artwork |
| --- | --- | --- |
| Home | Turn the two linked wire forms with a pointer or keyboard. On small screens they sit above the formula field. | morning and night |
| Investigate | Compare the interval with its source, rotate the independent reference structure and inspect an atomic site. The ring around the specimen is decorative. | frost and chamber |
| Discover | Jump between stages with the keyboard and check the active stage follows scrolling. Select an estimate, open the corresponding input row and return. | dawn and optical |
| Explore | Element bars show row counts on a shared scale from zero to the highest count. Choose Inspect region. Drag, tap or use arrow keys. Change the radius and select a candidate from the list. Escape closes the lens from the plot. | crystal and night |
| Compare | Select a row on the shared axis and trace the highlighted column through the evidence tables. | dawn and metal |
| Research | Switch the opening experiment between properties. The standalone release has the same paired artwork and keeps the existing sequence of experiments. | crystal and opal |
| Shortlist, Projects and tour | Verify that saved work can be read against the quieter background. | crystal and optical for the shortlist, frost and metal elsewhere |

The [nine WebP illustrations](../../apps/anisometric/src/studio) are original artwork created with OpenAI image generation. They depict imagined mineral environments. They make no claim about the displayed sample or microscopy. No reference-site assets are included. The main entry uses CSS masks and pointer lighting around the existing viewer. The separate Research build verifies the two allowed illustrations by hash. No new graphics runtime or hosted asset service is required.

## Scientific boundaries

The Discover plot counts valid input rows with an estimate at or below each horizontal position. Equal estimates make one taller step. Each alias remains reachable. Invalid rows stay in the original results. The shaded target band is inclusive and separate from eligibility, uncertainty and ranking. The Explore lens compares visible point centres against the circle after the current pan and zoom. It measures screen distance only. Neither visualisation modifies model inputs. Colour changes preserve scientific element identities and the visible-light spectrum.

Native View Transitions carry the selected formula into Investigate on supported pointer interactions. Keyboard activation and reduced motion follow the direct update path. Reduced transparency removes atmospheric backdrops. Automatic specimen rotation is optional and pauses off screen. The home artwork weighs about 77 KiB in light mode or 96 KiB in dark mode. The largest background is the 272 KiB dark chamber.

## Verification and release

Run the [interaction tests](../../apps/anisometric/tests/browser/atmospheres.spec.ts) against the authorised local app. Development links `/?sample=zno#analysis` and `/?sample=pool#discover` invoke the local scientific service for fixed examples with offline structure lookup. Live captures, individual predictions and browser traces stay outside the repository. The [release checks](readiness.md) and [hosting limits](domain.md) still apply.

Before public release, repeat the keyboard and touch workflows on physical phones, check Safari and screen readers, and profile sustained rendering on a low-power device. Compare theme switches against the same saved calculation, including conditional temperature estimates and unavailable structures.

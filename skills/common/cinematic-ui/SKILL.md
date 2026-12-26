---
name: directing-cinematic-ui
description: Art-direct a cinematic page, launch, app moment or interactive product story. Use for a memorable opening composition, visual concept, responsive framing, choreographed motion, scroll storytelling or a redesign that feels generic. Pair with Playwright for rendered review. Use the regular UI skill for routine layout cleanup.
---

# Directing cinematic UI

Give the viewer one thing to remember and one action they can take. Make
that action work before adding motion. Keep the existing product, user
intent and accessibility preferences in view throughout.

## Start with the moment

Open the running page at phone and desktop widths. Identify what the
product can actually show. A route that closes a loop, a visible edit, a
finished build or a printed ticket can carry the composition. Ask what
someone should understand from a single still with all sound muted.

Write a short working brief. Include the audience, the decision, the real
object in frame, the visual change that demonstrates value and the place
the eye should land afterward. For a small change keep this internal.
For a blank canvas, sketch two distinctly different compositions in words.
Choose the one whose imagery does more work for the product.

**Example** — An overnight rail search needs to explain when the traveler
wakes up. Open on a deep blue map cut by one thin warm route. Hold the
arrival city fixed while a daylight edge moves toward it. Resolve to the
actual arrival time and a visible fare button. The product supplies both
the visual subject and the answer.

## Compose the still before the sequence

1. **Set the frame.** Choose an aspect ratio, horizon or alignment line,
   subject position and protected area for copy. Identify the most valuable
   pixel in the asset. Keep that point visible at the narrowest crop.
2. **Establish depth.** Separate a quiet field, the object with the most
   detail and one foreground cue. Give them a shared light direction or
   a consistent graphic convention. Remove layers that compete with controls.
3. **Control contrast.** Reserve the largest jump in brightness, size or
   sharpness for the focal point. Set type from the longest real title.
   Place live text on a predictable surface. Check contrast over the
   brightest and darkest frames.
4. **Make it specific.** Replace generic dashboard tiles or stock filler
   with a real output, instrument, annotated detail or product screenshot.
   Use owned or licensed source material. Document any placeholder and
   its intended replacement. Avoid baking actionable text into an image.
5. **Review the opening at thumbnail scale.** Can a viewer pick the
   subject and primary action in a second? Hide the headline for one pass.
   If the image could sell any product, revisit the subject.

For a new direction, use the [composition studies](STUDIES.md). For an
existing design system, preserve its type, spacing and control conventions.
An intense launch page can lead to a quiet, efficient working screen.

## Choreograph a change the user can follow

Map each meaningful beat to a concrete product state. Keep a persistent
object in a stable position across a cut. Use motion to show where
something came from, what changed or where to look next. A single
well-timed reveal is often enough.

| Beat | Rail example | User control |
|---|---|---|
| First paint | Route, arrival and fare are legible on the poster | Search and fare work immediately |
| Selection | The chosen route gains emphasis while the city stays fixed | Another selection supersedes it |
| Resolution | Dawn crosses the route and the new time settles | Back restores the previous selection |
| Reduced motion | Swap directly to the final route and time | Same controls and information |

- For scroll scenes, draw the start, midpoint and end at real viewport
  heights. Let normal scrolling reach the content below. Support reverse
  scroll, deep links, resize and keyboard navigation.
- For transitions, update the underlying state first. Animate a visual
  representation of it. Cancel previous work on repeated input and remove
  temporary layers after completion, interruption or navigation.
- Prefer transforms and opacity when they serve the effect. Measure on a
  constrained device before adding blur, video, WebGL or large canvases.
  Reserve image space and provide a first-frame poster and failed-load
  state. Pause offscreen media. Keep audio opt-in.
- Honor reduced motion in CSS **and** JavaScript. Skip parallax, camera
  travel and autoplay. Keep content visible even if animation setup fails.
  Provide a pause control for ongoing movement.

## Reframe for the device

At 390px, decide which detail can replace the wide establishing view.
Move the text above or below the object when an overlay loses contrast.
Check the safe area, wrapping, zoom, virtual keyboard and touch behavior.
Test wide landscape and short laptop heights as well. A desktop crop
shrunk to a phone is rarely the right composition.

## Check the words in the frame

When copy editing is in scope, use [editing-prose-with-riff](https://github.com/wdm0006/python-skills/blob/main/skills/common/riff/SKILL.md) on the visible
strings. Keep a mapping from each phrase to its component. Preserve the
fare, time zone, plan limits and accessibility text. Rerender the longest
headline and action label after editing. A shorter sentence can still wrap
badly or imply a guarantee the product cannot make.

## Screen the result

Capture the same state before and after. Use [verifying-ui-with-playwright](https://github.com/wdm0006/python-skills/blob/main/skills/common/playwright/SKILL.md)
for web surfaces. For native apps use the appropriate simulator or device.
Inspect the actual images. At each width, review the first useful frame,
the transition midpoint, the settled state and the reduced-motion path.
Also try a slow asset load and a second click halfway through.

Record the weakest frame and make one targeted revision. Review that
frame again. If rendering is unavailable, identify the unverified states.
Deliver the implementation, a short explanation of the composition, image
paths and the checks performed. Include any remaining asset or performance
limitations. Never claim visual success from a build result alone.

Inspiration: [Cinematic UI](https://github.com/akseolabs-seo/cinematic-ui).

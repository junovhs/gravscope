# Gravscope case study editorial guide

Owner direction, December 4, 2026. Applies to the public case studies, their index summaries, image captions, and deep dives. This is a communication standard, not a change to the scientific evidence gates or the research team's priorities.

## The voice

Write like an enthusiastic, careful science communicator explaining something wonderful to a curious person who is not an astronomer. Think of the clarity, curiosity, visual storytelling and sense of scale found in Veritasium and Kurzgesagt, rather than imitating their exact words or persona. Use complete sentences and natural spoken language. Aim for wonder earned by facts, not hype. Keep Gravscope's own voice.

- Lead with a concrete, surprising observation or question: what is visible, what it means, and why someone should care. Let the picture and the science carry the excitement.
- Use short, coherent paragraphs and ordinary words. Explain a term on first use if readers need it (for example, "neutral hydrogen gas" or "the amount a nearby star shifts against more distant objects"). Avoid fragments, jargon-filled introductions, internal ticket numbers, pipeline logs and project-management language in the main story.
- Make scale tangible. Where supported, use light-travel time, comparisons, distances, sizes or relatable thought experiments. Distinguish measured values, literature estimates, conditional interpretations and analogies.
- Be confident about established facts, candid about uncertainty. Never turn a beautiful image into a discovery claim, a model output into a confirmed measurement, or an untested hypothesis into a fact. Never imply an exhaustive search of prior imagery without evidence.
- Acknowledge observers, catalogs, prior researchers, observatories and image creators clearly; link primary sources close to the relevant claims. Identify display processing and avoid implying that generated/interpolated pixels are additional observed detail.

## The two-layer structure

1. **Opening:** Introduce the object with a vivid, accurate hook. Keep its principal identifier and alternate identifiers searchable in the title/metadata. Put the image or interactive viewer near the top, with a short explanation of what the reader sees.
2. **Main story:** Use reader-oriented headings and complete sentences. Explain the object, what makes it interesting, what the observations reveal and how scientists know. Treat individual questions as a natural progression.
3. **Technical callouts:** Give specialists the real detail, without forcing every visitor to wade through it. Use clearly labeled, accessible, expandable or visually separated technical notes placed next to the relevant story. These can contain exact ICRS coordinates, catalog cross-identifications, filters, pixel scales, FITS/WCS provenance, physical models, assumptions, equations, measured values and units, residuals, uncertainty, limits and citations. Do not simplify these details at the expense of accuracy. Use tables when they improve lookup. Keep raw receipts/logs linked rather than pasted wholesale.
4. **Return to plain language:** Immediately after a technical detour, continue the human-readable narrative. Explain what the findings mean and what they do not mean.
5. **Conclusion:** Recap the central insight in conversational language. Connect it back to the picture or a bigger scientific question. Give the reader something memorable to take away, not a status report or a sales pitch.

The page must make sense even if a visitor never expands a technical note. No separate duplicate hero image solely to show an alternate view; use a single integrated comparison when appropriate. Keep source credits visible without expanding a callout. Ensure any interactive comparison works from the deployed site without fragile external hotlinks, has keyboard-accessible controls, and retains a useful noninteractive fallback. Verify the final deployed view on desktop and mobile whenever available; do not equate an offline demo or successful commit with a live test.

## Example

**Story:** "Galaxies do not have hard edges. Even outside the visible stars, radio telescopes can detect a much larger disk of gas."

**Technical note:** State the published H I and optical radius definitions, their ratio, survey and instrument, exact citation, and applicable uncertainties.

**Plain-language takeaway:** "The photograph shows us the stars, but there is more galaxy out there than our eyes can see."

## Before publishing

Read the main story aloud. Does it sound like a person explaining science? Can a non-specialist understand the article from beginning to end without opening the technical notes? Can a specialist inspect the underlying data, methods, citations and limitations? Verify every numerical claim and distinguish actual observations, literature findings, predictions, and display processing. Preserve the original report and negative results. Follow the [visual publishing guide](visual-publishing.md) and existing research directives. The [ESO 300-014 case study](deep-dives/eso-300-014.html) demonstrates the intended structure.

# Literary-to-Cinema Veo Prompt Guide

When converting a literary excerpt into Google Veo video prompts, follow these rules:

1. **Ground Every Shot in Plot Motifs**:
   - Extract concrete physical details from the surrounding chapter (weather, lighting, time of day, clothing, props, posture) rather than generic abstract scenery.
   - Use a 2-shot structure when the quote reflects a transition or memory:
     - **Shot 1 (~5–6s)**: The memory, trial, or sensory anchor mentioned in the quote.
     - **Shot 2 (~8s)**: The present reflective moment and gaze toward the motif.

2. **Strict No-Text-in-Frame Rule**:
   - Always include `"no text, no subtitles, no watermarks, no captions, no titles"` in every Veo prompt. AI video generators distort CJK characters; all text is rendered crisply in post-production via Pillow.

3. **Period & Film Aesthetics**:
   - Specify era, lens, and film stock (e.g., *"1950s Showa-era Japan, 35mm Kodak film grain, natural overcast/dusk lighting, anamorphic depth of field, subtle handheld stability"*).
   - Describe ambient audio cues explicitly (e.g., *"natural crashing ocean waves and wind, no music, no dialogue"*) so Veo's native audio matches `final_ambient.mp4`.

4. **Pacing & Framing for Ending Crossfade**:
   - End the final shot with a calm, steady composition (e.g., subject looking toward the horizon, gentle camera stillness in the final 2 seconds) so crossfading into the darkened literary endcard feels seamless.

# Village scene library

A modular library of clean environment plates. Backgrounds must not contain featured characters; incidental crowds should be avoided so characters can be composited and reused.

## Scene families

| ID | Scene | Story uses | Suggested variants |
|---|---|---|---|
| ENV-VIL-001 | Main village square / banyan tree | introductions, meetings, gossip, comedy | dawn, noon, dusk, night; wide, medium, close |
| ENV-VIL-002 | Tea stall exterior | conversations, jokes, village news | open/closed shutters, morning/evening, front/3-quarter |
| ENV-VIL-003 | Tea stall interior | intimate dialogue, reactions | counter view, seating view, stove close-up |
| ENV-VIL-004 | Paddy fields | farming, lessons, emotional scenes | sunrise, golden hour, cloudy, monsoon |
| ENV-VIL-005 | Farm path / irrigation bund | walking conversations, journeys | wide path, crop-level, canal-side |
| ENV-VIL-006 | Traditional house courtyard | family stories, daily life | rangoli morning, afternoon shade, festive decor |
| ENV-VIL-007 | Village street | arrivals, chases, transitions | tiled houses, lane bend, market end |
| ENV-VIL-008 | Panchayat office | decisions, debates, announcements | exterior, meeting room, veranda |
| ENV-VIL-009 | Government school | teacher/student stories | classroom, corridor, playground, gate |
| ENV-VIL-010 | Weekly market | commerce, humour, community | vegetable stalls, textile stalls, crowd-free master |
| ENV-VIL-011 | Bus stop | departures, arrivals, waiting | sunny, rainy, night-lit |
| ENV-VIL-012 | Village pond / tank | reflective stories, leisure | steps, bank, sunrise, sunset |
| ENV-VIL-013 | Temple street / temple exterior | festivals, community, devotional stories | normal day, festival lights, dawn; respectful depiction |
| ENV-VIL-014 | Hand pump / water point | everyday comedy, neighbour interaction | open yard, shaded wall, morning |
| ENV-VIL-015 | Cowshed / dairy yard | milkman, livestock, rural routines | clean yard, shed interior, early morning |
| ENV-VIL-016 | Bullock-cart road | travel, farming, transitions | fields, tree avenue, dusty road |
| ENV-VIL-017 | Veranda / raised platform | storytelling, elders' conversations | day, rain, lantern evening |
| ENV-VIL-018 | Village edge / hill view | dramatic reveals, endings | sunrise, sunset, storm clouds |

## Asset tiers

1. **Master plate** — clean 16:9 or 9:16 scene, no people, stable architecture and geography.
2. **Camera variants** — wide establishing, medium, close/insert, reverse angle. Keep landmarks consistent.
3. **Time/weather variants** — dawn, day, golden hour, night; clear, overcast, rain. Change lighting without redesigning the place.
4. **Depth layers** — foreground, midground, background where practical, for parallax and character placement.
5. **Prop overlays** — removable items such as tea glasses, benches, baskets, lamps, carts; keep them separate from the master where feasible.

## Continuity rules

- Every location gets a permanent ENV ID and a short geography description (where doors, windows, road, tree, counter and horizon sit).
- Left/right orientation must be documented; do not mirror a scene if it reverses story geography.
- Keep an empty character-safe zone in the foreground or midground.
- Match horizon height, lens feel, lighting direction and scale between camera variants.
- Avoid readable AI-generated signage. Add Telugu text later as a designed overlay.
- Save clean plates without characters, captions, logos or watermarks.
- Each generated asset gets a manifest and human approval before becoming canonical.

## Selection metadata

Every scene manifest should include: `environment_id`, `location_type`, `story_moods`, `time_of_day`, `weather`, `camera_angle`, `aspect_ratio`, `character_safe_zone`, `continuity_group`, `asset_version`, `approval_status`, `sha256`.

## Initial generated concept sheet

The 4×4 concept collage is a visual direction board only. Crop/recreate each panel as an individual clean plate, remove any accidental people or malformed text, then approve each separately. Do not use the full collage as a production background.

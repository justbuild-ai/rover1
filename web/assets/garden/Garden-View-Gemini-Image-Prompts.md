# ROVER1 garden view: Gemini image prompts

Save every image in this folder (web/assets/garden/) with the exact filename shown. PNG or JPG are both fine.
One image per prompt, a new Gemini chat for each unless the step says "edit". Then run:
`swift tools/scenery_assets.swift web/assets/garden web/assets/garden/out magenta`

Shared look (written into each prompt): realistic photograph of a sunny backyard garden, morning sun from the
LEFT, soft shadows to the right, natural colours, seen from very low (a small robot's camera, about 15 cm up).
Cutouts use a flat MAGENTA background (#FF00FF), because garden things are green.

---

## 1. horizon.jpg

Ultra-wide panoramic photograph of a sunny backyard garden, 4:1 aspect ratio, seen from a small robot's camera
about 15 cm above a mown lawn. The lawn fills the lower part, then flower beds, low shrubs, a wooden fence and a
few trees along a low horizon line in the lower third of the image, clear blue sky above. Morning sun from the
left, soft shadows falling to the right. Realistic photograph, sharp, natural colours. The left and right edges
must match seamlessly so the image can wrap around 360 degrees. No people, no pets, no house close up, no text.

## 2. ground.jpg

Seamless tileable texture of a mown green lawn seen from directly above, square 1:1. Short healthy grass with a
few clover leaves, tiny daisies and small bare patches, realistic photograph detail, even coverage with no single
dominant feature. Morning sun from the left. No objects, no shadows of people, no text. The texture must tile
seamlessly on all four edges.

## 3. obstacle1.png ... obstacle6.png  (one prompt each)

Base (replace OBJECT with the item below): A single OBJECT isolated on a flat pure magenta background (#FF00FF),
fully visible with empty magenta space around it. Realistic photograph, morning sunlight from the left, shaded
right side, low camera angle slightly above it. No ground, no shadow on the background, no text, no logos.
- obstacle1: terracotta flower pot with red geraniums
- obstacle2: galvanized metal watering can
- obstacle3: grey garden stone, smooth and rounded
- obstacle4: old tree stump with bark
- obstacle5: coiled green garden hose on a small reel
- obstacle6: small wooden garden planter box with herbs

## 4. rover-straight.png, rover-left.png (rover-right is mirrored by the tool)

rover-straight.png (new chat): A small basic four-wheeled hobby robot car seen from directly BEHIND and slightly
above, driving straight away from the camera, so its rear faces the camera and its front sensor faces away.
Isolated on a flat pure magenta background (#FF00FF), the whole car visible with empty space around it. Simple
open design like a classroom robotics kit: a flat black acrylic chassis with two decks held by brass standoffs, a
blue microcontroller board and a battery pack on top, four bright yellow geared motors with chunky black rubber
wheels, a few neat coloured wires, and a small ultrasonic sensor with two round silver "eyes" on a servo at the
front. Realistic product photograph, morning sunlight from the left, sharp detail. No text, no logos, no ground,
no shadow on the background.

rover-left.png (EDIT mode: upload rover-straight.png): Edit this exact image. Keep the car 100% identical: same
design, parts, colours, wheels, size, lighting and the same flat magenta (#FF00FF) background. Change ONLY the
viewing angle: rotate the car about 20 degrees to the LEFT on the spot, so it drives away toward the upper left
and a little of its right side becomes visible. Do not add or remove parts.

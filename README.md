# Eagle Galaxies: AI foundation shade matching

Helps women find their foundation shade from a selfie. Measures skin depth and undertone, ranks
the closest shades, and has a Claude-powered assistant that explains the result and answers questions.

```
apps/web   Next.js 16 + Tailwind v4: landing page and /shade-match flow
apps/api   FastAPI: colour pipeline, shade matching, AI assistant
infra/     scripts (shade importer, reference shade generator)
docs/      API contract, privacy
```

## How the match works

1. **Quality gate**: rejects dark or unreadable photos; warns on blur, glare and uneven light.
2. **Skin sampling**: YuNet face detection (OpenCV) finds the eyes, nose and mouth, and both
   cheeks are measured. A tapped point overrides this; with no face found, the centre of the photo
   is used. Pixels are filtered with a skin-colour mask, then a robust median is taken in CIELAB.
   If one cheek is much darker than the other, the user is told the light is coming from the side.
3. **Lighting correction**: the colour of the light is estimated from the whites of the eyes and
   neutral background pixels, and 70% of the cast is removed from the skin. Readings outside the
   natural skin-hue range are flagged, and the quiz then decides undertone.
4. **Depth**: Individual Typology Angle (ITA°), a standard dermatology scale from fair to deep.
5. **Undertone**: hue angle from the photo, blended with the questionnaire (veins, jewellery,
   sun reaction, greyish foundations). Disagreement lowers confidence and tells the user.
6. **Matching**: CIEDE2000 colour distance to shades in the user's undertone family (plus neutral).
   When photo and quiz disagree, the best shade for the photo's reading is offered as an alternative.
7. **AI assistant**: Claude explains the result and answers follow-ups using only those numbers
   and matches. It never sees the photo.

## Run locally

```bash
# API
cd apps/api
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
export ANTHROPIC_API_KEY=...        # optional: without it the assistant returns a friendly 503
.venv/bin/uvicorn app.main:app --reload --port 8000
.venv/bin/python -m pytest          # tests

# Web (second terminal)
cd apps/web
npm install
npm run dev                         # http://localhost:3000
```

## Deploy and iOS app

The website and API deploy together to Vercel (`vercel.json`), and
`apps/mobile` is a Capacitor iOS app that opens the deployed site. Steps are
in [docs/deployment.md](docs/deployment.md).

## Shade data

Matches come from **6,697 foundation shades from 106 brands** (Fenty, MAC, Maybelline, L'Oréal,
NARS, Dior, Juvia's Place and more), imported from The Pudding's 2021 Sephora/Ulta dataset (MIT
licence) by `infra/scripts/import_pudding_shades.py`. The colours come from retailer swatch photos,
so they are shown as approximate and users are told to swatch before buying. Measured brand data
can be added alongside it. See `apps/api/app/data/shades/README.md`.

## Third-party data and models

- `apps/api/app/models/face_detection_yunet_2023mar.onnx`: OpenCV's YuNet face detector
  (MIT licence, from [opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)).
- `apps/api/app/data/shades/pudding_2021.json`: derived from The Pudding's
  [foundation-names data](https://github.com/the-pudding/data/tree/master/foundation-names)
  (MIT License, Copyright (c) 2019 The Pudding).

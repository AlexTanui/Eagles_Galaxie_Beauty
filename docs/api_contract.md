# API contract

Base URL: `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`). Interactive docs: `/docs`.

## `POST /analyse` (multipart/form-data)

| Field | Required | Values |
|---|---|---|
| `image` | yes | JPG / PNG / WebP selfie, max 10 MB |
| `session_id` | no | From `POST /sessions`; created automatically if omitted |
| `sample_x`, `sample_y` | no | 0–1 position of the tapped skin point (send both). Overrides automatic face detection |
| `vein_colour` | no | `blue`, `purple`, `green`, `mixed` |
| `jewellery` | no | `silver`, `gold`, `both` |
| `sun_reaction` | no | `burns`, `burns_then_tans`, `tans`, `rarely_burns` |
| `skin_looks_greyish` | no | `yes`, `no` |

200 response: `session_id`, `confidence` (0–0.95), `profile` (depth, depth_level 1–6, undertone,
image_undertone, questionnaire_undertone, agreement, photo_reliable, ita, hue, chroma), `skin` (`lab`, `hex`),
`sampling` (`method`: `face` | `tap` | `centre`; `regions`: measured boxes as `[x0, y0, x1, y1]` fractions of the photo; `cast`: the lighting tint
that was corrected, or null),
`recommendations` (5 shades, each with `delta_e` = CIEDE2000 distance, always in the stated undertone's
family), `alternative` (best shade for the photo's undertone when it disagrees with the quiz, else null),
`warnings`, `summary` (says to retake instead of recommending when confidence < 0.4 or the best ΔE > 7).

Errors: `422` with a user-facing `detail` string when the photo can't be analysed (too dark, no skin
found, unreadable file), `404` for an unknown session, `413` / `415` for size / type.

## `POST /assistant/chat` (JSON)

```json
{ "session_id": "...", "messages": [{ "role": "user", "content": "..." }] }
```

Send `messages: []` to get the AI explanation of the results. The conversation may start with the
assistant's explanation; the last message must be from the user. Returns `{ "reply": "..." }`,
or `503` with a friendly `detail` when the AI is unavailable or not configured.

## Other

- `POST /sessions` → `{ session_id }`
- `GET /results/{session_id}` → the last analysis (404 once it expires, default 7 days)
- `DELETE /results/{session_id}` → 204; deletes the session and its result (404 if unknown)
- `GET /health`

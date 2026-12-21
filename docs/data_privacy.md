# Data privacy

- **Selfies are not stored.** The image is decoded in memory, reduced to one skin colour
  (three L\*a\*b\* numbers) and discarded within the request.
- **Claude never sees the photo.** The AI assistant receives only the measured numbers, the
  tone profile, the shade matches and the user's chat messages.
- Results (the numbers above plus shade matches) are saved in SQLite keyed by a random
  session id. No name, email or account is attached.
- **Retention:** results are deleted automatically after `RESULT_TTL_HOURS` (default 7 days).
- **Deletion:** the results page has a "Delete my results" button, which calls
  `DELETE /results/{session_id}` and removes the row immediately.
- Skin tone is sensitive personal data. Before adding accounts, add an explicit consent step.

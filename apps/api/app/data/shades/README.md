# Shade tables

Every `*.json` file in this folder is loaded by `app/pipeline/matcher.py` at startup. Tables marked
`"fallback": true` are used only when no other table is present.

| File | Shades | Colours | Source |
|---|---|---|---|
| `pudding_2021.json` | 6,697 from 106 brands | approximate | The Pudding, see below |
| `eagle_reference.json` | 80 | reference (not real products) | `infra/scripts/generate_reference_shades.py`; fallback only |

Each shade carries a `colour_source`, which the app shows to users:

- `measured`: colour measured from the product (spectrophotometer on a swatch card). Set `verified: true`.
- `approximate`: a real product whose colour came from a retailer swatch photo. Users are told to swatch before buying.
- `reference`: the generated scale; shows the colour to look for, not a product.

## pudding_2021.json

Imported from The Pudding's [foundation-names dataset](https://github.com/the-pudding/data/tree/master/foundation-names)
(`allShades.csv`, Sephora and Ulta US, January 2021) by `infra/scripts/import_pudding_shades.py`,
pinned to commit `b82e60f`. Rebuild with:

```bash
apps/api/.venv/bin/python infra/scripts/import_pudding_shades.py
```

- **Licence:** MIT License, Copyright (c) 2019 The Pudding. Keep this notice with the data.
- **Undertone:** from the retailer's shade description where it says so (84%), else a single-letter
  code suffix such as `10C` (1%), else the swatch colour (15%; never olive from colour alone).
- **Skipped:** 53 swatches whose colour can't be foundation (failed extraction) and 66 duplicates.
- **Limits:** colours come from product photos, so they are approximate; shades from 2021 may have
  been renamed, reformulated or discontinued; US retailers only. Brand names are trademarks of
  their owners and are used only to identify products.

## Adding measured brand data

Create `<brand>.json`:

```json
{
  "source": {"id": "brand-2026", "name": "How it was measured", "colour_source": "measured"},
  "shades": [
    {
      "brand": "Brand",
      "product": "Product line",
      "shade_name": "Shade name",
      "shade_code": "Code",
      "description": "The brand's own description (optional)",
      "undertone": "cool | neutral | warm | olive",
      "hex": "#c68e6f",
      "lab": [62.1, 14.3, 22.8],
      "verified": true
    }
  ]
}
```

`lab` is optional: if it is missing it is computed from `hex`. Prefer measured L\*a\*b\* values:
measure the product on a swatch card under D65 light. Set `verified: true` only for measured data.

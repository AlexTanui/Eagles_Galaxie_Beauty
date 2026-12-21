# Shade tables

Every `*.json` file in this folder is loaded by `app/pipeline/matcher.py` at startup.

`eagle_reference.json` is a **generated reference scale**, not real products. It is produced by
`infra/scripts/generate_reference_shades.py`. Recommendations come from it until real brand data
is added.

## Adding a brand

Create `<brand>.json`:

```json
{
  "source": "how the colours were measured (spectrophotometer, swatch photo + colour card, ...)",
  "shades": [
    {
      "brand": "Brand",
      "product": "Product line",
      "shade_name": "Shade name",
      "shade_code": "Code",
      "undertone": "cool | neutral | warm | olive",
      "hex": "#c68e6f",
      "lab": [62.1, 14.3, 22.8],
      "verified": true
    }
  ]
}
```

`lab` is optional: if it is missing it is computed from `hex`. Prefer measured L\*a\*b\* values.
Website swatch images are colour-graded for marketing and are **not** reliable sources. Measure
the product on a swatch card under D65 light, or use data the brand publishes.
Set `verified: true` only for measured data.

# Westmount Dishes

An English-language Shanxi food catalogue styled as a Michelin folio. Browse eight regional dishes by food group, search ingredients and example venues, filter by place, dietary label and price band, and expand a dish for ingredients, restaurant examples and an indicative yuan price range.

## Run locally

From this folder, start a local server:

```sh
python3 -m http.server 4173
```

Then open `http://localhost:4173`.

## Design guide

Open `design-style-guide.html` for the standalone Michelin folio website style guide. It covers visual tokens, content hierarchy, responsive patterns, accessibility and sources.

## Content notes

- Dish photographs are AI-created editorial illustrations stored in `public/images`.
- Prices are indicative CNY ranges, not live menu prices.
- Food groups describe editorial groupings, not measured nutritional values.
- Restaurant examples, ingredients and vegan status may vary by preparation; confirm current details with the venue.

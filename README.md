# MCC Codes

A parser and structured dataset of **Merchant Category Codes** merged from the [CitiBank Merchant Category Codes](https://www.citibank.com/tts/solutions/commercial-cards/assets/docs/govt/Merchant-Category-Codes.pdf) and the [Visa Merchant Data Standards Manual](https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf). The CitiBank source covers Visa, MasterCard, and TSYS payment brands with required abbreviations.

## Website

A searchable web UI is deployed at [GitHub Pages](https://matthewscholefield.github.io/visa-mcc-codes/).

## Hosted Dataset

The parsed JSON is available directly:

- **JSON:** <https://matthewscholefield.github.io/visa-mcc-codes/mcc-codes.json>
- **Gzip:** <https://matthewscholefield.github.io/visa-mcc-codes/mcc-codes.json.gz>

### Schema

Each entry is keyed by its MCC code and is either a **category** or a **company**:

```jsonc
{
  "entries": {
    "5812": {
      "type": "category",
      "code": "5812",
      "title": "Eating Places, Restaurants",
      "description": "…",
      "included_sectors": ["…"],
      "similar_merchants": [{ "code": "5811", "description": "…" }]
    },
    "3000": {
      "type": "company",
      "code": "3000",
      "merchant_name": "UNITED AIRLINES",
      "merchant_label": null
    }
  }
}
```

## Parser CLI

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), and `pdftotext` (from [poppler](https://poppler.freedesktop.org/)).

```sh
# Install dependencies
uv sync

# Download the latest PDF and parse it
uv run mcc-parse

# Parse a local PDF file
uv run mcc-parse path/to/manual.pdf -o output.json

# Also write dataset into the web app's public folder
uv run mcc-parse --web
```

## Web UI

The `web/` directory contains a React + Vite app with search, filtering, and JSON preview.

```sh
cd web
npm ci
npm run dev        # development server
npm run build      # production build
```

Deployment to GitHub Pages happens automatically via `.github/workflows/deploy.yml` on push to `main`.

## Running Tests

```sh
uv run pytest
```

## License

This project is not affiliated with Visa or CitiBank. Data is sourced from the publicly available Visa Merchant Data Standards Manual and CitiBank Merchant Category Codes references.

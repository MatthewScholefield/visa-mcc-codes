from __future__ import annotations

import argparse
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

CITIBANK_PDF_URL = (
    "https://www.citibank.com/tts/solutions/commercial-cards/assets/docs/govt/"
    "Merchant-Category-Codes.pdf"
)

VISA_PDF_URL = (
    "https://usa.visa.com/content/dam/VCOM/download/merchants/"
    "visa-merchant-data-standards-manual.pdf"
)


def _download_pdf(url: str, dest: Path) -> None:
    print(f"Downloading PDF from {url}...", file=sys.stderr)
    try:
        subprocess.run(
            ["curl", "-fsSL", "-o", str(dest), url],
            check=True,
        )
    except FileNotFoundError:
        print("Error: curl is required for downloading. Please install it.", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error: failed to download PDF: {e}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse MCC data from a PDF into structured JSON."
    )
    parser.add_argument(
        "input",
        type=Path,
        nargs="?",
        default=None,
        help="Path to a MCC PDF file. If omitted, downloads the latest.",
    )
    parser.add_argument(
        "--source",
        choices=["citibank", "visa"],
        default="citibank",
        help="Data source to parse (default: citibank).",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output JSON file path (defaults to stdout).",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indentation level (default: 2).",
    )
    parser.add_argument(
        "--web",
        type=Path,
        nargs="?",
        const=Path("web/public"),
        default=None,
        help="Also write mcc-codes.json and mcc-codes.json.gz to the given directory (default: web/public).",
    )
    args = parser.parse_args()

    pdf_path = args.input

    if pdf_path is None:
        url = CITIBANK_PDF_URL if args.source == "citibank" else VISA_PDF_URL
        tmp_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp_pdf.close()
        pdf_path = Path(tmp_pdf.name)
        try:
            _download_pdf(url, pdf_path)
        except Exception:
            pdf_path.unlink(missing_ok=True)
            sys.exit(1)
    else:
        if not pdf_path.exists():
            print(f"Error: input file not found: {pdf_path}", file=sys.stderr)
            sys.exit(1)

    with tempfile.NamedTemporaryFile(
        suffix=".txt", delete=False, mode="w"
    ) as tmp:
        tmp_path = Path(tmp.name)

    downloaded = args.input is None
    try:
        subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), str(tmp_path)],
            check=True,
        )
        if args.source == "citibank":
            from mcc_parser.citibank_parser import parse_file
        else:
            from mcc_parser.parser import parse_file
        data = parse_file(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)
        if downloaded:
            pdf_path.unlink(missing_ok=True)

    json_str = data.model_dump_json(indent=args.indent)

    if args.output:
        args.output.write_text(json_str + "\n", encoding="utf-8")
        print(f"Wrote {len(data.entries)} entries to {args.output}", file=sys.stderr)
    else:
        print(json_str)

    if args.web:
        args.web.mkdir(parents=True, exist_ok=True)
        json_path = args.web / "mcc-codes.json"
        gz_path = args.web / "mcc-codes.json.gz"
        json_path.write_text(json_str + "\n", encoding="utf-8")
        with open(gz_path, "wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gf:
                gf.write(json_str.encode("utf-8"))
        print(f"Wrote {len(data.entries)} entries to {json_path} and {gz_path}", file=sys.stderr)

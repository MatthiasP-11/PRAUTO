"""Owner, 15 Dec: after every move, send the owner a picture of the quotation sheet.

    python3 quotation/snapshot.py 1388 1398      # -> quotation/snapshots/rows_1388-1398.png

Asks comp_receiver.gs (q_snapshot) for Google's own PDF of the header row and the written rows of
"Prod research_OFFIC_CH" (columns A to "FB link"), turns both into pictures and stacks them.
The picture comes from the sheet itself, not from our own data. Send it to the owner (SendUserFile).
"""
import base64, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "competitor_list"))
from rx import rx


def png(pdf_b64, tmp, name):
    pdf = Path(tmp) / f"{name}.pdf"
    pdf.write_bytes(base64.b64decode(pdf_b64))
    subprocess.run(["pdftoppm", "-png", "-r", "110", str(pdf), str(Path(tmp) / name)], check=True)
    pages = sorted(Path(tmp).glob(f"{name}*.png"))
    out = Path(tmp) / f"{name}_all.png"  # several pages (many rows) are stacked; white edges are trimmed
    subprocess.run(["convert", *map(str, pages), "-trim", "-append", str(out)], check=True)
    return out


def main(a, b):
    r = rx({"action": "q_snapshot", "from": a, "to": b})
    if not r.get("ok"):
        sys.exit(f"no picture: {r}")
    out = ROOT / "quotation" / "snapshots" / f"rows_{a}-{b}.png"
    out.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        head, rows = png(r["header_pdf"], tmp, "head"), png(r["rows_pdf"], tmp, "rows")
        subprocess.run(["convert", str(head), str(rows), "-gravity", "west", "-background", "white",
                        "-append", "-bordercolor", "white", "-border", "12", str(out)], check=True)
    for i, row in enumerate(r["rows"]):  # text check next to the picture
        print(a + i, "|", " | ".join(row[1:3]), "|", row[12] if len(row) > 12 else "", "|", len(row[-1].splitlines()), "ad links")
    print(out)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))

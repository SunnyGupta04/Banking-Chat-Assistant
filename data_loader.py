# Reads every SBI PDF in the data folder, plus any typed-in .txt notes, and saves the text to one file.
from pathlib import Path
from pypdf import PdfReader

data_dir = Path("data")
parts = []

for pdf_path in sorted(data_dir.glob("*.pdf")):
    reader = PdfReader(pdf_path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    parts.append(f"=== SOURCE: {pdf_path.name} ===\n{text}")

# Typed-in text for PDFs that are images (no readable text layer)
for txt_path in sorted(data_dir.glob("*.txt")):
    if txt_path.name == "sbi_rules.txt":
        continue
    text = txt_path.read_text(encoding="utf-8")
    parts.append(f"=== SOURCE: {txt_path.name} ===\n{text}")

(data_dir / "sbi_rules.txt").write_text("\n\n".join(parts), encoding="utf-8")
print(f"Saved {len(parts)} documents to data/sbi_rules.txt")
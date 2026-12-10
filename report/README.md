# Report and slides

Both are generated from the result tables, so the text cannot quote a number
that the data does not contain. Outputs go to `submission/` (not in git).

```bash
bash scripts/reproduce.sh                                   # tables and figures
docker run --rm -v "$PWD:/work" -w /work p04-champsim:1 bash -c \
  "pip install -q --break-system-packages python-docx && python3 report/build_report.py submission/S5CSPE04_ABL2_1SI24CS001_AadilMajeed.docx"
python report/build_slides.py submission/S5CSPE04_ABL2_1SI24CS001_AadilMajeed.pptx   # needs python-pptx
powershell -ExecutionPolicy Bypass -File report/to_pdf.ps1  # Word and PowerPoint to PDF
```

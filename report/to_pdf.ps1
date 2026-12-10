# Convert the built report (.docx) and slides (.pptx) to PDF with the Office
# installation already on the machine. Usage:  powershell -File report\to_pdf.ps1
$dir = Join-Path (Split-Path $PSScriptRoot -Parent) "submission"
$base = "S5CSPE04_ABL2_1SI24CS001_AadilMajeed"

$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $doc = $word.Documents.Open((Join-Path $dir "$base.docx"), $false, $true)
    $doc.SaveAs([ref](Join-Path $dir "$base.pdf"), [ref]17)
    "report pages: " + $doc.ComputeStatistics(2)
    $doc.Close($false)
} finally { $word.Quit() }

$ppt = New-Object -ComObject PowerPoint.Application
try {
    $pres = $ppt.Presentations.Open((Join-Path $dir "$base.pptx"), $true, $false, $false)
    $pres.SaveAs((Join-Path $dir "${base}_slides.pdf"), 32)
    "slides: " + $pres.Slides.Count
    $pres.Close()
} finally { $ppt.Quit() }

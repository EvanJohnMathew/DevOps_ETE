# Refresh the table of contents with Word and export the PDF (with heading bookmarks).
# usage: powershell -File export_report.ps1 <report.docx> <report.pdf>
param([string]$Docx, [string]$Pdf)
$Docx = (Resolve-Path $Docx).Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx)
    foreach ($n in 1, 2) {
        $s = $doc.Styles.Item("TOC $n")
        $s.Font.Name = "Calibri"
        $s.Font.Size = if ($n -eq 1) { 11 } else { 10 }
        $s.Font.Bold = ($n -eq 1)
        $s.ParagraphFormat.SpaceBefore = if ($n -eq 1) { 8 } else { 0 }
        $s.ParagraphFormat.SpaceAfter = 2
    }
    $doc.TablesOfContents.Item(1).Update()
    $doc.Fields.Update() | Out-Null
    $doc.TablesOfContents.Item(1).Update()
    $doc.Save()
    # 17 = PDF; CreateBookmarks 1 = from headings
    $doc.ExportAsFixedFormat($Pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    "pages: " + $doc.ComputeStatistics(2)
    $doc.Close(0)
} finally {
    $word.Quit()
}

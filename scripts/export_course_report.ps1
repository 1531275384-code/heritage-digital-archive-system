param(
    [string]$Document = "docs/course_design_report.docx",
    [string]$Pdf = "docs/course_design_report.pdf"
)
$ErrorActionPreference = "Stop"
$source = (Resolve-Path -LiteralPath $Document).Path
$target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Pdf)
$writer = New-Object -ComObject KWPS.Application
$existing = $writer.Documents.Count
try {
    $report = $writer.Documents.Open($source)
    try {
        if ($report.TablesOfContents.Count -ne 1) {
            throw "Expected one automatic table of contents."
        }
        $report.TablesOfContents.Item(1).Update()
        $report.Repaginate()
        $report.TablesOfContents.Item(1).UpdatePageNumbers()
        $report.Save()
        $report.ExportAsFixedFormat($target, 17)
    }
    finally {
        $report.Close(0)
    }
}
finally {
    if ($existing -eq 0) {
        $writer.Quit()
    }
}

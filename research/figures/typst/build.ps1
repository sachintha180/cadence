$typst = "C:\Users\Sachintha's PC\AppData\Local\Microsoft\WinGet\Packages\Typst.Typst_Microsoft.Winget.Source_8wekyb3d8bbwe\typst-x86_64-pc-windows-msvc\typst.exe"
Set-Location "$PSScriptRoot\.."
& $typst compile --format png --ppi 600 --root . typst/fig1_pipeline.typ fig1_pipeline.png
& $typst compile --format png --ppi 600 --root . typst/fig2.typ fig2b_embedding_vs_f0.png
& $typst compile --format png --ppi 600 --root . typst/fig3.typ fig3_stage_costs.png

# Read by latexmk on this computer, on Overleaf, and in GitHub Actions.
$pdf_mode = 1;                 # pdfLaTeX; "latexmk -pdfxe" selects XeLaTeX
$bibtex_use = 2;
@default_files = ('main.tex', 'novelty.tex');
$clean_ext = 'bbl lof pag run.xml synctex.gz ttt';

# The class loads Wiley_logo.eps. Keep the converted copy newer than the EPS, so
# that no Ghostscript run is needed after a fresh clone.
utime undef, undef, glob('images/*-eps-converted-to.pdf');

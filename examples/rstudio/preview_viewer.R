# Runs warming.py the way the RStudio IDE does, without the IDE: Python hosted
# by R through reticulate, with RSTUDIO set. RStudio's Viewer is stood in for by
# a recorder that keeps each page graph() shows, in examples/rstudio/.capture/
# as viewer-1.html, viewer-2.html, and so on, to open in a browser.
#
#   Rscript examples/rstudio/preview_viewer.R      (from the repository root)
#
# Needs R with the reticulate and rstudioapi packages, and a Python with
# canvasxpress[rstudio]: reticulate uses RETICULATE_PYTHON if it is set, such as
#   RETICULATE_PYTHON=.venv/Scripts/python.exe    (Windows)
#   RETICULATE_PYTHON=.venv/bin/python            (macOS, Linux)

.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths()))
library(reticulate)

capture <- file.path("examples", "rstudio", ".capture")
dir.create(capture, recursive = TRUE, showWarnings = FALSE)
unlink(file.path(capture, "viewer-*.html"))

shown <- 0
assignInNamespace(
  "viewer",
  function(url, height = NULL) {
    shown <<- shown + 1
    page <- file.path(capture, sprintf("viewer-%d.html", shown))
    file.copy(url, page, overwrite = TRUE)
    message("Viewer page ", shown, ": ", page)
  },
  ns = "rstudioapi"
)

# canvasxpress recognizes the IDE by this variable, which RStudio sets.
Sys.setenv(RSTUDIO = "1")
py_run_file(file.path("examples", "rstudio", "warming.py"))

if (shown == 0) stop("warming.py showed nothing in the Viewer")
message(shown, " Viewer page(s) in ", capture)

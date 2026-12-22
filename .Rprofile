# Runs when R starts in this repository, such as when canvasxpress-python.Rproj
# is opened in RStudio. It has reticulate run Python with the repository's
# .venv (created by the setup scripts), where canvasxpress is installed, unless
# a Python has already been chosen with RETICULATE_PYTHON.
local({
  if (!nzchar(Sys.getenv("RETICULATE_PYTHON"))) {
    for (python in c(".venv/Scripts/python.exe", ".venv/bin/python")) {
      if (file.exists(python)) {
        Sys.setenv(RETICULATE_PYTHON = normalizePath(python, winslash = "/"))
        break
      }
    }
  }
})

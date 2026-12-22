# Installs the R packages the RStudio example needs, if they are missing:
# reticulate (runs Python inside R) and rstudioapi (shows pages in the Viewer).
# Run by setup.sh and setup.bat; you can also run it yourself with Rscript.

lib <- Sys.getenv("R_LIBS_USER")
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .libPaths()))

needed <- setdiff(c("reticulate", "rstudioapi"), rownames(installed.packages()))
if (length(needed) > 0) {
    message("Installing R packages: ", paste(needed, collapse = ", "))
    install.packages(needed, lib = lib, repos = "https://cloud.r-project.org")
} else {
    message("R packages reticulate and rstudioapi are already installed.")
}

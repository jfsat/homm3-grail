# version.py - Single source of truth for Grail's version and update source.
#
# Release process: bump __version__, commit, then push a tag "v<version>".
# GitHub Actions builds the Windows .exe and Linux binary and attaches them to the release,
# and installed copies pick the new release up through the built-in updater.
__version__ = "1.1.0"

# "<owner>/<repo>" on GitHub. Releases of this repository are what the updater installs.
GITHUB_REPO = "jfsat/homm3-grail"

APP_NAME = "Grail"
APP_TAGLINE = "HoMM3 Trainer"

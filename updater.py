# updater.py - Self-update from GitHub Releases.
#
# Each release carries one file per platform (see ASSET_NAMES). The packaged trainer asks the
# GitHub API for the latest release, and if it is newer than the running version it downloads
# that file next to the running executable, checks its size and SHA-256 digest, swaps it in
# and relaunches. Copies run from source are pointed at `git pull` instead.
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

import app_paths
from version import __version__, GITHUB_REPO

ASSET_NAMES = {
    "win": "Grail.exe",
    "linux": "Grail-linux-x86_64",
}
USER_AGENT = f"Grail-Updater/{__version__}"
RELEASES_PAGE = f"https://github.com/{GITHUB_REPO}/releases/latest"


class UpdateError(Exception):
    pass


class UpdateInfo:
    def __init__(self, version, notes, page_url, asset_url, asset_size, sha256):
        self.version = version
        self.notes = notes
        self.page_url = page_url
        self.asset_url = asset_url
        self.asset_size = asset_size
        self.sha256 = sha256


def parse_version(text):
    nums = [int(n) for n in re.findall(r"\d+", str(text).split("-")[0].split("+")[0])[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def platform_asset_name():
    return ASSET_NAMES["win"] if app_paths.IS_WINDOWS else ASSET_NAMES["linux"]


def can_self_update():
    """Only packaged builds replace themselves; source checkouts update with git."""
    return app_paths.IS_FROZEN


def is_configured():
    return not GITHUB_REPO.startswith("OWNER/")


def _get(url, timeout, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    return urllib.request.urlopen(req, timeout=timeout)


def check_for_update(timeout=10):
    """Returns UpdateInfo when a newer release exists, None when up to date. Raises UpdateError."""
    if not is_configured():
        raise UpdateError("No GitHub repository is configured in version.py.")
    url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    try:
        with _get(url, timeout) as resp:
            data = json.load(resp)
    except Exception as e:
        raise UpdateError(f"Could not reach GitHub: {e}") from e

    tag = data.get("tag_name") or ""
    if parse_version(tag) <= parse_version(__version__):
        return None

    wanted = platform_asset_name()
    asset = next((a for a in data.get("assets", []) if a.get("name") == wanted), None)
    if asset is None:
        raise UpdateError(f"Release {tag} has no {wanted} download.")
    digest = asset.get("digest") or ""
    sha256 = digest.split(":", 1)[1].lower() if digest.startswith("sha256:") else None
    return UpdateInfo(
        version=tag.lstrip("vV"),
        notes=(data.get("body") or "").strip(),
        page_url=data.get("html_url") or RELEASES_PAGE,
        asset_url=asset["browser_download_url"],
        asset_size=int(asset.get("size") or 0),
        sha256=sha256,
    )


def _download(info, dest, progress=None, timeout=30):
    h = hashlib.sha256()
    done = 0
    try:
        with _get(info.asset_url, timeout, accept="application/octet-stream") as resp, open(dest, "wb") as out:
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if progress and info.asset_size:
                    progress(done / info.asset_size)
    except Exception as e:
        raise UpdateError(f"Download failed: {e}") from e
    if info.asset_size and done != info.asset_size:
        raise UpdateError(f"Download incomplete ({done} of {info.asset_size} bytes).")
    if info.sha256 and h.hexdigest() != info.sha256:
        raise UpdateError("Downloaded file failed its checksum; nothing was changed.")


def _old_path(exe):
    return exe + ".old"


def cleanup_previous_update():
    """Remove the executable left behind by the last update (Windows can't delete a running exe)."""
    if not can_self_update():
        return
    try:
        os.remove(_old_path(sys.executable))
    except OSError:
        pass


def install_update(info, progress=None):
    """Download and swap in the new executable, then start it. The caller must exit right after."""
    if not can_self_update():
        raise UpdateError("Running from source: update with `git pull` instead.")
    exe = os.path.abspath(sys.executable)
    new = exe + ".new"
    try:
        _download(info, new, progress)
        if app_paths.IS_WINDOWS:
            # A running .exe can be renamed but not overwritten or deleted.
            old = _old_path(exe)
            try:
                os.remove(old)
            except OSError:
                pass
            os.replace(exe, old)
            try:
                os.replace(new, exe)
            except OSError:
                os.replace(old, exe)  # put the working copy back
                raise
        else:
            os.chmod(new, 0o755)
            os.replace(new, exe)
    except PermissionError as e:
        raise UpdateError(
            f"No permission to replace {exe}. Move the trainer to a folder you own, "
            f"or download the update manually."
        ) from e
    except OSError as e:
        raise UpdateError(f"Could not install the update: {e}") from e
    finally:
        try:
            os.remove(new)
        except OSError:
            pass

    relaunch()


def relaunch():
    exe = os.path.abspath(sys.executable)
    env = dict(os.environ)
    # Tell the PyInstaller bootloader this is a fresh, independent instance rather than a
    # child of the current one (otherwise it would reuse our soon-to-be-deleted temp folder).
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    kwargs = {"env": env, "close_fds": True, "cwd": os.path.dirname(exe)}
    if app_paths.IS_WINDOWS:
        kwargs["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([exe], **kwargs)

"""Conservative, bounded project grouping. Never inspect archive contents."""
from pathlib import Path
from collections import defaultdict
import itertools
import re
from .policy import root_path, scoped, sensitive, Denied, check_cancel
from .files import move_fingerprint, fingerprint_bytes, MAX_FILES, MAX_PLAN_BYTES

VERSION = re.compile(r"^(?P<name>.+?)[ _-]+v?\d+(?:\.\d+){1,3}(?:[ _-](?:alpha|beta|rc)\d*)?$", re.I)
ARCHIVES = {".zip", ".7z", ".rar", ".tar", ".gz"}
MARKERS = {"pyproject.toml", "package.json", "requirements.txt", "cargo.toml", "pom.xml", "dockerfile", "index.html", "readme.md"}

def project_plan(root, stop, ignored_dirs=()):
    base = root_path(root)
    groups = defaultdict(list)
    skipped = []
    checked = 0
    used = 0
    for entry in sorted(itertools.islice(base.iterdir(), MAX_FILES), key=lambda p: p.name.casefold()):
        check_cancel(stop)
        if entry.name.casefold() == "projects":
            continue
        try:
            p = scoped(base, entry.name)
            is_dir = p.is_dir()
            if is_dir and entry.name.casefold() in ignored_dirs:
                continue
            if not is_dir and p.suffix.casefold() not in ARCHIVES:
                continue
            name = p.name if is_dir else p.stem
            match = VERSION.fullmatch(name)
            stem = match["name"] if match else name
            # Unversioned directories must have a recognizable project marker.
            # Versioned directories can be wrappers around an extracted project.
            if is_dir:
                # Recognize a project root or one extracted wrapper level;
                # don't classify arbitrary versioned folders as projects.
                def has_marker(folder):
                    for child in itertools.islice(folder.iterdir(), 100):
                        if child.name.casefold() in MARKERS:
                            try:
                                if scoped(base, str(child.relative_to(base))).is_file():return True
                            except (OSError,Denied):pass
                    return False
                recognized=has_marker(p)
                if match and not recognized:
                    for child in itertools.islice(p.iterdir(), 30):
                        try:
                            child=scoped(base,str(child.relative_to(base)))
                            if child.is_dir() and has_marker(child):
                                recognized=True;break
                        except (OSError,Denied):continue
                if not recognized:continue
            elif not match:continue
            if sensitive(stem):
                continue
            dest = scoped(base, f"Projects/{stem}/{p.name}", exists=False)
            if dest.exists() or any(parent.exists() and not parent.is_dir() for parent in (dest.parent, dest.parent.parent)):
                raise Denied("Destination occupied")
            if checked >= 40 or used >= MAX_PLAN_BYTES:
                break
            checked += 1
            fp = move_fingerprint(base, p, stop, MAX_PLAN_BYTES-used)
            used += fingerprint_bytes(fp)
            groups[stem.casefold()].append((stem, p.name, fp))
        except (Denied, OSError) as exc:
            if len(skipped) < 40:
                skipped.append({"name": entry.name if not sensitive(entry.name) else "(protected entry)", "reason": str(exc)})
    moves = []
    for group in sorted(groups.values(), key=lambda g: g[0][0].casefold()):
        stem = group[0][0]
        for _, name, fp in group:
            if len(moves) >= 40:
                break
            dest = scoped(base, f"Projects/{stem}/{name}", exists=False)
            if not dest.exists():
                moves.append({"from": name, "to": dest.relative_to(base).as_posix(), "fingerprint": fp})
    return {"moves": moves, "skipped": skipped, "note": "Up to 40 candidate projects checked (128 MiB per item, 256 MiB per plan); original names and project trees preserved. Version suffixes group matching names; protected, linked, oversized, ambiguous or occupied items are left alone."}

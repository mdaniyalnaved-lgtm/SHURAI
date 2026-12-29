"""One approved, bounded batch: project grouping plus exact extension folders."""
import itertools
from . import files, projects
from .policy import check_cancel, root_path, scoped, sensitive, Denied

FORMATS = set().union(*files.CATEGORIES.values(), {
    ".odt", ".ods", ".odp", ".epub", ".xls", ".ppt", ".tsv", ".log",
    ".heic", ".avif", ".tif", ".tiff", ".ico", ".webm", ".avi", ".wmv",
    ".m4a", ".aac", ".ogg", ".opus", ".m4v", ".flv", ".bz2", ".xz",
    ".yaml", ".yml", ".xml", ".toml", ".h", ".hpp", ".java", ".rs", ".go",
    ".ipynb", ".cs", ".jsx", ".tsx", ".scss", ".less", ".parquet",
})
# Only direct files in recognized old category folders are reconsidered.
LEGACY = {name.casefold(): exts for name, exts in files.CATEGORIES.items()}
LEGACY["pdfs"] = {".pdf"}
DESTINATIONS = {ext[1:].casefold() for ext in FORMATS} | set(LEGACY) | {"projects"}
MAX_MOVES = 40

def sort_plan(root, stop):
    base = root_path(root)
    entries = list(itertools.islice(base.iterdir(), files.MAX_FILES + 1))
    truncated = len(entries) > files.MAX_FILES
    entries = sorted(entries[:files.MAX_FILES], key=lambda p: p.name.casefold())
    plan = projects.project_plan(base, stop, ignored_dirs=DESTINATIONS)
    moves = plan["moves"]
    used = sum(files.fingerprint_bytes(m["fingerprint"]) for m in moves)
    sources = {m["from"].casefold() for m in moves}
    destinations = {m["to"].casefold() for m in moves}
    project_reasons = {item["name"]:item["reason"] for item in plan["skipped"]}
    skipped = []
    omitted = 0
    pending = False
    scanned = len(entries)

    def skip(entry, reason):
        nonlocal omitted
        if len(skipped) < 40:
            skipped.append({"name": "(protected entry)" if sensitive(entry.name) else entry.relative_to(base).as_posix(),
                            "reason": reason})
        else:
            omitted += 1

    # Reserve versioned archive names for project grouping, never fall back to ZIP.
    def plan_file(entry, allowed=None):
        nonlocal used, pending
        check_cancel(stop)
        rel = entry.relative_to(base).as_posix()
        if rel.casefold() in sources:
            return
        try:
            p = scoped(base, rel)
            if not p.is_file():
                return
            ext = p.suffix.casefold()
            if allowed is not None and ext not in allowed:
                raise Denied("Unexpected format in an old category folder; left untouched.")
            if ext not in FORMATS:
                raise Denied("Unrecognized file format; left untouched.")
            version = projects.VERSION.fullmatch(p.stem) if ext in projects.ARCHIVES else None
            if version and allowed is None:
                raise Denied(project_reasons.get(entry.name,"Versioned project archive not eligible in this batch; left untouched."))
            if version:
                # Preserve project groups even when migrating a legacy Archives folder.
                dest_rel = f"Projects/{version['name']}/{p.name}"
            else:
                dest_rel = f"{ext[1:].upper()}/{p.name}"
            dest = scoped(base, dest_rel, exists=False)
            if dest.exists() or dest_rel.casefold() in destinations or any(
                parent.exists() and not parent.is_dir()
                for parent in dest.parents if parent != base and parent.is_relative_to(base)
            ):
                raise Denied("Destination occupied; original left untouched.")
            if len(moves) >= MAX_MOVES or used >= files.MAX_PLAN_BYTES:
                pending = True
                return
            fp = files.move_fingerprint(base, p, stop, files.MAX_PLAN_BYTES-used)
            used += files.fingerprint_bytes(fp)
            moves.append({"from": rel, "to": dest.relative_to(base).as_posix(), "fingerprint": fp})
            sources.add(rel.casefold())
            destinations.add(dest_rel.casefold())
        except (Denied, OSError) as exc:
            skip(entry, str(exc))

    for entry in entries:
        check_cancel(stop)
        try:
            p = scoped(base, entry.name)
            if p.is_dir():
                if entry.name.casefold() not in DESTINATIONS and entry.name.casefold() not in sources:
                    skip(entry, project_reasons.get(entry.name,"Folder not eligible for safe project grouping; contents preserved."))
                continue
        except (Denied, OSError) as exc:
            skip(entry, str(exc))
            continue
        plan_file(entry)

    for category in entries:
        check_cancel(stop)
        allowed = LEGACY.get(category.name.casefold())
        if allowed is None:
            continue
        try:
            folder = scoped(base, category.name)
            if not folder.is_dir():
                continue
            remaining = max(0, files.MAX_FILES-scanned)
            children = list(itertools.islice(folder.iterdir(), remaining+1))
            incomplete = len(children) > remaining
            if incomplete:
                truncated = True
            children = children[:remaining]
            scanned += len(children)
            # A legacy-looking directory may actually be a project. Never
            # dismantle its root or a tree that could not be fully scanned.
            marker_names={p.name.casefold() for p in children}
            strong_markers=projects.MARKERS-{"readme.md","index.html"}
            if incomplete or (marker_names & strong_markers) or ("src" in marker_names and marker_names & projects.MARKERS):
                skip(category,"Legacy folder is ambiguous or scan incomplete; contents preserved.")
                continue
            for child in sorted(children, key=lambda p:p.name.casefold()):
                plan_file(child, allowed)
        except (Denied, OSError) as exc:
            skip(category, str(exc))

    note = ("Each eligible extension has its own folder (PDF, DOCX, XLSX, PNG, JPG, ZIP, etc.). "
            "Recognized project versions stay together in Projects. Original names preserved; "
            "no recursive flattening, deletion or overwrites. Old category folders remain in place. "
            "Limits: 40 moves, 128 MiB/item, 256 MiB/batch, 2,500 entries.")
    if pending or truncated or len(moves) >= MAX_MOVES or used >= files.MAX_PLAN_BYTES:
        note += " Batch limit reached or more entries may remain. Run again for a new preview."
    if omitted:
        note += f" {omitted} additional skipped entries not displayed."
    return {"moves": moves, "skipped": skipped, "note": note}

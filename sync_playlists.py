import os
import re
from pathlib import Path

SOURCE_DIR = Path("playlists")
TARGET_DIR = Path("Playlist2")


def read_entries(file_path):
    if not file_path.exists():
        return [], ["#EXTM3U\n"]

    lines = file_path.read_text(
        encoding="utf-8-sig"
    ).splitlines(keepends=True)

    header = []
    entries = []
    current = []

    for line in lines:
        if line.startswith("#EXTINF:"):
            if current:
                entries.append(current)
            current = [line]

        elif current:
            current.append(line)

        else:
            header.append(line)

    if current:
        entries.append(current)

    if not header:
        header = ["#EXTM3U\n"]

    return entries, header


def get_channel_name(entry):
    for line in entry:
        if line.startswith("#EXTINF:"):
            if "," in line:
                name = line.split(",", 1)[1].strip()
                return normalize(name)

            match = re.search(r'tvg-name="([^"]+)"', line)
            if match:
                return normalize(match.group(1))

    return None


def normalize(name):
    return re.sub(r"\s+", " ", name.strip()).casefold()


def flatten_entries(entries):
    lines = []
    for entry in entries:
        lines.extend(entry)
    return lines


def sync_file(source_file, target_file):
    source_entries, source_header = read_entries(source_file)
    target_entries, target_header = read_entries(target_file)

    existing_names = {
        get_channel_name(entry)
        for entry in target_entries
        if get_channel_name(entry)
    }

    new_entries = []

    for entry in source_entries:
        name = get_channel_name(entry)

        if not name:
            continue

        if name not in existing_names:
            new_entries.append(entry)
            existing_names.add(name)

    if not new_entries:
        print(f"No new channels: {source_file.name}")
        return False

    # New channels first, old data remains untouched.
    final_content = (
        target_header
        + flatten_entries(new_entries)
        + flatten_entries(target_entries)
    )

    target_file.parent.mkdir(parents=True, exist_ok=True)

    target_file.write_text(
        "".join(final_content),
        encoding="utf-8"
    )

    print(
        f"{source_file.name}: "
        f"{len(new_entries)} new channels added"
    )

    return True


def main():
    if not SOURCE_DIR.exists():
        print("Source playlists folder not found!")
        return

    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    updated = 0

    for source_file in sorted(SOURCE_DIR.glob("*.m3u")):
        target_file = TARGET_DIR / source_file.name

        if sync_file(source_file, target_file):
            updated += 1

    print(f"Sync completed. Updated files: {updated}")


if __name__ == "__main__":
    main()

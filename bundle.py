"""Вбудовує навчальний набір у сторінку або звіряє вже вбудований ZIP."""
import argparse
import base64
import io
import re
import stat
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "SKILL.md",
    "rules.md",
    "verifier.md",
    "demo/check.py",
    "demo/test_check.py",
    "demo/data/a/act.json",
    "demo/data/a/contract.json",
    "demo/data/a/invoice.json",
    "demo/data/b/act.json",
    "demo/data/b/contract.json",
    "demo/data/b/invoice.json",
    "demo/data/c/contract.json",
    "demo/data/c/invoice.json",
)
LINK = re.compile(rb'(?<![\w:-])href="data:application/zip;base64,([A-Za-z0-9+/=]*)"')


def local_file(relative):
    """Не переходимо за посиланнями, зокрема через проміжні теки."""
    current = ROOT
    for part in Path(relative).parts:
        current = current / part
        info = current.lstat()
        attrs = getattr(info, "st_file_attributes", 0)
        if stat.S_ISLNK(info.st_mode) or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Посилання заборонені — {relative}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Потрібен звичайний файл — {relative}")
    return current


def make_zip(files):
    # ZIP_STORED не залежить від версії бібліотеки стиснення.
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_STORED)
    return output.getvalue()


def run(check):
    page = local_file("docs/index.html")
    html = page.read_bytes()
    links = list(LINK.finditer(html))
    if len(links) != 1:
        raise ValueError("Сторінка має містити одне посилання на вбудований ZIP.")

    files = {"agent-lab/" + name: local_file("starter/" + name).read_bytes()
             for name in FILES}
    expected = make_zip(files)
    start, end = links[0].span(1)
    if check:
        actual = base64.b64decode(html[start:end], validate=True)
        # Побайтова рівність охоплює також порядок записів, метадані та коментарі.
        if actual != expected:
            raise ValueError("ZIP відрізняється від набору. Запустіть python bundle.py.")
        with zipfile.ZipFile(io.BytesIO(actual)) as archive:
            if archive.namelist() != list(files):
                raise ValueError("У ZIP інший перелік файлів.")
            for name, data in files.items():
                if archive.read(name) != data:
                    raise ValueError(f"Вміст відрізняється — {name}")
        print(f"Перевірено файлів у ZIP — {len(files)}.")
    else:
        updated = html[:start] + base64.b64encode(expected) + html[end:]
        if updated != html:
            page.write_bytes(updated)
        print(f"Файлів у вбудованому ZIP — {len(files)}.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Звірити ZIP без запису.")
    try:
        run(parser.parse_args().check)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Помилка. {exc.strerror if isinstance(exc, OSError) else exc}\n")

#!/usr/bin/env python3
"""Turn files dropped in inbox/<section>/ into pages on the site.

Drop a PDF (and any images it mentions) into one of:

    inbox/reviews/   inbox/poetry/   inbox/essays/   inbox/travel/

The PDF's *file name* carries the metadata (underscores count as spaces):

    reviews:  Title - Author - 4.5.pdf         (rating 0.0 to 5.0)
    travel:   September 2026 - Title.pdf       (trip dates - title)
    poetry:   Title.pdf
    essays:   Title.pdf

The PDF's *contents* become the page text (bold, italics, indents, paragraphs
and line breaks are kept). To place an image, put its file name in square
brackets on its own line in the PDF, e.g. [Broadway_Tower_at_dusk.heic].
The image's file name (without extension, underscores as spaces) is its caption.

Run from anywhere:  python scripts/process_inbox.py
Exit code is 1 if any file could not be processed (the others still are).
"""
import datetime
import html
import json
import re
import shutil
import statistics
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

import pymupdf
from PIL import Image, ImageOps
import pillow_heif

pillow_heif.register_heif_opener()

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "inbox"
SOURCES = ROOT / "sources"
UPLOADS = ROOT / "assets" / "images" / "uploads"

# inbox folder -> (collection folder, kind)
SECTIONS = {
    "reviews": ("_reviews", "review"),
    "poetry": ("_poems", "poem"),
    "essays": ("_essays", "essay"),
    "travel": ("_travels", "travel"),
}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".heic", ".heif"}
MAX_IMAGE_PX = 2000


class UploadError(Exception):
    pass


# --------------------------------------------------------------------------
# names

def nice(text):
    """Underscores become spaces; tidy whitespace."""
    return re.sub(r"\s+", " ", text.replace("_", " ")).strip()


def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "untitled"


def parse_filename(section, stem):
    parts = [p.strip() for p in nice(stem).split(" - ")]
    meta = {}
    if section == "reviews":
        if len(parts) < 3:
            raise UploadError(
                "review file names need three parts: 'Title - Author - 4.5.pdf'")
        rating = parts[-1]
        if not re.fullmatch(r"[0-5](\.\d)?", rating) or float(rating) > 5:
            raise UploadError(
                f"rating '{rating}' must be between 0 and 5.0 (e.g. 4.5)")
        meta["rating"] = rating if "." in rating else rating + ".0"
        meta["author"] = parts[-2]
        meta["title"] = " - ".join(parts[:-2])
    elif section == "travel":
        if len(parts) < 2:
            raise UploadError(
                "travel file names need 'Dates - Title.pdf', e.g. 'September 2026 - A Week Away.pdf'")
        meta["dates"] = parts[0]
        meta["title"] = " - ".join(parts[1:])
    else:
        meta["title"] = " - ".join(parts)
    if not meta["title"]:
        raise UploadError("could not work out a title from the file name")
    return meta


# --------------------------------------------------------------------------
# images

class Image_:
    def __init__(self, path):
        self.path = path
        self.caption = nice(path.stem)
        self.out_name = None  # set on conversion
        self.url = ""


def index_images(folder):
    index = {}
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
            key = nice(p.stem).lower()
            if key in index:
                raise UploadError(
                    f"two images share the name '{p.stem}' ({index[key].path.name} and {p.name})")
            index[key] = Image_(p)
    return index


def convert_image(img, dest_dir, used_names):
    im = Image.open(img.path)
    im = ImageOps.exif_transpose(im)
    im.thumbnail((MAX_IMAGE_PX, MAX_IMAGE_PX))
    alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
    ext = ".png" if (alpha and img.path.suffix.lower() == ".png") else ".jpg"
    base = slugify(img.caption)
    name, n = base + ext, 2
    while name in used_names:
        name, n = f"{base}-{n}{ext}", n + 1
    used_names.add(name)
    dest_dir.mkdir(parents=True, exist_ok=True)
    if ext == ".png":
        im.save(dest_dir / name, optimize=True)
    else:
        im.convert("RGB").save(dest_dir / name, quality=85, optimize=True)
    img.out_name = name


# --------------------------------------------------------------------------
# PDF -> markdown

class Line:
    __slots__ = ("page", "x0", "y0", "y1", "size", "chars", "bullet")

    def __init__(self, page, x0, y0, y1, size, chars):
        self.page, self.x0, self.y0, self.y1 = page, x0, y0, y1
        self.size, self.chars, self.bullet = size, chars, None


def span_style(span):
    font = span.get("font", "").lower()
    flags = span.get("flags", 0)
    bold = bool(flags & 16) or any(w in font for w in ("bold", "black", "heavy", "semibold"))
    italic = bool(flags & 2) or "italic" in font or "oblique" in font
    return bold, italic


def extract_lines(doc):
    lines = []
    for pno, page in enumerate(doc):
        h = page.rect.height
        d = page.get_text("dict", sort=True)
        for block in d["blocks"]:
            if block.get("type") != 0:
                continue
            for ln in block["lines"]:
                chars, sizes = [], []
                for sp in ln["spans"]:
                    t = sp["text"].replace("\xa0", " ").replace("\xad", "")
                    for lig, plain in LIGATURES.items():
                        t = t.replace(lig, plain)
                    b, i = span_style(sp)
                    for c in t:
                        chars.append((c, b, i))
                        if c.strip():
                            sizes.append(round(sp["size"], 1))
                # trim whitespace
                while chars and not chars[0][0].strip():
                    chars.pop(0)
                while chars and not chars[-1][0].strip():
                    chars.pop()
                if not chars or not sizes:
                    continue
                x0, y0, x1, y1 = ln["bbox"]
                text = "".join(c for c, _, _ in chars)
                # drop bare page numbers in the top/bottom margin
                if re.fullmatch(r"\d{1,4}", text) and (y0 < h * 0.08 or y1 > h * 0.92):
                    continue
                size = Counter(sizes).most_common(1)[0][0]
                lines.append(Line(pno, x0, y0, y1, size, chars))
    return lines


LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi",
             "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}
BULLET_RE = re.compile(r"^([•·◦▪●○■‣\-–—*])\s+")
NUMBER_RE = re.compile(r"^(\d{1,3}[.)])\s+")


def strip_prefix(line, n):
    line.chars = line.chars[n:]
    while line.chars and not line.chars[0][0].strip():
        line.chars.pop(0)


def esc(t):
    t = t.replace("\\", "\\\\")
    for ch in "*_`~":
        t = t.replace(ch, "\\" + ch)
    t = t.replace("<", "&lt;").replace("{", "&#123;")
    return t


def render_runs(chars):
    """chars: list of (char, bold, italic) -> markdown with ** and *."""
    out, i = [], 0
    while i < len(chars):
        j = i
        while j < len(chars) and chars[j][1:] == chars[i][1:]:
            j += 1
        text = "".join(c for c, _, _ in chars[i:j])
        b, it = chars[i][1], chars[i][2]
        core = text.strip()
        if not core:
            out.append(text)
        else:
            lead = text[: len(text) - len(text.lstrip())]
            trail = text[len(text.rstrip()):]
            mark = "***" if (b and it) else "**" if b else "*" if it else ""
            out.append(lead + mark + esc(core) + mark + trail)
        i = j
    return "".join(out)


MARKER_RE = re.compile(r"\[([^\[\]]{1,200})\]")
IMG_EXT_RE = re.compile(r"\.(png|jpe?g|heic|heif)$", re.I)


class Converter:
    def __init__(self, images, poem):
        self.images = images
        self.poem = poem
        self.used = []  # Image_ objects, in order of use

    # -- image markers -----------------------------------------------------
    def find_image(self, inner):
        key = nice(inner).lower()
        key_noext = IMG_EXT_RE.sub("", key)
        img = self.images.get(key_noext)
        if img is None and IMG_EXT_RE.search(inner):
            raise UploadError(
                f"the PDF mentions [{inner}] but no image with that name is in the folder")
        return img

    def chars_with_markers(self, chars):
        """Return markdown for chars, with image markers as \\ufdd0N\\ufdd1."""
        raw = "".join(c for c, _, _ in chars)
        pieces, pos = [], 0
        for m in MARKER_RE.finditer(raw):
            img = self.find_image(m.group(1))
            if img is None:
                continue
            if img not in self.used:
                self.used.append(img)
            pieces.append(render_runs(chars[pos:m.start()]))
            pieces.append(f"﷐{self.used.index(img)}﷑")
            pos = m.end()
        pieces.append(render_runs(chars[pos:]))
        return "".join(pieces)

    def figure(self, idx):
        img = self.used[idx]
        cap = html.escape(img.caption, quote=True)
        return (f'<figure class="inline-figure"><img src="{{{{ \'{img.url}\' | relative_url }}}}" '
                f'alt="{cap}" loading="lazy"><figcaption>{cap}</figcaption></figure>')

    def split_figures(self, md, prefix=""):
        """Split text containing figure placeholders into separate blocks."""
        blocks = []
        for part in re.split(r"(﷐\d+﷑)", md):
            if not part.strip():
                continue
            m = re.fullmatch(r"﷐(\d+)﷑", part)
            blocks.append(self.figure(int(m.group(1))) if m else prefix + part.strip())
        return blocks

    # -- structure ---------------------------------------------------------
    def convert(self, doc):
        lines = extract_lines(doc)
        if not lines:
            raise UploadError("no text found in the PDF (is it a scanned image?)")
        body = Counter(l.size for l in lines for _ in l.chars).most_common(1)[0][0]
        xs = sorted(l.x0 for l in lines)
        margin = xs[int(len(xs) * 0.2)]
        lh = statistics.median(l.y1 - l.y0 for l in lines)
        head_sizes = sorted({l.size for l in lines if l.size >= body * 1.15}, reverse=True)

        # group lines into paragraphs: (kind, [lines])
        paras = []
        for k, L in enumerate(lines):
            text = "".join(c for c, _, _ in L.chars)
            prev = lines[k - 1] if k else None
            cur = paras[-1] if paras else None
            same_page = prev is not None and prev.page == L.page
            gap = (L.y0 - prev.y1) if same_page else None

            if L.size in head_sizes:
                if cur and cur[0] == "h" and cur[1][-1].size == L.size and same_page and gap < 0.5 * lh:
                    cur[1].append(L)
                else:
                    paras.append(["h", [L]])
                continue

            bm, nm = BULLET_RE.match(text), NUMBER_RE.match(text)
            if bm or nm:
                L.bullet = ("- " if bm else nm.group(1).replace(")", ".") + " ")
                strip_prefix(L, len((bm or nm).group(0)))
                paras.append(["li", [L]])
                continue

            if self.poem:
                if cur and cur[0] == "verse" and (not same_page or gap <= 0.5 * lh):
                    cur[1].append(L)
                else:
                    paras.append(["verse", [L]])
                continue

            if cur is None or cur[0] == "h":
                paras.append(["p", [L]])
                continue
            if cur[0] == "li" and same_page and gap < 0.35 * lh:
                cur[1].append(L)  # wrapped list item
                continue
            first_line_indent = prev is not None and L.x0 - prev.x0 > 0.8 * body
            gapped = same_page and gap > 0.35 * lh
            if gapped or first_line_indent:
                paras.append(["p", [L]])
            else:
                cur[1].append(L)

        # render
        out = []
        prev_kind = None
        for kind, ls in paras:
            if kind == "h":
                level = "## " if ls[0].size == head_sizes[0] else "### "
                txt = " ".join("".join(c for c, _, _ in l.chars) for l in ls)
                out.append(("h", level + esc(txt)))
            elif kind == "li":
                md = self.chars_with_markers(self.join_chars(ls))
                blocks = self.split_figures(md)
                first = True
                for b in blocks:
                    if b.startswith("<figure"):
                        out.append(("p", b))
                    else:
                        out.append(("li", (ls[0].bullet if first else "") + b))
                        first = False
            elif kind == "verse":
                chunk = []

                def flush():
                    if chunk:
                        out.append(("p", "  \n".join(chunk)))
                        chunk.clear()
                for l in ls:
                    md = self.chars_with_markers(l.chars)
                    pieces = re.split(r"(﷐\d+﷑)", md)
                    if len(pieces) == 1:
                        n = max(0, min(12, round((l.x0 - margin) / body)))
                        chunk.append("&emsp;" * n + md)
                    else:
                        flush()
                        for p in self.split_figures(md):
                            out.append(("p", p))
                flush()
            else:  # prose paragraph
                md = self.chars_with_markers(self.join_chars(ls))
                quote = len(ls) > 1 and all(l.x0 - margin > 1.8 * body for l in ls)
                blocks = self.split_figures(md, "> " if quote else "")
                for b in blocks:
                    # a paragraph starting with markdown syntax is escaped
                    if not b.startswith(("<figure", "> ")) and re.match(r"^(#|\+|-|>|\d+[.)]\s)", b):
                        b = "\\" + b
                    out.append(("p", b))

        text = ""
        for i, (kind, md) in enumerate(out):
            if i:
                text += "\n" if (kind == "li" and out[i - 1][0] == "li") else "\n\n"
            text += md
        return text.strip() + "\n"

    @staticmethod
    def join_chars(ls):
        chars = []
        for l in ls:
            if chars:
                a, b = chars[-1], l.chars[0]
                style = a[1:] if a[1:] == b[1:] else (False, False)
                chars.append((" ", *style))
            chars.extend(l.chars)
        return chars


# --------------------------------------------------------------------------
# build a page

def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)


def process_pdf(section, pdf, images, now, pdf_count):
    collection, kind = SECTIONS[section]
    meta = parse_filename(section, pdf.stem)
    slug = slugify(meta["title"])
    page_dir = UPLOADS / section / slug
    poem = section == "poetry"

    doc = pymupdf.open(pdf)
    try:
        # first pass: learn which images the PDF mentions (raises if one is missing)
        probe = Converter(images, poem)
        probe.convert(doc)
        used = list(probe.used)

        cover = None
        if kind == "review":
            cover = images.get(nice(meta["title"]).lower() + " cover")
            if cover and cover not in used:
                used.append(cover)

        # unreferenced images belong to this page only if it is the only PDF here
        extras = [i for i in images.values() if i not in used] if pdf_count == 1 else []
        all_imgs = used + extras

        if page_dir.exists():
            shutil.rmtree(page_dir)
        names = set()
        for img in all_imgs:
            convert_image(img, page_dir, names)
            img.url = f"/assets/images/uploads/{section}/{slug}/{img.out_name}"

        # second pass: now the figures know their URLs
        conv = Converter(images, poem)
        body = conv.convert(doc)
    finally:
        doc.close()

    fm = ["---", f"title: {yaml_str(meta['title'])}"]
    if kind == "review":
        fm += [f"author: {yaml_str(meta['author'])}", f"rating: {meta['rating']}"]
        if cover:
            fm.append(f"cover: {yaml_str(cover.url)}")
    if kind == "travel":
        fm.append(f"dates: {yaml_str(meta['dates'])}")
    fm += [f"date: {now.strftime('%Y-%m-%d')}", f"order: {now.strftime('%Y%m%d%H%M')}"]

    leftovers = [i for i in extras if i is not cover]
    if leftovers and kind == "travel":
        fm.append("gallery:")
        for img in leftovers:
            fm += [f"  - image: {yaml_str(img.url)}", f"    caption: {yaml_str(img.caption)}"]
    elif leftovers:
        figs = []
        for img in leftovers:
            conv.used.append(img)
            figs.append(conv.figure(len(conv.used) - 1))
        body += "\n" + "\n\n".join(figs) + "\n"
    fm.append("---")

    out = ROOT / collection / f"{slug}.md"
    replaced = out.exists()
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(fm) + "\n" + body, encoding="utf-8")

    dest = SOURCES / section
    dest.mkdir(parents=True, exist_ok=True)
    shutil.move(str(pdf), dest / pdf.name)
    return out, replaced, all_imgs


def main():
    now = datetime.datetime.now(ZoneInfo("Europe/London"))
    errors = 0
    processed = 0
    for section in SECTIONS:
        folder = INBOX / section
        if not folder.is_dir():
            continue
        pdfs = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".pdf")
        if not pdfs:
            continue
        try:
            images = index_images(folder)
        except UploadError as e:
            print(f"ERROR inbox/{section}: {e}")
            errors += 1
            continue
        done_images = set()
        for pdf in pdfs:
            try:
                out, replaced, imgs = process_pdf(
                    section, pdf, images, now, len(pdfs))
                done_images.update(i.path for i in imgs)
                processed += 1
                print(f"{'Replaced' if replaced else 'Added'} {out.relative_to(ROOT)} "
                      f"from {pdf.name} ({len(imgs)} image{'s' if len(imgs) != 1 else ''})")
            except UploadError as e:
                errors += 1
                print(f"ERROR inbox/{section}/{pdf.name}: {e}")
            except Exception as e:  # keep going with the other files
                errors += 1
                print(f"ERROR inbox/{section}/{pdf.name}: unexpected problem: {e!r}")
        for path in done_images:
            path.unlink(missing_ok=True)
        leftover = [p.name for p in folder.iterdir()
                    if p.suffix.lower() in IMAGE_EXTS]
        if leftover:
            print(f"Note: inbox/{section} still holds images not used by any PDF: "
                  + ", ".join(leftover))
    if not processed and not errors:
        print("Inbox is empty, nothing to do.")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

# Adding content to De Libris

Drag a **PDF** (and any **images** it uses) into the folder for its section: open the folder on
GitHub, then *Add file → Upload files*, and commit to `main`. A minute or two later the page is live,
and the files leave the inbox (the PDF is kept in `sources/`).

| Folder | Section |
|---|---|
| `inbox/reviews/` | Book Reviews |
| `inbox/travel/` | Travel |
| `inbox/poetry/` | Poetry |
| `inbox/essays/` | Essays |

---

## 1. Naming the PDF

The **file name is the metadata**; the PDF's contents are only the text that gets displayed.
Underscores count as spaces. Parts are separated by **space, hyphen, space** (` - `).

| Section | Name it | Example | Shows |
|---|---|---|---|
| Reviews | `Title - Author - Rating.pdf` | `Piranesi - Susanna Clarke - 4.5.pdf` | title, author, stars |
| Travel | `Trip dates - Title.pdf` | `September 2026 - A Week in the Cotswolds.pdf` | title, dates as typed |
| Poetry | `Title.pdf` | `Lamplight.pdf` | title |
| Essays | `Title.pdf` | `Why We Reread.pdf` | title |

- **Rating** is a number from `0.0` to `5.0`, one decimal place (`4.5`, `3.7`, `5.0`). Partial stars are shown (4.5 is four and a half stars). A whole number like `4` is fine too.
- **Travel dates** are shown exactly as you type them, so `Sept 2026`, `September 2026` or `3-10 September 2026` all work.
- Reviews, poems and essays are dated by the day you upload. Travel pages show the trip dates instead.
- Keep the hyphen separator for the parts only. A hyphen inside a word (`Jean-Paul`) is fine because it has no spaces around it.
- Avoid `/ \ : * ? " < > |` in file names (GitHub and your computer will reject or change them).
- Titles become web addresses, so `A Week in the Cotswolds` becomes `/travel-writing/a-week-in-the-cotswolds/`.
- Uploading a PDF with the **same title** again **replaces** that page. This is how you edit one.

## 2. Formatting the text inside the PDF

Write and export the PDF from Word, Google Docs, Pages and so on. Use real formatting; don't fake it.

| In the PDF | On the site |
|---|---|
| **Bold**, *italics*, ***both*** | Kept |
| New paragraph | Kept, as long as there is **either a blank line / space between paragraphs, or a first-line indent**. If two paragraphs sit directly under each other with neither, they merge into one. (Google Docs: Format → Line & paragraph spacing → Add space after paragraph.) |
| Heading | Any line set **noticeably larger than the body text** (about 15% bigger or more) becomes a heading. The largest size becomes a main heading, other larger sizes become sub-headings. Bold alone does **not** make a heading. |
| Bullet or numbered list | Kept as a list. Use real bullets (`•`, `-`) or `1.` / `1)`. |
| Block quote | A paragraph of **two or more lines** indented well in from the left margin on every line becomes a quote. |
| First-line indent | Treated as the start of a new paragraph (not reproduced as a visible indent). |
| Page numbers | Numbers alone in the top or bottom margin are dropped. |

**Do not put the title in the PDF.** It comes from the file name, so repeating it will show it twice.

### Poems

In the poetry folder every line break is kept exactly as written, and **indents are kept** (each step of about one letter-width of indent in the PDF shows as one step on the site). A **blank line** between stanzas starts a new stanza. Italics and bold within lines are kept.

### What doesn't convert well

Columns, tables, text boxes, footnotes, text in images and **scanned PDFs** (a photo of a page, with no selectable text). If you can't select the text in the PDF, it can't be read; the upload will fail with a message saying so. Put pictures in as separate image files (below) instead of embedding them in the PDF.

## 3. Images

Upload images into the **same folder as the PDF**, in any mix of **PNG, JPEG (`.jpg`/`.jpeg`) and HEIC**, as many as you like at once. HEIC is converted automatically, and large photos are shrunk for the web.

**The image's file name is its caption.** Underscores become spaces and the extension is dropped:
`Broadway_Tower_at_dusk.heic` is captioned "Broadway Tower at dusk". Name them the way you want the caption to read.

**To place an image, write its file name in square brackets on a line of its own in the PDF**, where you want it:

```
[Broadway_Tower_at_dusk.heic]
```

- The brackets text must match the image's file name. Capitals, underscores versus spaces and the extension don't matter (`[broadway tower at dusk]` works too), but the words must be the same.
- Two images in the same folder can't share a name (including `a.png` and `a.heic`).
- If the PDF mentions an image with a file extension that isn't in the folder, that PDF is **not published** and the build shows an error naming it. Upload the missing image and try again. (Other PDFs in the batch still publish.)
- **Images the PDF doesn't mention:** if there is **only one PDF** in the folder, they are added at the end of the page (for travel, in the "From the journey" gallery). If there are several PDFs, unmentioned images stay in the inbox until a PDF mentions them.
- **Book covers (reviews only):** an image named `<Title> cover`, e.g. `Piranesi cover.jpg` for `Piranesi - Susanna Clarke - 4.5.pdf`, is used as the cover in the reviews list. The title must match the one in the PDF's file name. Without one, the list shows a small ✦ placeholder.

## 4. If something goes wrong

Open the repo's **Actions** tab, click the latest run, and open the step **Convert anything in the inbox**: it lists each file and either what was added or the exact problem (bad rating, missing image, no readable text...). Fix the file name or upload the missing image, and commit again. The rest of the site still publishes while a problem file waits.

## 5. Quick checklist

1. Name the PDF for its section (`Title - Author - 4.5.pdf`, `Dates - Title.pdf`, or `Title.pdf`).
2. Real bold/italics, spaced or indented paragraphs, larger text for headings, no title inside.
3. Images named as you want the captions to read, in the same folder.
4. `[Image_name.heic]` on its own line where each picture goes.
5. Upload, commit to `main`, wait a minute or two.

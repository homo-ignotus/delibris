# Adding content to De Libris

Drag a **PDF** (and any **images** it uses) into the folder for its section, on GitHub
(open the folder, then *Add file → Upload files*). Commit to `main`. A minute or two later
the page is live and the files move out of the inbox.

| Folder | PDF file name | Example |
|---|---|---|
| `reviews/` | `Title - Author - Rating.pdf` (rating 0.0 to 5.0) | `Piranesi - Susanna Clarke - 4.5.pdf` |
| `travel/` | `Trip dates - Title.pdf` | `September 2026 - A Week in the Cotswolds.pdf` |
| `poetry/` | `Title.pdf` | `Lamplight.pdf` |
| `essays/` | `Title.pdf` | `Why We Reread.pdf` |

- Underscores in file names count as spaces. The separator is space-hyphen-space (` - `).
- The page text is the PDF's text. Bold, italics, indents, paragraphs and line breaks are kept.
- **Images:** put the image's file name in square brackets on its own line in the PDF,
  e.g. `[Broadway_Tower_at_dusk.heic]`. The picture appears there, captioned with its file name
  ("Broadway Tower at dusk"). PNG, JPEG and HEIC all work, in batches.
- If a review has an image called `<Title> cover` (e.g. `Piranesi cover.jpg`), it becomes the cover thumbnail.
- If only one PDF is in the folder, images it doesn't mention are added at the end
  (for travel, in the "From the journey" gallery).
- Uploading a PDF with the same title again replaces that page.
- If something can't be converted, the build shows an error naming the file and why; the rest still publishes.
- The processed PDFs are kept in `sources/`.

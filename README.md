# CCDV-F Practice Quiz

A static, no-build quiz app. Questions are grouped by the 8 exam domains (159 questions merged from
three PDFs: Matthew Purcell's full set, Practice Set A, Practice Set B). Each question carries a source label.

**Flow:** pick a domain → click an answer (several for "select TWO") → **Validate** → see the result with the
explanation from the source document (unchanged) → **Next**. Progress is saved in your browser (localStorage).

## Run locally
Open `index.html` in a browser (no server needed), or `python3 -m http.server`.

## Publish on GitHub Pages
Push to GitHub → Settings → Pages → Deploy from branch → `main` / root.

## Regenerate the data
Question text is parsed straight from the PDFs in `tools/source_pdfs/`:

    python3 tools/build_questions.py        # needs poppler's `pdftotext`

This writes `data/questions.json` and `data/questions.js`. Each question has a `goDeeper` field (currently `null`)
reserved for supplementary explanations; when filled, the app shows it in a separate box labelled as not from the source.

## Notes
- Purcell Q5.9 is single-choice, but its PDF answer key says "A, D" while the rationale describes option C. The app uses C and shows a warning on that question.
- Set B Q41 has empty `(e.g., , )` in the source PDF (the XML tag examples were lost in the original).
- Sources are unofficial third-party practice material; check the authors' terms before making the repo public.

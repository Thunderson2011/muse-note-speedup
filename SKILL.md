# Note Fast and Safe Protocol

Run every note task in three phases and never mix them. Prepare everything outside the browser, write in one browser session, and verify from saved API data. Speed comes from fewer browser openings and zero rework, not from faster clicking. The full procedure with measured numbers and failure patterns is in `README.md` in this repository; read it before the first run.

## Phase 0 - Decide whether the browser is needed at all

- Answer read-only questions from the note API first. Fetch `https://note.com/api/v3/notes/<note-id>` and work from its JSON (`data.body` for published notes, `note_draft.body` for drafts) instead of opening the editor.
- Open the live editor only when the task must write, insert an image, or change a setting.

## Phase 1 - Prepare a complete prep pack before opening the browser

- Write the full final body as Markdown with front matter (`title` required, `tags` and `account` optional). Mark image insertion points with `【画像: path】` or `【画像: path | caption】` lines. See `examples/sample-prep.md`.
- Convert it with `md2note.py` to get `paste.md` and `expected.json` (paragraph, heading and image counts, character count, first/middle/last markers).
- Prepare every image file locally, with its final filename, caption and ALT text named in the prep pack. Never generate or rename an image in the middle of an editor session.
- Name the target account in the prep pack: the expected note ID to read on screen at the account gate.
- Record tags and magazines in the prep pack. They are publish-time settings and are not retained in drafts.
- Freeze the prep pack once it is complete. Any later text change goes back through Phase 1 and updates the expected values, never as an improvised edit inside the editor.

## Phase 2 - Write in one browser session, one draft, one writer

- Reuse one browser task for the whole write. Do not start a second task, re-login, or switch profiles in the middle of a draft.
- Account gate: read the logged-in note ID on screen before the first save, publish, edit or delete, and compare it with the prep pack. Stop without writing when it differs or cannot be confirmed.
- Enter the body with one Markdown paste: paste the whole `paste.md` in a single paste action. Headings (h2/h3), bold, links, bullet lists, quotes and horizontal rules convert and survive save plus reload with no empty paragraphs. Measured 2026-12-14: about 1 minute for 3,349 characters with 10 headings and 40 paragraphs, API counts exact. Never enter a new body paragraph by paragraph.
- Insert the table of contents by pressing Enter at the first heading start to make an empty paragraph before it and inserting the TOC there. Inserting at the heading start alone puts the TOC after the heading.
- Images use the marker method: markers in `paste.md` sit at the end of the preceding paragraph. Insert each image with the cursor at that paragraph end, set caption and ALT (select image, ALT button in the floating toolbar, enter text, apply), then delete only the marker string. This leaves no empty paragraph. A standalone placeholder paragraph does leave one, and selecting placeholder text before inserting does not replace it. About 1 minute per image including verification.
- Designate the plus-menu image item itself as the upload target (for the eyecatch, the upload item), since a normal click opens a native file picker with no on-page file input.
- Never press Enter while an image block is selected, because the editor replaces the image with an empty paragraph and undo does not restore it.
- Replace an image in this order only: insert the new image first, confirm it displays, then delete the old image. Check the paragraph directly under a deleted image afterwards; the editor can delete a caption or explanation paragraph together with the image.
- Start the paragraph after an image from an existing left-aligned paragraph, not from the image caption field. A paragraph created in the caption field inherits centre alignment and cannot be fixed from the toolbar.
- Set the eyecatch and save in the trimming dialog. Check the delivered crop (about 1.91 to 1) as well as the original.
- Tags and magazines are publish-time settings only: values entered on the publish screen are lost when returning to draft save, so set them at publish from the prep pack.
- Keep the session short and single-purpose. Finish the named draft, save it, and leave the editor.

## Phase 3 - Verify from the API, never from the editor screen

- Save, reload, then verify against `expected.json` from the note API JSON. When a direct fetch is unavailable, open `https://note.com/api/v3/notes/<key>` in the same browser tab and read the JSON there.
- Check and report each item separately: `data.status` is `draft`, `user.urlname` matches the target account and `is_me` is true, h2/h3/figure counts match, empty paragraphs are 0, the TOC block is present if inserted, first/middle/last markers are present, every image has its ALT in the `alt` attribute, the `eyecatch` field is present if set, no `【画像:` marker remains, and no paragraph is centre-aligned.
- Use `verify_note_api.py` when the JSON is saved to a file.
- Treat an editor screen read as auxiliary only; it never overrides the API result.
- Report completion only with the verified numbers: which draft, which account, paragraph and character counts, image count, and what remains unverified.

## Stop conditions

- Stop without writing when the account gate fails, when the editor warns another screen is editing the same draft, when an upload does not complete, or when the reloaded draft drifts from the prep pack. Report the exact blocker and leave the draft untouched.
- Stop the verification claim when the API fetch fails. Report the draft state as unverified rather than substituting a screen read.
- Publish only on the user's explicit approval. The same applies to deleting drafts.
- Never handle credentials: no passwords, session cookies or tokens in chat, files or external tools. Login happens directly on the target screen by the user.
- The API-write route (`api-script.js` from the converter) is a fallback only; the standard path is the one-shot Markdown paste above.

## Measured results (2026-12-14)

- Body paste plus save, reload and API verification: about 1 minute at 3,349 characters.
- One image with caption, ALT and verification: about 1 minute.
- A real article draft with 14 body images (6 of them dialogue images), TOC, eyecatch and API verification: 17 minutes of browser work.
- Unverified: total time for articles with 10 or more dialogue images, novel-style standalone scene-break blocks, URL-only embed lines, code blocks, numbered lists.

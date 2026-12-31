# Bug log

## 1. Replaced law would have been indexed next to current law (Phase 2)
- **Problem:** The ministry's rulebook prints the old 2007 wording in footnotes. The Gram Sabha
  quorum is now one-half (Rule 4(2)), but a footnote on the same page still says two thirds.
- **Cause:** PDF text extraction returns footnotes and body text together, with nothing to tell them apart.
- **Fix:** `app/pdf_reader.py` cuts each page at its first footnote line ("10 Substituted by ...").
  Covered by `test_outdated_2007_wording_is_not_stored`.

## 2. Footnote numbers stuck to words (Phase 2)
- **Problem:** Text read "present and voting.10" and "such date2".
- **Cause:** Superscript footnote markers become normal digits when a PDF is turned into text.
- **Fix:** Collect the footnote numbers on each page, then remove only those numbers, and only when they
  touch the previous word. Real numbers such as "rule 10" stay. Covered by `test_real_numbers_are_kept`.

## 3. Asking for a section by number does not find it (Phase 3, open)
- **Problem:** "What does section 3(1)(m) say?" does not return Section 3 of the Act in the top 5,
  with vector or hybrid search.
- **Cause:** Other rules and forms that *mention* "Section 3(1)" repeat those words more often than Section 3
  itself, so keyword ranking prefers them. Embeddings capture meaning, not clause numbers.
- **Fix:** Not fixed yet. Phase 5 measures it on the full question set first, then tests an improvement.

## 4. The local model froze the laptop (Phase 4)
- **Problem:** The first real answer timed out after 3 minutes and the laptop hung.
- **Cause:** The Ollama log shows the 8B model using 4.4 GB. With Docker also running, an 8 GB Mac ran out
  of memory. It was not a network problem.
- **Fix:** Use `qwen3:1.7b` (1.4 GB) for development, with a 90 second timeout.

## 5. A valid citation does not prove a correct sentence (Phase 4, open)
- **Problem:** Asked about the appeal deadline, the small model wrote "60 days ... extended to 30 days".
  Rule 12A(3) says 60 days, extendable by a further period of 30 days. The cited rules were real and relevant.
- **Cause:** Our code checks that each cited chunk was retrieved. It cannot check that the sentence
  says the same thing as the chunk. A 1.7B model also makes more wording mistakes than a large one.
- **Fix:** Not fixed yet. The UI will show the source text beside the answer, and Phase 5 measures
  accuracy with a stronger model.

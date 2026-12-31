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

## 3. Asking for a section by number does not find it (found in Phase 3, fixed in Phase 5)
- **Problem:** "What does section 3(1)(m) say?" did not return Section 3 of the Act in the top 5,
  with vector or hybrid search.
- **Cause:** Other rules and forms that *mention* "Section 3(1)" repeat those words more often than Section 3
  itself, so keyword ranking prefers them. Embeddings capture meaning, not clause numbers.
- **Fix:** `find_referenced` in `app/retrieval.py` reads the section or rule number from the question and
  looks it up directly. Correct source in top 5 for hybrid search: 19/21 before, 20/21 after.
- **Tried and dropped:** ignoring words that appear in over 30% of chunks. Together with the lookup it found
  no more sources and lowered MRR from 0.758 to 0.726.

## 4. The local model froze the laptop (Phase 4)
- **Problem:** The first real answer timed out after 3 minutes and the laptop hung.
- **Cause:** The Ollama log shows the 8B model using 4.4 GB. With Docker also running, an 8 GB Mac ran out
  of memory. It was not a network problem.
- **Fix:** Use `qwen3:1.7b` (1.4 GB) for development, with a 90 second timeout.

## 5. A real citation does not prove the source supports the answer (Phase 4, open)
- **Problem:** For "What is the maximum land area?", the answer (4 hectares, Section 4) was right, but the
  small model also cited claim Form A, which does not mention that limit.
- **Cause:** Our code checks that each cited chunk was retrieved. It cannot check that the chunk
  supports the sentence. A 1.7B model also tends to cite too many sources.
- **Fix:** Not fixed yet. The UI will show the source text beside the answer, and Phase 5 measures
  accuracy with a stronger model.

## 6. A confident wrong answer with a real citation (Phase 5, open)
- **Problem:** Question 2 of the evaluation asks how long a family must have lived in the forest to be an
  "other traditional forest dweller". The baseline run said "not found". The second run answered
  "before 13 December 2005" and cited Section 4. The right answer is three generations (75 years), Section 2(o).
- **Cause:** Search does not return Section 2 for this question (vector rank 4, keyword rank 26). The model
  then answered from a related section. Both runs used the same search results for this question, so
  the model itself is not fully repeatable, even at temperature 0.
- **Fix:** Not fixed yet. The citation check cannot catch this, because the cited chunk is real.

## 7. The app could not be used on a phone (existing bug, fixed in Phase 7)
- **Problem:** On small screens the sidebar covered the page and blocked taps.
- **Cause:** The sidebar has a fixed position and 240px width. The small-screen CSS removed the page margin but
  never hid the sidebar.
- **Fix:** `Layout.jsx` now shows a top bar with a menu button, and the sidebar slides in when it is pressed.

## 8. Source links stopped working when a government site went down (Phase 7)
- **Problem:** Links to the Rules PDF returned 502, so users could not check the answer.
- **Cause:** Citations pointed only to tribal.nic.in, which was down.
- **Fix:** The website serves its own copy of each PDF, with the official link beside it. A test compares
  the copies with the ingested files, so the page numbers always match.

## 9. The agent wrote a perfect draft but called a tool that does not exist (Phase 8)
- **Problem:** Claim checks failed at the last step with "The AI model is busy".
- **Cause:** The model called a made-up tool named `json`, so Groq rejected the reply with a 400
  (`tool_use_failed`, sometimes `output_parse_failed`). It was not busy; the message was misleading.
- **Fix:** The agent tells the model about the mistake and lets it retry, inside the same six-call limit. After
  the checklist and one search, only `save_draft` is allowed. The error messages now match the real cause.

## 10. The free daily limit ran out during testing (Phase 8)
- **Problem:** Every claim check suddenly failed in 0.1 seconds.
- **Cause:** Groq's free plan allows 100 requests a day per model. The evaluation had used 60 of them.
- **Fix:** The Claim Checker uses its own model (`LLM_AGENT_MODEL`), so it has its own limit. Users now see
  "The free AI limit has been reached".

## 11. New claims showed a green "Completed" step (existing bug, fixed in Phase 8)
- **Problem:** The workflow list marked "Completed" as done for claims that had only been submitted.
- **Cause:** The code treated every status except IN_PROCESS as finished.
- **Fix:** `ClaimDetails.jsx` now checks that the claim is really at the COMPLETED stage.

## 12. A decision could be saved as its opposite (existing bug, fixed in Phase 9)
- **Problem:** Through the API, a DLC "RECOMMENDED" was saved as REJECTED, and a Gram Sabha "REJECTED" moved
  the claim forward. The app's own forms never sent these values.
- **Cause:** The server did not check that a decision suits the committee's level, and treated every
  DLC value except APPROVED as a rejection.
- **Fix:** `ALLOWED_DECISIONS` in `claimController.js` refuses the wrong values with a 400. The test was
  written first and failed before the fix.

## 13. Two clicks at the same moment started two claim checks (Phase 9)
- **Problem:** The first fix looked for a running check and then created one. Its test passed, but two real
  requests at the same time both ran.
- **Cause:** A race condition: both requests looked before either had created its check.
- **Fix:** A partial unique index in MongoDB (`one_running_check`) allows one RUNNING check per claim.
  Tested with two real simultaneous requests: one runs, the other gets a 409.

## 14. A wrong password showed no message (existing bug, fixed in the redesign)
- **Problem:** After a wrong password, the login page simply reloaded.
- **Cause:** The Axios interceptor sends every 401 to `/login`. For the login call itself, that reload wiped the
  error message before anyone could read it.
- **Fix:** `services/api.js` leaves 401s from `/auth/login` to the login page.

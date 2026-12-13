# 0001: Clean the original ASSISTments release ourselves, and keep both versions

**Context.** The 2009 to 2010 skill-builder data comes in an original release and a corrected
one. The corrected one is shared through Google Drive behind a web page and cannot be fetched
by a script, so a result built on it could not be reproduced from this repo with one command.
The original is mirrored by the pyBKT authors (CAHLR/pyBKT-examples) and can be.

The original has a known problem: a problem tagged with several skills appears once per skill,
so one student answer can become two to four rows. Xiong, Zhao, Van Inwegen and Beck (EDM
2016, "Going Deeper with Deep Knowledge Tracing") flagged data issues like this when they
reproduced the first deep knowledge tracing results, and later work cleaned the data before
comparing models.

**Options.**
1. Use the original as released.
2. Ask Kobi to download the corrected release by hand.
3. Download the original by script and clean it here, step by step, with counts.

**Choice.** Option 3, and keep both versions: *as released* (one row per response and skill)
and *clean* (one row per response). Main results use the clean version; the as-released
version is run too, because the gap between them measures how much the duplicates flatter each
model.

**Why.** Reproducible from one command, every cleaning step is visible and counted, and the
duplicate effect becomes a measured result instead of a footnote.

**Trade-off accepted.** Our clean version may not match the official corrected release row
for row, so our numbers are not directly comparable with papers that used it. The README says so.

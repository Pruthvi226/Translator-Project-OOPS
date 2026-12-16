# Blinded bilingual review protocol

## Packet status

`research-runs/final/human-review/reviewer-packet.json` contains 200 deterministically selected source items (100 English-to-Hindi and 100 English-to-German), selected by source SHA-256 ordering; item and candidate display order are shuffled with seed 577. It contains 389 distinct displayed candidate strings after exact candidate deduplication. The separate `analyst-key.json` maps opaque candidate IDs back to system labels; do not give it to reviewers. No reviewer assignments or human judgments have been made.

## Reviewer qualifications and blinding

Recruit at least two independent native or near-native target-language reviewers per direction, with demonstrated written fluency in English and the target language. A reviewer sees the English source, target-language candidates under opaque IDs, and the reference translation as a secondary aid. Candidate order is randomized per item. The packet contains no model or policy labels. Reviewers work independently before adjudication; do not expose aggregate automatic scores or other reviewers' ratings.

## Rating form

For every candidate, record:

1. **Adequacy (1-5):** whether the translation preserves the source meaning, including named entities, negation, numbers and modality.
2. **Fluency (1-5):** grammaticality and naturalness in the target language.
3. **Critical error (yes/no):** meaning reversal, omitted/added material that changes the claim, unsafe numeric/entity error, or unintelligible output.
4. **Pairwise preference:** for each pair shown for an item, choose left, right, tie, or both unacceptable; explain critical disagreements.
5. **Confidence (low/medium/high)** and a short reason for any critical-error judgment.

Do not treat the reference as infallible. Preserve source context; do not infer missing facts. Keep original ratings, reviewer pseudonym, language qualification, timestamp and adjudication trail. Adjudication must be performed by a third qualified reviewer blind to system identity.

## Analysis to run after annotation

Unblind only after ratings and adjudication are locked. Report per-direction paired preference and critical-error differences with document-cluster bootstrap intervals, reviewer agreement, tie and abstention rates, and each policy's low-adequacy fraction. Keep Hindi and German separate. The packet size supports an exploratory review and is not designed to certify rare-event risk at the production threshold. A noninferiority claim requires a prospectively justified margin and a sufficiently powered sample.

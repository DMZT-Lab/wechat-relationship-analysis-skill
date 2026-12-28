# Incremental updates

Store a manifest with the account digest, export cutoff, per-chat last message ID, message count, verification status and failure range. Advance the checkpoint only after every selected session validates and the resulting analysis is written atomically.

On retry, start at the previous successful position. Stable message IDs provide deduplication. If an old message is corrected or an identity mapping changes, reprocess only that contact and affected time interval, preserve the previous report and record the revision.

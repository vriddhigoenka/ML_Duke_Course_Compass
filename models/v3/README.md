# New reviewed-data model namespace

There are currently **no trained rebuild skill models, rankers or active model**
in this folder. The app uses frozen pretrained semantic retrieval plus lexical
baselines. Original trained experiments remain in their original directories.

The new training, validation, export, final-test and promotion commands are in
`docs/rebuild/RUNBOOK.md`. They require actual imported human reviews and refuse
unfrozen labels. No historical score is a result for this expanded corpus.

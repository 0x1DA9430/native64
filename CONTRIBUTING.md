# Contributing

Use Python 3.12 and install the dependencies in requirements.txt. Run
`make check` from the project root to validate the corpus, run tests and
compare generated outputs with the current commit. For an article change,
also install requirements-dev.txt and run `make browser`. Review generated
diffs before committing. After the commit, a clean rebuild should leave
the tree unchanged.

The archived inputs are immutable. Keep any proposed alternative
transcription, diagnostic interpretation or new experiment separate from
the existing scores. Retain the failed attempts and unverified status.

Write documentation, comments and commit messages in English. Use
`type(scope): imperative summary` for each focused change, for example
`test(png): reject trailing compressed data`. Explain the reason and any
effect on published counts in the body. Exclude private logs, absolute
paths, local settings, personal identifiers and authentication material.
Check the author and committer identity before pushing.

## Licensing

Submit only material you have the right to contribute under the applicable
[project license](NOTICE). Cite external work with links. Keep third-party
datasets, prompts and images out of the repository and embedded downloads.

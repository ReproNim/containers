# Contributing

To add a BIDS App, list it in the [BIDS website's `apps.yml`](https://github.com/bids-standard/bids-website/blob/main/data/tools/apps.yml) with its Docker Hub image (`dh:`) or GitHub Container Registry (`ghcr:`).
The next builder run here picks it up, as long as the image has a versioned tag (not just `latest`).

## Releasing

Versions are `MAJOR.YYYYMMDD.PATCH`, with the date of the release.
To make a release, add its section to the top of `CHANGELOG.md` under a `## VERSION (YYYY-MM-DD)` heading, set the same `version` in `CITATION.cff`, and get that merged into `master`.
The [Release workflow](.github/workflows/release.yml) then creates the annotated tag and the GitHub release with that section as the notes; on a pull request it only checks that the release could be made.
The next builder run (`scripts/create_singularities --push`) fetches the tag and pushes it to the other siblings, such as datasets.datalad.org.

Mind that
- merging is releasing: the tag, the GitHub release and the DOI which Zenodo mints for it are made right away, so set the date of the section (and of the version) to the day of the merge;
- the topmost `## ` heading of `CHANGELOG.md` must always be the one of a release: there is no "Unreleased" section, and any pull request which adds a new one makes a release when merged;
- if the workflow failed, re-run its failed job: an already pushed tag is reused.
  Running the workflow by hand on `master` (`workflow_dispatch`) works too, but would tag the current state of `master` if there is no tag yet.

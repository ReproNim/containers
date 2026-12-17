# Contributing

To add a BIDS App, list it in the [BIDS website's `apps.yml`](https://github.com/bids-standard/bids-website/blob/main/data/tools/apps.yml) with its Docker Hub image (`dh:`) or GitHub Container Registry (`ghcr:`).
The next builder run here picks it up, as long as the image has a versioned tag (not just `latest`).

## Releasing

Versions are `MAJOR.YYYYMMDD.PATCH`, with the date of the release.
To make a release, add its section to the top of `CHANGELOG.md` under a `## VERSION (YYYY-MM-DD)` heading, set the same `version` in `CITATION.cff`, and get that merged into `master`.
The [Release workflow](.github/workflows/release.yml) then creates the annotated tag and the GitHub release with that section as the notes; on a pull request it only checks that the release could be made.
The next builder run (`scripts/create_singularities --push`) fetches the tag and pushes it to the other siblings, such as datasets.datalad.org.

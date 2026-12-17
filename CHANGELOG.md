# Changelog

## 1.20261217.0 (2026-12-17)

[Over 720 commits since 1.20260903.0](https://github.com/ReproNim/containers/compare/1.20260903.0...1.20261217.0).

With this release the collection expands beyond neuroimaging into other
fields of neuroscience.  It now also provides containers needed to harmonize,
preprocess and analyze electrophysiology data, such as `nwb2bids`,
NeuroConv, the SpikeInterface spike sorters and the pipeline of the Allen
Institute for Neural Dynamics (AIND).

### New and updated containers

- MRIQC 26.1.1 is available as `bids-mriqc`
  ([#175](https://github.com/ReproNim/containers/issues/175)).  The previous
  one was 24.0.2, because MRIQC had no stable release between 24.0.2 (2024)
  and 26.0.0 (November 2026).
- New versions of BIDS-Apps, ReproNim and other containers: fmriprep
  (25.2.6–26.0.0), qsiprep (26.1.0–26.2.0), qsirecon (26.0.1), xcp-d (26.3.0),
  aslprep (26.1.0), nibabies (26.0.x), hippunfold (2.x), petprep (0.1.0),
  fmripost-aroma/phase/rapidtide (26.0.0), freesurfer (8.2.0-unstable), rshrf
  (1.8.0), bids-validator (3.0.2–3.1.1), heudiconv (1.5.1, 1.7.0), reprostim
  (0.7.37–0.7.39), and others.
- 14 more `bids-*` containers: dcm2bids, phys2bids, nwb2bids, bidsphysio,
  bidsify, halfpipe, skullduggery, gradcorrect, prfanalyze-*, prfsynth,
  prfreport.  Besides BIDS-Apps, we now also take the converters and tools
  which the BIDS website lists, including those published on ghcr.io.
- New families of containers for extracellular electrophysiology
  ([#182](https://github.com/ReproNim/containers/issues/182)):
  `nwb-neuroconv`, 20 `spikeinterface-*` images (spike sorters and
  jupyterlab), and 5 `aind-ephys-*` images of the AIND ephys pipeline.
- 104 NeuroDesk containers are new, and many of the existing ones got new
  versions: about 580 new image files in total.
- NeuroDesk rebuilt about 50 images without changing their version.  Their
  files have new content under the same name.  We removed 9 image files which
  NeuroDesk no longer lists.
- `bids-fmriprep-20-2` (20.2.8) and `brainiak-rtcloudtest` (1.5) were rebuilt
  as `.sif` files, of the same versions as before.
  `images/bids/bids-fmriprep--20.2.8.sing` was removed, so update any
  workflow which hard-codes that path.

### Fixed and removed containers

- 9 NeuroDesk containers point to their latest version again.  Whenever
  NeuroDesk rebuilt an older version of a tool, the container was switched to
  that older version.  For most of them that happened in `master` only in the
  recent weeks, but `neurodesk-bidscoin` and `-mfcsc` were affected already in
  1.20260903.0.  The containers and the versions they point to now:
  `neurodesk-bidscoin` (4.6.2), `-brainles-preprocessing` (0.8.0),
  `-deepdisco` (20251008.1.0), `-lesymap` (0.0.0.9222), `-lstai` (1.2.0),
  `-mfcsc` (1.1), `-synthseg` (8.2.1), `-vesselboost` (2.0.64), `-webknossos`
  (5.2.0).
- `neurodesk-delphi`, `-exploreasl` and `-vesselapp` were removed
  ([#172](https://github.com/ReproNim/containers/issues/172)).  NeuroDesk no
  longer lists any image for them, so their image files were removed, now or
  in the past, and the containers could not be used.

### Architectures

- Only amd64 images are registered as containers.  For a short period in
  November 2026 `bids-mriqc` pointed to arm64 images (26.0.0rc1–26.1.1).  If
  you updated your clone during that time, update it again.
- We keep, but do not register as containers, the images which are explicitly
  tagged for other architectures (e.g. `bids-mriqc--26.1.1-arm64.sif`) and the
  non-default "flavors" of NeuroDesk images.  The exception are `gpu` flavors,
  which get their own containers (`neurodesk-NAME-gpu`); NeuroDesk lists none
  at the moment.  How to expose the rest is discussed in
  [#175](https://github.com/ReproNim/containers/issues/175).

### Infrastructure / scripts

`create_singularities` is the script which builds the images and registers
the containers.

- It can take images from OCI registries other than Docker Hub (e.g.
  ghcr.io).
- It now considers all tags of an image on Docker Hub.  Before, it looked
  only at the 10 most recently updated ones.  Because of that it would have
  missed updates in the fmriprep 20.2 LTS series, and it did not rebuild that
  image as `.sif` when it rebuilt the others.
- It decides where each NeuroDesk container points from all the images we
  have of those which NeuroDesk lists, and no longer from what a particular
  run downloaded.  A container points to the latest version, with versions
  compared numerically, and is removed when no image is left for it.
- It skips pre-release tags such as `-dev`, `-beta` and `-RC` for all images.
- It retries failed NeuroDesk downloads, no longer fails the entire run if
  AIND images cannot be listed, and adds timestamps to its log.
- Added `CONTRIBUTING.md`, which tells how to get a BIDS App added, tests for
  the helpers of `create_singularities`, and a Zenodo DOI.
- The demo in the README uses a top-level `rawbids/` directory instead of
  `sourcedata/raw`.
- A release is now made by merging its section of this file into `master`.  A
  GitHub workflow then creates the tag and the release, and
  `create_singularities --push` carries the tag to the other siblings (see
  `CONTRIBUTING.md`).

---

## 1.20260903.0 (2026-09-03)

751 commits since 0.20250527.0.

**POTENTIALLY BREAKING**: Newly built Singularity images now use the `.sif`
extension instead of `.sing`. Workflows that hard-code `.sing` paths will need
updating. Legacy containers without runscripts have been rebuilt as `.sif`.
The MAJOR version was bumped to 1 to signal this change.

### New and updated containers

- ~345 new NeuroDesk images added and registered
- ~156 new BIDS-Apps and ReproNim container images, including new versions
  of fmriprep (25.x), xcp-d (26.x), aslprep (26.x), qsiprep (26.x),
  smriprep (0.17–0.20), qsirecon (26.x), nibabies (25.x), mriqc (24.x),
  hippunfold (1.5.x), heudiconv (1.4–1.5), bids-validator (2.x–3.x),
  reprostim (0.7.x), petprep (0.0.x), simbids (0.0.x), cvrmap (4.x), rshrf
  (1.7.x), fmripost-aroma (0.0.x), fmripost-phase/rapidtide (main)

### Infrastructure / scripts

- `create_singularities` now uses PEP 723 inline script metadata so it can
  run directly via `uv run` without a separate install step; added `uv` and
  `git-annex` to declared dependencies
- Added retry logic for `singularity pull` failures ([#158](https://github.com/ReproNim/containers/pull/158))
- Scripts refactored to use `singularity pull` instead of `singularity build`
- NeuroDesk URL base switched from CloudFront to `workers.dev`; arm64
  NeuroDesk images tracked in the registry without DataLad registration
- Improved error messages when parsing NeuroDesk image list entries; added
  deduplication of `(name, version)` entries to prevent URL flip-flopping
- Added `--pdb` CLI option for post-mortem debugging on exceptions
- git-annex branch commits now labelled via `annex.commitmessage`
- Fixed typing CI: bumped runner Python 3.8 → 3.13, pinned mypy target to 3.10
- bids-validator: workaround for deno runtime location change
- qsiprep: ignore keras config to avoid crashes ([#157](https://github.com/ReproNim/containers/pull/157))

---

## 0.20250527.0 (2025-05-27)

- Added many new versions of BIDS-Apps and NeuroDesk images
- `scripts/freeze_versions` was rewritten in Python
- `scripts/*` received many tune-ups to robustify operation and add additional
  testing

---

## 0.20240201.0 (2024-02-01)

- Added NeuroDesk images
- Added many new versions of BIDS-Apps
- `scripts/freeze_versions` was rewritten in Python
- `scripts/singularity_exec` got better handling to pass git config variables
  inside, and added passing `annex.pidlock` and `git safe.directory`

---

## 0.20230525.0 (2023-05-25)

Current state was 0.3-716-g417bbbe — a large number of changes since 0.3 (2020).

- Switched to date-based release scheme (MAJOR=0, MINOR=YYYYMMDD)
- `scripts/create_singularities` was rewritten in Python and placed on a
  cron job
- Added NeuroDesk Singularity containers (not mirrored from
  datasets.datalad.org)
- Over 250 new containers added overall
- All scripts and documentation are codespelled
- `scripts/freeze_versions` can now freeze into a super-dataset to avoid
  modifying the original ReproNim/containers dataset
- Replaced `shub://` URLs with explicit direct URLs to `datasets.datalad.org`,
  removing the dependency on the DataLad git-annex special remote

---

## 0.3 (2020-01-22)

- Large number of new containers or new versions added
- `singularity_cmd` enhanced with ability to fall back to Docker when
  Singularity is unavailable
- `create_singularities` updated to account for changes in Singularity Hub API
  and behavior
- `freeze_versions` helper created to assist with freezing container versions
  for `datalad-container` use

---

## 0.2 (2019-05-20)

- Extended README.md with examples
- New container: `simple_workflow`

---

## 0.1 (2019-05-15)

Initial collection of containers.

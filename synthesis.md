# Synthesis: framing, scope and plan

Status: first draft of 2026-12-29, for comments.
Numbers come from the `master` checkout at release 1.20261217.0, unless said otherwise.
Statements marked *(unchecked)* were not verified.

## 1. Venue

Aperture Neuro, the open access journal of OHBM.

- It is listed in [DOAJ](https://doaj.org/toc/2957-3963) (ISSN 2957-3963), under CC BY, with a publication fee of up to 1,000 USD and a waiver policy.
- Indexing in PubMed, Scopus and Web of Science is *(unchecked)*: the list on the [OHBM page](https://www.humanbrainmapping.org/aperture-neuro/) is an image, and `apertureneuro.org` was not reachable when this was written.
- Its article types and length limits are *(unchecked)* for the same reason.
- JOSS was ruled out: the object is a curated dataset with about 2,600 lines of scripts, and a JOSS paper has no room for the argument.

## 2. What the paper claims

ReproNim/containers turns container images which others publish into one versioned, uniformly invocable DataLad subdataset.
A study which installs it records, pins and can re-execute the exact computing environments it used.

The contribution is the layer which registries do not provide:

- per-study pinning of image versions in git history (`freeze_versions`);
- content checksums of every image (git-annex keys);
- one sanitized way to invoke every container (`scripts/singularity_cmd`);
- a re-executable record of every use (`datalad containers-run`);
- automated aggregation from machine-readable upstream listings (section 4);
- feedback to the upstream projects (section 5).

The paper says that the collection *facilitates STAMPED properties in the dataset which includes it*.
It does not call the collection an exemplar or "STAMPED-compliant", since Tracked and Distributable are only partly met for the collection itself (section 8).

## 3. Candidate titles

Preferred:

1. ReproNim/containers: a version-tracked container collection for composing reproducible neuroscience analyses

Alternatives:

2. ReproNim/containers: automated aggregation of community container images into a reusable STAMPED component
3. Putting the computing environment inside the study: the ReproNim/containers DataLad dataset
4. One subdataset, 470 tools: ReproNim/containers as shared infrastructure for STAMPED research objects
5. Containers as tracked tools: reproducible neuroscience computation for people and AI agents
6. From raw BIDS to re-executable derivatives in five commands with ReproNim/containers

"For people and AI agents" goes into the title only if the agent experiment of section 9 is run and reported.
Today the repository does not mention agents and has no `AGENTS.md`.

## 4. Angle: automation with aggregation

Nobody adds an image by hand.
`scripts/create_singularities`, run from cron by `scripts/create_singularities-cron.sh` with `--push`, reads listings which the upstream projects maintain, builds or fetches what is new, registers it for `datalad containers-run`, and publishes.

Sources which the script reads today:

| Family | Machine-readable source |
|---|---|
| BIDS Apps, converters, tools | `data/tools/{apps,converters,tools}.yml` of [bids-standard/bids-website](https://github.com/bids-standard/bids-website) |
| Versions of those images | tag listings of Docker Hub and of ghcr.io |
| NeuroDesk | `cvmfs/log.txt` of [NeuroDesk/neurocommand](https://github.com/NeuroDesk/neurocommand), images from `neurocontainers.neurodesk.workers.dev` |
| AIND ephys pipeline | `environment/images.json` of AllenNeuralDynamics/aind-ephys-pipeline |

Consequences worth stating in the paper:

- Adding a BIDS App to the collection means listing it on the BIDS website (`CONTRIBUTING.md`); the next run picks it up.
- The collection follows upstream without a curator in the loop: the last release had over 720 commits and about 580 new image files.
- The same run detects what changed upstream under an unchanged name (section 5).
- Releases, tags, GitHub releases and Zenodo DOIs are made by a workflow from `CHANGELOG.md`.

To do: describe the cron host, the schedule, and how failures are noticed.
To do: say what is still manual (choice of families, version regular expressions, skip lists).

## 5. Angle: working with the upstream projects

We work within BIDS and with NeuroDesk (Steffen Bollmann) so that the listings and the images are correct.
Tracking every image by content has already exposed problems which were then fixed upstream.

Evidence at hand:

- The changelog of 1.20261217.0 records about 50 NeuroDesk images rebuilt under an unchanged version, and 9 image files which NeuroDesk no longer lists.
  Content-addressed tracking is what detects this, and a study which froze the earlier image keeps it.
- Issues in this repository which record such interactions: #64 (adding NeuroDesk), #129 (the listing of BIDS Apps moved to a new repository), #162 (neurocontainers moved), #172 (config pointing to non-existent images), #118 and #82 (MRIQC), #175 (arm64 images), #184 (whole ghcr.io namespaces).

To do (needs the maintainers): list the issues and pull requests filed *upstream* (bids-website, NeuroDesk, individual BIDS Apps) which came out of this work, with what was fixed.
That list is the evidence for this angle, and it cannot be reconstructed from this repository alone.

## 6. Scope

In:

- Contents and organization: 13 families, 1,609 image files of 477 applications in the current tree, 470 registered containers, the recent extension to electrophysiology (NWB, SpikeInterface, AIND).
- The aggregation pipeline, its checks, CI and releases (section 4).
- The execution layer: sanitized runs, `freeze_versions`, the Docker shim for macOS, optional resource monitoring with `duct`.
- One worked study, the MRIQC example which CI runs nightly (`scripts/run-README-example`), ideally repeated with an electrophysiology container.
- An assessment against STAMPED at two levels: the collection itself, and a study which includes it.
- A comparison with NeuroDesk and CVMFS, BIDS Apps, Boutiques, datalad-container, BioContainers and plain registries.
- Use by AI agents, either as one sentence of discussion or as a reported experiment.

Out:

- Defining or defending STAMPED: one paragraph of recap, and a citation of the STAMPED manuscript, which does not mention the collection today.
- Benchmarks of the pipelines inside the containers.
- Claims of bit-identical results.
- Claims of security sandboxing: the wrapper sanitizes the environment for reproducibility, it binds the working directory writable, and the Docker path runs privileged.

## 7. Outline

1. Introduction: the computing environment as the unversioned part of a study
2. The collection: contents, sources, organization
3. Automated aggregation, checks and releases
4. Using it: subdataset, `containers-run`, freezing versions, sanitized execution
5. Worked example: from raw BIDS to a re-executable derivative dataset, by a person and by an agent
6. Working with upstream: what tracking by content has revealed
7. Assessment against STAMPED, limitations, roadmap
8. Related work
9. Availability, archiving and how to contribute

## 8. Assessment against STAMPED (from documents, nothing executed)

| Property | Rating | Why |
|---|---|---|
| Self-contained | strong | one dataset holds the images, the registrations, the runner and the bind fixtures |
| Tracked | partial | every image is a content-addressed key, but where it was built from is thinly recorded |
| Actionable | strong | `datalad containers-run`, `freeze_versions`, the README example run nightly |
| Modular | strong | meant to be a `code/containers` subdataset, pinned by the dataset which includes it |
| Portable | strong | sanitized execution, UTC and locale pinned, Docker shim, some arm64 images |
| Ephemeral | strong | throwaway `/tmp`, substitute `$HOME`, clean environment, CI from a fresh clone |
| Distributable | partial | public, with a DOI, but the DOI covers the git content and not the images |

Gaps to fix or to report:

- No recipe pins the digest of its upstream image: none of the 370 `Singularity.*` files has `@sha256`.
- Most images have no recipe here: 370 recipes against 1,609 image files.
- Additions of images are commits by a script, not `datalad run` records.
- The annex backend is MD5E.
- The Docker shim is `repronim/containers:latest`, and it runs privileged.
- `singularity_cmd` does not yet choose the image for the host architecture.
- `singularity_cmd` writes `binds/HOME/.gitconfig` inside the dataset on every run, so concurrent runs share state.
- The README still names Singularity Hub, which no longer exists.
- No archival copy of the image content (section 10).

## 9. Use by people and by AI agents

What holds today: the interface is uniform, listable (`datalad containers-list`) and non-interactive, and every invocation leaves a record which `datalad rerun` can redo.
That makes it usable by a script or by an agent as much as by a person.

What is a proposal: machine-readable descriptions of the interface of each container, and an `AGENTS.md`.

Smallest convincing experiment:

1. An agent gets an empty dataset, `code/containers`, and a public BIDS dataset, and is told to run quality control.
2. It must find, freeze and run `bids-mriqc` through `containers-run`.
3. A person runs `datalad rerun` on another machine and compares the outputs.
4. Control: the same task without the collection, to show what is lost.
5. The transcript and the resulting dataset are published.

## 10. Where to archive the images

### Sizes

Computed from the git-annex keys in the tree of 1.20261217.0, in decimal GB:

| Measure | Value |
|---|---|
| Image files | 1,609, of 477 applications |
| Total size | 4,729 GB |
| NeuroDesk family | 2,728 GB |
| BIDS family | 1,795 GB |
| All other families | about 205 GB |
| Median image | 1.4 GB |
| Largest image | 27.0 GB (`neurodesk-gouhfi`) |
| Images over 10 GB | 86 |
| Images over 20 GB | 7 |
| Images over 50 GB | 0 |
| Applications whose versions sum to over 50 GB | 22, holding 2,280 GB |
| Applications whose versions sum to over 200 GB | 1 (`bids-qsiprep`, 253 GB in 32 files) |
| Applications with over 100 image files | 0 |

Question: this total is 4.7 TB, not the 2.6 TB which was quoted.
Possibly 2.6 TB is what datasets.datalad.org holds, with NeuroDesk images available only from NeuroDesk; `git annex whereis` over the `git-annex` branch would tell.

### Limits of the candidates

| Where | Limits | DOI | Fit |
|---|---|---|---|
| [Zenodo](https://support.zenodo.org/help/en-gb/1-upload-deposit/80-what-are-the-size-limitations-of-zenodo) | 50 GB and 100 files per record; [one-time increase](https://help.zenodo.org/docs/deposit/manage-files/quota-increase) to 200 GB for a single record | yes, per version and per concept | every single image fits a record; see the layout below |
| [Figshare](https://info.figshare.com/user-guide/account-limits/), free account | 20 GB in total | yes | no |
| OSF | 50 GB per public project, small files only *(from a library guide)* | yes | no |
| Amazon S3 through the AWS Open Data Sponsorship Program | by agreement, renewed periodically *(unchecked)* | no | the whole collection, as an independent second remote; OpenNeuro and DANDI are hosted this way |
| ghcr.io, with `apptainer push oras://` | free for public packages, size of a single blob limited *(both unchecked)* | no | a second remote which `apptainer pull` reads directly; not an archive |
| Internet Archive | no stated quota *(unchecked)* | no | a third copy at no cost; git-annex can use it through its S3 interface |
| GIN (G-Node) | git-annex native, DOIs; terabytes need an agreement *(unchecked)* | yes | possible for a subset |
| Software Heritage | source code only | SWHID | for the git history and the recipes, not for the images |

### Recommendation

Two tiers, because no free archive with DOIs takes 4.7 TB without an agreement.

1. **Zenodo, one image per record, one concept DOI per application.**
   The application, such as `repronim-containers-bids-fmriprep`, is the Zenodo "concept", and every image version is a new version of that record with a single file (two with arm64).
   Every image is under 50 GB, so no quota increase is needed.
   Versions do "build up" under one concept DOI, while each version DOI names exactly one image, which is what a study should cite.
   Depositing all versions of an application in one record would not work: 22 applications exceed 50 GB, and the increase to 200 GB is granted once.
   Zenodo publishes an MD5 checksum of every file *(unchecked)*, which is the checksum inside our MD5E keys, so a deposit can be verified without a download.
   The file URLs are registered with `git annex registerurl`, and the deposit can become one more step of `create_singularities`.

2. **Write to Zenodo before depositing in bulk.**
   Their policy asks for an upfront agreement on fair usage, and 1,609 records of 4.7 TB is not ordinary use.
   A defensible first request is the subset which nobody else archives: the BIDS family and the small families, about 2.0 TB.
   A smaller start, enough for the paper: the images of the worked examples, and the latest release of each BIDS App.

3. **NeuroDesk images: agree with NeuroDesk first.**
   They are 58% of the volume, and NeuroDesk already distributes them through object storage and CVMFS.
   One archival copy made together is better than two.
   The rebuilt images of section 5 are an argument for archiving them by content.

4. **A bulk second remote for everything**, as an S3 bucket under the AWS Open Data programme, or ghcr.io for the images which fit.
   It is not an archive, but it removes the dependence on a single server and answers issue #155 (slow downloads from datasets.datalad.org).

5. **Report availability per image in the paper**: for each image, the number of independent locations and whether one of them is an archive, from `git annex whereis`.

Open questions:

- Is a Dartmouth institutional repository an option for the bulk copy?
- Should old `.sing` and `.simg` images which were rebuilt as `.sif` be archived?
- Licences: some images contain software which may not be redistributed freely (FreeSurfer needs a licence file to run, but may be redistributed; others are *unchecked*).
  A deposit under a DOI needs a licence statement per record.

## 11. Work before submission, in order

1. Decide the archiving layout (section 10) and deposit at least the images of the worked examples.
2. Record the digest of the upstream image for every new image, and report how many images have a recipe.
3. Pin the Docker shim to a tag or a digest.
4. Collect evidence of use: datasets which include the collection as a submodule, citations of the DOI or of RRID:SCR_018467, download logs.
5. Collect the list of upstream issues and fixes (section 5).
6. Run the agent experiment, if the claim stays (section 9).
7. Update `CITATION.cff`, which still says "neuroimaging".
8. Check bioRxiv and the ReproNim list of publications for an earlier description of the collection.
9. Authorship from the full history, with CRediT roles.
10. Run the hands-on part of the assessment: availability of a sample of images, the `bats` tests, the README example.

## 12. Not yet checked

- Aperture Neuro: article types, length limits, indexing beyond DOAJ.
- The related-work papers (Neurodesk, BIDS Apps, Boutiques, FAIRly big, BioContainers) were recalled, not read.
- The history of this repository beyond the last 50 commits, and the `git-annex` branch.
- Limits of ghcr.io, the Internet Archive, GIN and the AWS programme.

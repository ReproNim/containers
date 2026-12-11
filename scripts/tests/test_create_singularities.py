"""Tests for the helpers of scripts/create_singularities

Run with `nox -e test` under scripts/ .
"""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
import sys
from typing import Any, Optional

import pytest
import requests

SCRIPT = Path(__file__).parent.parent / "create_singularities"
loader = SourceFileLoader("create_singularities", str(SCRIPT))
spec = spec_from_loader(loader.name, loader)
assert spec is not None
cs = module_from_spec(spec)
# dataclasses need to find the module while it is being loaded
sys.modules[loader.name] = cs
loader.exec_module(cs)


def tag(name: str, *archs: str) -> dict[str, Any]:
    return {
        "name": name,
        "images": [{"architecture": a, "os": "linux"} for a in archs],
    }


@pytest.mark.parametrize(
    "t,expected",
    [
        ("26.1.1", ("26.1.1", None)),
        ("26.1.1-arm64", ("26.1.1", "arm64")),
        ("26.1.1-amd64", ("26.1.1", "amd64")),
        ("26.0.0rc1-arm64", ("26.0.0rc1", "arm64")),
        ("v1.0_x86_64", ("v1.0", "amd64")),
        ("1.0-AArch64", ("1.0", "arm64")),
        ("1.0-arm64v8", ("1.0", "arm64")),
        ("1.2.386", ("1.2.386", None)),
        ("1.2-386", ("1.2-386", None)),
        ("1.2-i386", ("1.2", "386")),
        ("latest", ("latest", None)),
        ("arm64", ("arm64", None)),
    ],
)
def test_split_arch_suffix(t: str, expected: tuple[str, Optional[str]]) -> None:
    assert cs.split_arch_suffix(t) == expected


# What https://hub.docker.com/r/nipreps/mriqc/tags looked like when we
# mistakenly switched to arm64 images
MRIQC_TAGS = [
    tag("latest", "amd64", "arm64"),
    tag("26.1.1", "amd64", "arm64"),
    tag("26.1.1-arm64", "arm64", "unknown"),
    tag("26.1.1-amd64", "amd64", "unknown"),
    tag("26.1.0", "amd64", "arm64"),
    tag("26.1.0-arm64", "arm64", "unknown"),
    tag("26.1.0-amd64", "amd64", "unknown"),
    tag("26.0.0rc1", "amd64", "arm64"),
    tag("26.0.0rc1-arm64", "arm64", "unknown"),
    tag("26.0.0rc1-amd64", "amd64", "unknown"),
]


@pytest.mark.parametrize(
    "tags,kwargs,expected",
    [
        (MRIQC_TAGS, {}, ("26.1.1", "26.1.1")),
        (MRIQC_TAGS[::-1], {}, ("26.1.1", "26.1.1")),
        (MRIQC_TAGS, {"arch": "arm64"}, ("26.1.1", "26.1.1")),
        # no multi-arch tag -- take the one explicitly for our architecture
        # but do not carry architecture into the version
        (
            [tag("1.1-arm64", "arm64"), tag("1.1-amd64", "amd64"), tag("1.0", "amd64")],
            {},
            ("1.1", "1.1-amd64"),
        ),
        # the same if Docker Hub does not tell architectures
        ([tag("1.1-arm64"), tag("1.1-amd64"), tag("1.0")], {}, ("1.1", "1.1-amd64")),
        # do not switch to a newer release until it has our architecture
        (
            [tag("2.0-arm64", "arm64"), tag("1.0-arm64", "arm64"), tag("1.0", "amd64")],
            {},
            ("1.0", "1.0"),
        ),
        ([tag("2.0", "arm64"), tag("1.0", "amd64", "arm64")], {}, ("1.0", "1.0")),
        # pre-releases are not hidden by the architecture suffix
        ([tag("2.0rc1-amd64", "amd64"), tag("1.0", "amd64")], {}, ("1.0", "1.0")),
        ([tag("2.0rc1-arm64"), tag("2.0a1"), tag("master")], {}, None),
        # nothing for our architecture at all
        ([tag("2.0-arm64", "arm64"), tag("1.0-arm64", "arm64")], {}, None),
        ([tag("2.0-arm64", "arm64")], {}, None),
        # prefixes of the versions
        ([tag("v1.2.3", "amd64"), tag("v1.10.0", "amd64")], {}, ("1.10.0", "v1.10.0")),
        # a single tag is taken as is, unless only good versions requested
        ([tag("latest", "amd64")], {}, ("latest", "latest")),
        ([tag("latest", "amd64")], {"only_good_versions": True}, None),
        ([tag("1.0", "amd64")], {"only_good_versions": True}, ("1.0", "1.0")),
        ([], {}, None),
        # version_regex
        (
            [tag("21.0.1"), tag("20.2.7"), tag("20.2.7-arm64"), tag("20.2.6")],
            {"version_regex": r"^v?20\.2\.[0-9]+$"},
            ("20.2.7", "20.2.7"),
        ),
        # version_regex is matched against the tag without architecture
        (
            [tag("20.2.7-amd64"), tag("20.2.7-arm64"), tag("20.2.6")],
            {"version_regex": r"^v?20\.2\.[0-9]+$"},
            ("20.2.7", "20.2.7-amd64"),
        ),
        # multi-arch tag lacks our architecture, but there is explicit one
        ([tag("1.1", "arm64"), tag("1.1-amd64", "amd64")], {}, ("1.1", "1.1-amd64")),
        ([tag("1.1-amd64", "amd64"), tag("1.1", "arm64")], {}, ("1.1", "1.1-amd64")),
        # architecture not in the suffix, but Docker Hub tells
        ([tag("2.0-arm64-gpu", "arm64"), tag("1.0", "amd64")], {}, ("1.0", "1.0")),
        # single tag with architecture
        ([tag("1.0-amd64", "amd64")], {}, ("1.0", "1.0-amd64")),
        ([tag("latest"), tag("2.0-arm64")], {}, None),
        # only Linux images count
        (
            [
                {"name": "2.0", "images": [{"architecture": "amd64", "os": "windows"}]},
                tag("1.0", "amd64"),
            ],
            {},
            ("1.0", "1.0"),
        ),
        # no information on images
        ([{"name": "1.1", "images": None}, {"name": "1.0"}], {}, ("1.1", "1.1")),
        # unknown architecture alone does not disqualify
        ([tag("1.1", "unknown"), tag("1.0", "amd64")], {}, ("1.1", "1.1")),
    ],
)
def test_select_last_version_tag(
    tags: list[dict[str, Any]],
    kwargs: dict[str, Any],
    expected: Optional[tuple[str, str]],
) -> None:
    assert cs.select_last_version_tag(tags, "some/image", **kwargs) == expected


@pytest.mark.parametrize(
    "tags,version_tag,kwargs,expected",
    [
        (MRIQC_TAGS, "26.1.1", {}, {"arm64": "26.1.1-arm64"}),
        (MRIQC_TAGS, "26.1.0", {}, {"arm64": "26.1.0-arm64"}),
        (MRIQC_TAGS, "26.1.1-amd64", {}, {"arm64": "26.1.1-arm64"}),
        (MRIQC_TAGS, "26.1.1", {"arch": "arm64"}, {"amd64": "26.1.1-amd64"}),
        (MRIQC_TAGS, "latest", {}, {}),
        # only explicitly tagged ones, and only of the same version
        ([tag("1.0", "amd64", "arm64"), tag("0.9-arm64", "arm64")], "1.0", {}, {}),
        (
            [tag("v1.0"), tag("v1.0-aarch64"), tag("v1.0_arm64"), tag("v1.0-s390x")],
            "v1.0",
            {},
            {"arm64": "v1.0-aarch64", "s390x": "v1.0-s390x"},
        ),
        # name of the tag does not match what Docker Hub tells
        ([tag("1.0", "amd64"), tag("1.0-arm64", "amd64")], "1.0", {}, {}),
    ],
)
def test_select_other_arch_tags(
    tags: list[dict[str, Any]],
    version_tag: str,
    kwargs: dict[str, Any],
    expected: dict[str, str],
) -> None:
    assert cs.select_other_arch_tags(tags, version_tag, **kwargs) == expected


@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "repoid,expected",
    [
        ("nipreps/fmriprep", "bids-fmriprep--1.0"),
        ("pennlinc/toy_bids_app", "bids-toy-bids-app--1.0"),
        ("ghcr.io/unfmontreal/skullduggery", "bids-skullduggery--1.0"),
        ("afni", "bids-afni--1.0"),
    ],
)
def test_get_imagename(repoid: str, expected: str) -> None:
    assert cs.get_imagename(repoid, "bids", "1.0") == expected


def response(url: str, status: int, body: Any = None, **headers: str) -> requests.Response:
    r = requests.Response()
    r.url, r.status_code = url, status
    r._content = json.dumps(body).encode()
    r.headers.update(headers)
    return r


@pytest.mark.ai_generated
@pytest.mark.parametrize("auth", [True, False])
def test_get_oci_tag_records(monkeypatch: pytest.MonkeyPatch, auth: bool) -> None:
    pages = {
        "": ({"tags": ["1.0", "latest"]}, '</v2/o/i/tags/list?last=latest&n=2>; rel="next"'),
        "?last=latest&n=2": ({"tags": ["1.1-arm64"]}, ""),
    }

    def get(url: str, headers: Any = None, params: Any = None) -> requests.Response:
        if url == "https://ghcr.io/token":
            assert params == {"service": "ghcr.io", "scope": "repository:o/i:pull"}
            return response(url, 200, {"token": "T"})
        if auth and headers != {"Authorization": "Bearer T"}:
            challenge = 'Bearer realm="https://ghcr.io/token",service="ghcr.io",scope="repository:o/i:pull"'
            return response(url, 401, **{"www-authenticate": challenge})
        body, link = pages[url.removeprefix("https://ghcr.io/v2/o/i/tags/list")]
        return response(url, 200, body, link=link)

    monkeypatch.setattr(cs.requests, "get", get)
    tags = cs.Builder.get_docker_tag_records("ghcr.io/o/i")
    assert tags == [{"name": "1.0"}, {"name": "latest"}, {"name": "1.1-arm64"}]
    assert cs.select_last_version_tag(tags, "ghcr.io/o/i") == ("1.0", "1.0")


@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "text,expected",
    [
        # apps.yml
        ('-   gh: bids-apps/afni_proc\n    dh: bids/afni_proc\n', ["bids/afni_proc"]),
        ('  - gh: "a/b"\n    dh: "A/B_c"\n', ["A/B_c"]),
        ("-   gh: a/b\n    ghcr: unfmontreal/skullduggery\n", ["ghcr.io/unfmontreal/skullduggery"]),
        # commented out, e.g. the templates in those files
        ('  #   dh: "user/repo"\n  #   ghcr: "owner/name" on ghcr.io\n', []),
        ("#             url: https://hub.docker.com/r/??\n", []),
        # converters.yml
        (
            "    -   name: pypi\n        url: https://pypi.org/project/phys2bids\n"
            "    -   name: ghcr\n        url: https://ghcr.io/physiopy/phys2bids\n",
            ["ghcr.io/physiopy/phys2bids"],
        ),
        (
            "    -   name: dockerhub\n        url: https://hub.docker.com/r/cbinyu/bidsphysio/\n",
            ["cbinyu/bidsphysio"],
        ),
        # tools.yml: could be a list of urls
        (
            "    -   name: dockerhub\n        url:\n"
            "        -   https://hub.docker.com/r/garikoitz/prfsynth\n"
            "        -   https://hub.docker.com/r/garikoitz/prfanalyze-vista\n",
            ["garikoitz/prfsynth", "garikoitz/prfanalyze-vista"],
        ),
        ("    repo_url: https://github.com/nipy/heudiconv\n", []),
    ],
)
def test_find_bids_website_images(text: str, expected: list[str]) -> None:
    assert cs.find_bids_website_images(text) == expected


@pytest.mark.ai_generated
def test_get_docker_repositories_paginated(monkeypatch: pytest.MonkeyPatch) -> None:
    base = "https://registry.hub.docker.com/v2/repositories/ns"

    def repo(name: str, type_: str = "image") -> dict[str, str]:
        return {"name": name, "namespace": "ns", "repository_type": type_}

    pages = {
        f"{base}?page_size=100": {
            "results": [repo("a"), repo("p", "plugin")],
            "next": f"{base}?page=2&page_size=100",
        },
        f"{base}?page=2&page_size=100": {"results": [repo("b")], "next": None},
    }
    monkeypatch.setattr(cs.requests, "get", lambda url: response(url, 200, pages[url]))
    assert list(cs.Builder.get_docker_repositories("ns")) == ["ns/a", "ns/b"]
    assert list(cs.Builder.get_docker_repositories("ns", full=False)) == ["a", "b"]


# Tags as found for the images of micro ephys families
# https://github.com/ReproNim/containers/issues/182
@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "tags,kwargs,expected",
    [
        # ghcr.io/catalystneuro/neuroconv
        (
            ["latest", "dev", "v0.4.8", "2024-03-22", "2024-07-29", "v0.9.2", "v0.9.3", "v0.10.0"],
            {"only_good_versions": True},
            ("0.10.0", "v0.10.0"),
        ),
        # spikeinterface/kilosort4-base: prefer the one with (newer) cuda
        (
            ["latest", "4.1.7_cuda-13.3.0", "4.1.7_cuda-12.0.0", "4.0.38_cuda-12.0.0"],
            {"only_good_versions": True},
            ("4.1.7_cuda-13.3.0", "4.1.7_cuda-13.3.0"),
        ),
        # spikeinterface/kilosort3-compiled-base
        (
            ["latest", "3.0.2_cuda-11.2.2", "3.0.2", "0.2.0", "0.1.0"],
            {"only_good_versions": True},
            ("3.0.2_cuda-11.2.2", "3.0.2_cuda-11.2.2"),
        ),
        # spikeinterface/klusta-base
        (["latest", "0.2.7"], {"only_good_versions": True}, ("0.2.7", "0.2.7")),
        # ghcr.io/allenneuraldynamics/aind-ephys-spikesort-dartsort
        (
            ["1.5.0-dev", "1.5.0", "latest", "1.6.0-dev", "1.5.2", "0.5.31", "1.5.3-dev", "1.5.3"],
            {"only_good_versions": True, "version_regex": cs.AIND_VERSION_REGEX},
            ("1.5.3", "1.5.3"),
        ),
        # ghcr.io/allenneuraldynamics/aind-ephys-pipeline-base
        (
            ["latest", "si-0.104.9", "si-", "1.4.0-aind", "1.4.0", "1.10.0", "1.9.1", "1.11.0-dev"],
            {"only_good_versions": True, "version_regex": cs.AIND_VERSION_REGEX},
            ("1.10.0", "1.10.0"),
        ),
        # only unreleased ones
        (
            ["latest", "si-0.102.3", "1.6.0-dev"],
            {"only_good_versions": True, "version_regex": cs.AIND_VERSION_REGEX},
            None,
        ),
    ],
)
def test_select_last_version_tag_ephys(
    tags: list[str], kwargs: dict[str, Any], expected: Optional[tuple[str, str]]
) -> None:
    records = [{"name": t} for t in tags]
    assert cs.select_last_version_tag(records, "o/i", **kwargs) == expected


@pytest.mark.ai_generated
def test_find_aind_images() -> None:
    text = json.dumps(
        {
            "base": {"dockerfile": "Dockerfile_base", "image_name": "aind-ephys-pipeline-base"},
            "ks4": {"dockerfile": "Dockerfile_kilosort4", "image_name": "aind-ephys-spikesort-kilosort4"},
        }
    )
    assert cs.find_aind_images(text) == [
        "ghcr.io/allenneuraldynamics/aind-ephys-pipeline-base",
        "ghcr.io/allenneuraldynamics/aind-ephys-spikesort-kilosort4",
    ]


@pytest.mark.ai_generated
def test_prepare_docker_image_name(tmp_path: Path) -> None:
    builder = cs.Builder(tmp_path, tmp_path / "images", tmp_path / "tmp", set())
    image = builder.prepare_docker_image(
        "ghcr.io/allenneuraldynamics/aind-ephys-pipeline-base", "1.5.3", "1.5.3",
        "aind", name="ephys-pipeline-base",
    )
    assert image.imagename == "aind-ephys-pipeline-base--1.5.3"
    assert image.imagefile == tmp_path / "images/aind/aind-ephys-pipeline-base--1.5.3.sif"
    assert image.docker_uri == "docker://ghcr.io/allenneuraldynamics/aind-ephys-pipeline-base:1.5.3"


@pytest.mark.ai_generated
def test_select_old_images() -> None:
    d = Path("images/aind")
    dates = {
        d / "aind-ephys-pipeline-base--1.4.0.sif": 100.0,
        d / "aind-ephys-pipeline-base--1.4.0-arm64.sif": 100.0,
        d / "aind-ephys-pipeline-base--1.5.0.sif": 200.0,
        d / "aind-ephys-pipeline-base--1.5.3.sif": 300.0,
    }
    last = "aind-ephys-pipeline-base--1.5.3"
    assert cs.select_old_images(dates, last, 100) == []
    assert cs.select_old_images(dates, last, 201) == sorted(list(dates)[:3])
    # the last one is kept however old it is, also for other architectures,
    # but not the ones of the versions which merely start with it
    dates = {
        d / f"{last}.sif": 1.0,
        d / f"{last}-arm64.sif": 1.0,
        d / f"{last}-1.sif": 1.0,
        d / f"{last}0.sif": 1.0,
    }
    assert cs.select_old_images(dates, last, 1000) == [
        d / f"{last}-1.sif",
        d / f"{last}0.sif",
    ]


@pytest.mark.ai_generated
def test_prune_old_images(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    def git(*args: str, date: str = "") -> None:
        env = {"GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date} if date else {}
        subprocess.run(
            ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args],
            cwd=tmp_path, check=True, env={**cs.os.environ, **env},
        )

    d = tmp_path / "images" / "aind"
    d.mkdir(parents=True)
    git("init", "-q")
    for version, date in [("1.0.0", "2020-01-01T00:00:00"), ("1.1.0", "2020-06-01T00:00:00")]:
        (d / f"aind-x--{version}.sif").write_text(version)
        (d / f"aind-xy--{version}.sif").write_text(version)
        git("add", ".")
        git("commit", "-q", "-m", version, date=date)
    (d / "aind-x--1.2.0.sif").write_text("not in git")
    builder = cs.Builder(tmp_path, tmp_path / "images", tmp_path / "tmp", set())
    saved = []

    def runcmd(*args: str, **kwargs: Any) -> Any:
        if args[0] == "datalad":
            saved.append(args)
            return None
        return orig(builder, *args, **kwargs)

    orig = cs.Builder.runcmd
    monkeypatch.setattr(builder, "runcmd", runcmd)
    # nothing is old enough
    builder.prune_old_images("aind-x--1.1.0", "aind", 100000)
    assert not saved
    builder.prune_old_images("aind-x--1.1.0", "aind", 365)
    assert sorted(p.name for p in d.iterdir()) == [
        "aind-x--1.1.0.sif", "aind-x--1.2.0.sif",
        "aind-xy--1.0.0.sif", "aind-xy--1.1.0.sif",
    ]
    assert saved == [(
        "datalad", "save", "-m",
        "Remove 1 image(s) of aind-x added over 365 days ago",
        str(d / "aind-x--1.0.0.sif"),
    )]

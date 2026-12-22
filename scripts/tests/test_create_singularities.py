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
        # bids/freesurfer: VERSION-unstable moves, VERSION-DATE is the release
        (
            [tag("8.2.0-unstable"), tag("8.2.0-20251031"), tag("8-unstable")],
            {},
            ("8.2.0-20251031", "8.2.0-20251031"),
        ),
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
def test_get_docker_tag_records_paginated(monkeypatch: pytest.MonkeyPatch) -> None:
    # tags of an LTS series are not among the most recently updated ones,
    # so they are not on the first page
    base = "https://registry.hub.docker.com/v2/repositories/nipreps/fmriprep/tags"
    pages = {
        f"{base}?page_size=100": {
            "next": f"{base}?page=2&page_size=100",
            "results": [tag("26.0.0", "amd64"), tag("25.2.8", "amd64")],
        },
        f"{base}?page=2&page_size=100": {
            "next": None,
            "results": [tag("20.2.8", "amd64"), tag("20.2.7", "amd64")],
        },
    }
    monkeypatch.setattr(cs.requests, "get", lambda url: response(url, 200, pages[url]))
    records = cs.Builder.get_docker_tag_records("nipreps/fmriprep")
    assert [r["name"] for r in records] == ["26.0.0", "25.2.8", "20.2.8", "20.2.7"]
    assert cs.select_last_version_tag(
        records, "nipreps/fmriprep", version_regex=r"^v?20\.2\.[0-9]+$"
    ) == ("20.2.8", "20.2.8")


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


# Each is in the expected order, oldest first.  NeuroDesk ones are as they
# were listed by NeuroDesk
@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "versions",
    [
        # numbers are compared as numbers
        ["0.1.8", "0.1.13", "0.1.14"],  # brats
        ["9.8.0", "13.2.0"],  # qsmxt
        ["2.0.2", "2.0.5", "2.0.9", "2.0.20", "2.0.64"],  # vesselboost
        ["2024b", "2025b", "2026a"],  # matlabruntime
        ["3.0.2", "3.0.2_cuda-9.0", "3.0.2_cuda-11.2.2"],
        # leading v is ignored
        ["v0.2.3", "v0.2.10"],
        ["1.2", "v1.3"],
        # pre-releases are older than the release, the rest is newer
        ["2.1.1a2", "2.1.1"],  # dafne
        ["1.0a2", "1.0a10", "1.0rc1", "1.0rc10", "1.0", "1.0-1", "1.0.post1"],
        ["1.5.0-dev", "1.5.0"],
        # not starting with a number are older
        ["r1933", "r2166", "12.9", "26.0.rc3", "26.0.3"],  # cat12
        ["chen.2024.04.19", "2020.10", "2026.7.25"],  # dsistudio
        ["r999", "r1000"],
        # dates are older than "proper" versions
        ["20251008", "20251008.1.0"],  # deepdisco
        ["20260603", "1.0.0"],  # dwidenoise2
    ],
)
def test_version_key(versions: list[str]) -> None:
    assert sorted(versions[::-1], key=cs.version_key) == versions


@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "version,expected",
    [
        ("1.0rc1", True),
        ("1.0rc", True),
        ("2.1.1a2", True),
        ("1.0-dev", True),
        ("0.2.8-beta", True),
        ("1.0", False),
        ("1.0.post1", False),
        ("3.0.2_cuda-11.2.1", False),
        ("7.4.1-unstable", True),
        ("latest", False),
    ],
)
def test_is_prerelease(version: str, expected: bool) -> None:
    assert cs.is_prerelease(version) is expected


@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "container,name,flavor,version,date,imagename,containername",
    [
        ("afni_21.2.00_20210714", "afni", None, "21.2.00", "20210714",
         "neurodesk-afni--21.2.00", "neurodesk-afni"),
        ("spinalcordtoolbox_gpu_7.3.3_20260904", "spinalcordtoolbox", "gpu", "7.3.3",
         "20260904", "neurodesk-spinalcordtoolbox--7.3.3_gpu", "neurodesk-spinalcordtoolbox-gpu"),
        ("x_gpu_arm64_1.0_20260904", "x", "gpu_arm64", "1.0", "20260904",
         "neurodesk-x--1.0_gpu_arm64", "neurodesk-x-gpu-arm64"),
    ],
)
def test_neurodesk_image_from_container(
    container: str, name: str, flavor: Optional[str], version: str, date: str,
    imagename: str, containername: str,
) -> None:
    img = cs.NeuroDeskSingularityImage.from_container(container)
    assert (img.name, img.flavor, img.version, img.date) == (name, flavor, version, date)
    assert img.imagename == imagename
    assert img.containername == containername
    assert img.urls == [f"https://neurocontainers.neurodesk.workers.dev/{container}.simg"]
    with pytest.raises(ValueError):
        cs.NeuroDeskSingularityImage.from_container("afni_21.2.00")


@pytest.mark.ai_generated
def test_plan_neurodesk_registrations() -> None:
    def avail(*containers: str) -> list[tuple[Any, str]]:
        return [
            (cs.NeuroDeskSingularityImage.from_container(c), f"images/neurodesk/{c}.simg")
            for c in containers
        ]

    available = {
        # registered one is of an older version which was rebuilt
        "neurodesk-lesymap": avail("lesymap_0.0.0.9221_20261014", "lesymap_0.0.0.9222_20250730"),
        # registered one is the latest
        "neurodesk-brats": avail("brats_0.1.14_20261013", "brats_0.1.8_20260821"),
        # registered one is gone, but there is another version
        "neurodesk-fsl": avail("fsl_6.0.7.8_20240101"),
        # was not registered yet
        "neurodesk-new": avail("new_1.0_20261201"),
        "neurodesk-sct-gpu": avail("sct_gpu_7.3.4_20260916"),
    }
    registered = {
        "neurodesk-lesymap": "images/neurodesk/lesymap_0.0.0.9221_20261014.simg",
        "neurodesk-brats": "images/neurodesk/brats_0.1.14_20261013.simg",
        "neurodesk-fsl": "images/neurodesk/fsl_6.0.7.4_20231005.simg",
        # NeuroDesk lists no image for it any longer
        "neurodesk-exploreasl": "images/neurodesk/exploreasl_1.11.0_20230101.simg",
    }
    assert cs.plan_neurodesk_registrations(available, registered) == (
        {
            "neurodesk-lesymap": "images/neurodesk/lesymap_0.0.0.9222_20250730.simg",
            "neurodesk-fsl": "images/neurodesk/fsl_6.0.7.8_20240101.simg",
            "neurodesk-new": "images/neurodesk/new_1.0_20261201.simg",
            "neurodesk-sct-gpu": "images/neurodesk/sct_gpu_7.3.4_20260916.simg",
        },
        ["neurodesk-exploreasl"],
    )
    # nothing to do if all is as it should be
    assert cs.plan_neurodesk_registrations(
        {"neurodesk-brats": available["neurodesk-brats"]},
        {"neurodesk-brats": registered["neurodesk-brats"]},
    ) == ({}, [])


@pytest.mark.ai_generated
def test_get_push_remotes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    # no influence from the configuration of the user
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp_path, check=True)

    git("init", "-q", "-b", "master")
    builder = cs.Builder(
        repo_dir=tmp_path, images_dir=tmp_path / "images", tmp_dir=tmp_path, githubids=set()
    )
    assert builder.get_push_remotes() == ("master", [])
    # as git does if nothing says where to push
    git("remote", "add", "origin", "https://example.com/origin")
    assert builder.get_push_remotes() == ("master", ["origin"])
    git("config", "branch.master.remote", "github")
    # not a git remote (yet): has no URL
    assert builder.get_push_remotes() == ("master", [])
    for remote in "github", "datalad-public", "backup":
        git("remote", "add", remote, f"https://example.com/{remote}")
    assert builder.get_push_remotes() == ("master", ["github"])
    # dependencies are pushed first, each remote once, also if they are
    # circular; special remotes of git-annex (no URL) are not for git push
    git("config", "--add", "remote.github.datalad-publish-depends", "datalad-public")
    git("config", "--add", "remote.github.datalad-publish-depends", "backup")
    git("config", "--add", "remote.github.datalad-publish-depends", "storage")
    git("config", "--add", "remote.backup.datalad-publish-depends", "datalad-public")
    git("config", "--add", "remote.datalad-public.datalad-publish-depends", "github")
    git("config", "remote.storage.annex-uuid", "0-0")
    assert builder.get_push_remotes() == ("master", ["datalad-public", "backup", "github"])
    git("config", "remote.pushDefault", "backup")
    assert builder.get_push_remotes() == ("master", ["github", "datalad-public", "backup"])
    git("config", "branch.master.pushRemote", "datalad-public")
    assert builder.get_push_remotes() == ("master", ["backup", "github", "datalad-public"])

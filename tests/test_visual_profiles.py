"""Visual-path profiles and data factors (docs/PHASE9_CONTRACT.md §5.7, §5.3 6, #4).

``preview`` and ``full`` live in ``minegs/visual/profiles/`` (the measurement path's
``train run --profile`` never finds them), carry upstream values only, and have no
``data_factor`` key: that comes from the input kind, ``video360`` {1}, ``video`` and ``image_set``
{4, 2}, defaults 1 / 4 / 4.
"""

from __future__ import annotations

import contextlib
import re
from importlib import resources
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from minegs.core.errors import ContractError
from minegs.ingest.video.models import FrameSetKind
from minegs.train import profiles as train_profiles
from minegs.train.backends.gsplat import GsplatBackend
from minegs.train.profiles import Profile, load_profile
from minegs.visual import profiles as visual_profiles
from minegs.visual.profiles import (
    DATA_FACTORS,
    DEFAULT_DATA_FACTOR,
    VISUAL_BACKEND_ARGS,
    VISUAL_PROFILES,
    load_visual_profile,
    profile_sources,
    resolve_data_factor,
)
from minegs.visual.records import ProfileBlock
from minegs.viz.wording import visual_violations

ROOT = Path(__file__).resolve().parents[1]
MAX_STEPS = {"preview": 7000, "full": 30000}


def _raw(name: str) -> dict:
    text = (resources.files("minegs.visual.profiles") / f"{name}.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def test_the_two_profiles_and_nothing_else():
    assert VISUAL_PROFILES == ("preview", "full")
    shipped = sorted(
        p.name
        for p in resources.files("minegs.visual.profiles").iterdir()
        if p.name.endswith(".yaml")
    )
    assert shipped == ["full.yaml", "preview.yaml"]


@pytest.mark.parametrize("name", ["preview", "full"])
def test_each_profile_is_upstream_default_with_its_step_count(name):
    p = load_visual_profile(name)
    assert isinstance(p, Profile)
    assert p.name == name
    assert p.backend == "gsplat"
    assert p.max_steps == MAX_STEPS[name]
    assert p.backend_args == {
        "strategy": "default",
        "normalize_world_space": False,
        "save_ply": True,
        "ply_steps": [7000, 30000],
    }
    assert dict(VISUAL_BACKEND_ARGS) == p.backend_args
    assert p.requests == {}  # no capability beyond upstream's defaults (no mcmc, no packed)
    assert p.max_images is None  # no image subset (§5.3 3)
    assert p.data_factor == 1  # Profile's default: not set by the file


@pytest.mark.parametrize("name", ["preview", "full"])
def test_the_files_have_no_data_factor_key(name):
    """§5.7 #4: data_factor depends on the input kind, not on the profile."""
    raw = _raw(name)
    assert "data_factor" not in raw
    assert set(raw) == {
        "schema_version",
        "name",
        "description",
        "backend",
        "max_steps",
        "backend_args",
    }
    assert "data_factor" not in raw["backend_args"]
    assert "packed" not in raw["backend_args"] and "cap_max" not in raw["backend_args"]


@pytest.mark.parametrize("name", ["preview", "full"])
def test_every_load_is_a_fresh_object(name):
    """The visual path sets ``data_factor`` on the loaded profile; that must not leak."""
    first = load_visual_profile(name)
    first.data_factor = 4
    first.backend_args["ply_steps"].append(1)
    again = load_visual_profile(name)
    assert again.data_factor == 1
    assert again.backend_args["ply_steps"] == [7000, 30000]
    assert VISUAL_BACKEND_ARGS["ply_steps"] == [7000, 30000]


@pytest.mark.parametrize(
    "name", ["light", "heavy", "Preview", "preview.yaml", "", "../profiles/preview", "fast"]
)
def test_other_names_are_refused(name):
    with pytest.raises(ContractError, match="unknown visual profile"):
        load_visual_profile(name)


def test_a_yaml_path_is_not_a_visual_profile(tmp_path, monkeypatch):
    """Unlike ``load_profile``, no file of the user's own: the visual commands take only the two."""
    custom = tmp_path / "preview"
    custom.write_text(
        'schema_version: "1.0"\nname: preview\nbackend: gsplat\nmax_steps: 10\n', encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    assert load_visual_profile("preview").max_steps == 7000  # the shipped file, not ./preview
    for given in (str(custom), str(tmp_path / "preview.yaml")):
        with pytest.raises(ContractError, match="unknown visual profile"):
            load_visual_profile(given)


@pytest.mark.parametrize("name", ["preview", "full"])
def test_the_measurement_path_does_not_find_them(name, tmp_path, monkeypatch):
    """§5.3 6: ``train run --profile preview`` must not resolve to a visual profile."""
    monkeypatch.chdir(tmp_path)  # no file of that name in the working directory
    assert name not in train_profiles.BUILTIN
    with pytest.raises(ContractError, match="unknown profile"):
        load_profile(name)
    train_dir = Path(train_profiles.__file__).parent
    assert not (train_dir / f"{name}.yaml").exists()


def test_the_profiles_ship_as_package_data():
    """``pip install`` (not editable) must carry the YAML files, as for train/profiles."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    section = text.split("[tool.setuptools.package-data]", 1)[1].split("\n[", 1)[0]
    assert re.search(r'^"minegs\.visual\.profiles" = \["\*\.yaml"\]$', section, re.M)


@pytest.mark.parametrize("data_factor", [4, 2, 1])
@pytest.mark.parametrize("name", ["preview", "full"])
def test_build_command_reads_the_profile_and_the_data_factor_set_on_it(name, data_factor):
    """§5.3 6: argv and the expected cfg.yml both come from ``profile.data_factor``."""
    p = load_visual_profile(name)
    p.data_factor = data_factor
    cmd = GsplatBackend().build_command(
        Path("trainer_input"),
        Path("trainer"),
        p,
        trainer=Path("simple_trainer.py"),
        check_trainer=False,
    )
    argv = cmd.argv
    assert argv[:3] == ["python", "simple_trainer.py", "default"]
    for flag, value in (
        ("--data_factor", str(data_factor)),
        ("--max_steps", str(MAX_STEPS[name])),
        ("--data_dir", "trainer_input"),
    ):
        assert argv[argv.index(flag) + 1] == value
    assert {"--no-normalize_world_space", "--disable_viewer", "--save_ply"} <= set(argv)
    at = argv.index("--ply_steps")
    assert argv[at + 1 : at + 3] == ["7000", "30000"]
    assert not {"mcmc", "--packed", "--app_opt", "--use_bilateral_grid", "--antialiased"} & set(
        argv
    )
    assert cmd.expected_config["data_factor"] == data_factor
    assert cmd.expected_config["max_steps"] == MAX_STEPS[name]
    assert cmd.expected_config["strategy"] == "DefaultStrategy"
    assert cmd.expected_config["normalize_world_space"] is False


# ---------------------------------------------------------------- data factor per kind (#4)


def test_the_data_factor_table_is_the_contract_table():
    assert dict(DATA_FACTORS) == {"video360": (1,), "video": (4, 2), "image_set": (4, 2)}
    assert dict(DEFAULT_DATA_FACTOR) == {"video360": 1, "video": 4, "image_set": 4}
    assert set(DATA_FACTORS) == set(FrameSetKind.__args__)


@pytest.mark.parametrize(
    ("kind", "requested", "expected"),
    [
        ("video360", None, 1),
        ("video360", 1, 1),
        ("video", None, 4),
        ("video", 4, 4),
        ("video", 2, 2),
        ("image_set", None, 4),
        ("image_set", 4, 4),
        ("image_set", 2, 2),
    ],
)
def test_allowed_data_factors(kind, requested, expected):
    assert resolve_data_factor(kind, requested) == expected


@pytest.mark.parametrize(
    ("kind", "requested"),
    [
        ("video360", 2),
        ("video360", 4),
        ("video", 1),
        ("video", 3),
        ("video", 8),
        ("image_set", 1),
        ("image_set", 3),
        ("image_set", 0),
        ("image_set", -4),
    ],
)
def test_data_factors_outside_the_kinds_set_are_refused(kind, requested):
    with pytest.raises(ContractError) as ei:
        resolve_data_factor(kind, requested)
    msg = " ".join(str(ei.value).split())
    assert f"--data-factor {requested} is not allowed for kind {kind}" in msg
    allowed = ", ".join(str(v) for v in DATA_FACTORS[kind])
    assert f"(allowed: {allowed};" in msg
    assert "nothing was written" in msg


@pytest.mark.parametrize("requested", [True, False, 4.0, "4", 2.5])
def test_a_data_factor_that_is_not_an_integer_is_refused(requested):
    with pytest.raises(ContractError, match="must be an integer"):
        resolve_data_factor("video", requested)  # type: ignore[arg-type]


@pytest.mark.parametrize("kind", ["Video", "video_360", "images", ""])
def test_an_unknown_kind_is_refused(kind):
    with pytest.raises(ContractError, match="unknown kind"):
        resolve_data_factor(kind, None)


# ---------------------------------------------------------------- sources (§4.2 trainer.profile)


@pytest.mark.parametrize(
    ("name", "data_factor", "expected"),
    [
        (
            "preview",
            4,
            [
                "gsplat:examples/simple_trainer.py:1206-1212 (preset default)",
                "gsplat:examples/simple_trainer.py:82,84,88 (max_steps 7000: upstream's first eval, "
                "save and ply step)",
                "gsplat:docs/source/tests/eval.rst:7-20 (max_steps 7000: gsplat-7k)",
                "gsplat:examples/simple_trainer.py:57 (data_factor 4: upstream default)",
                "minegs/train/backends/gsplat.py:428 (normalize_world_space false: adapter rule, AD-4)",
                "gsplat:examples/simple_trainer.py:86,88 (save_ply true, ply_steps 7000 30000: "
                "upstream default steps)",
                "gsplat:examples/simple_trainer.py:61,77,99-101,118-119 (sh_degree, test_every, "
                "packed, steps_scaler: upstream defaults)",
            ],
        ),
        (
            "full",
            2,
            [
                "gsplat:examples/simple_trainer.py:1206-1212 (preset default)",
                "gsplat:examples/simple_trainer.py:80 (max_steps 30000: upstream default)",
                "gsplat:examples/benchmarks/basic.sh:1-12 (data_factor 2: upstream benchmark value)",
                "minegs/train/backends/gsplat.py:428 (normalize_world_space false: adapter rule, AD-4)",
                "gsplat:examples/simple_trainer.py:86,88 (save_ply true, ply_steps 7000 30000: "
                "upstream default steps)",
                "gsplat:examples/simple_trainer.py:61,77,99-101,118-119 (sh_degree, test_every, "
                "packed, steps_scaler: upstream defaults)",
            ],
        ),
    ],
)
def test_each_value_names_its_source(name, data_factor, expected):
    """§4.2 / §5.7: one source per value, the contract's locators, no number of minegs' own."""
    assert profile_sources(load_visual_profile(name), data_factor) == expected


def test_data_factor_one_is_the_po_decision():
    sources = profile_sources(load_visual_profile("full"), 1)
    assert "PO decision #4, docs/PHASE9_CONTRACT.md §5.7 (data_factor 1: no downscale)" in sources
    assert not any(":57 " in s or "basic.sh" in s for s in sources)


@pytest.mark.parametrize("name", ["preview", "full"])
@pytest.mark.parametrize("data_factor", [1, 2, 4])
def test_sources_fit_the_record_and_pass_the_wording_guard(name, data_factor):
    """``trainer.profile`` validates, and its minegs-authored strings carry no unit (§5.2)."""
    p = load_visual_profile(name)
    sources = profile_sources(p, data_factor)
    block = ProfileBlock(name=name, max_steps=p.max_steps, data_factor=data_factor, sources=sources)
    assert block.sources == sources
    assert len(set(sources)) == len(sources)
    assert visual_violations([*sources, p.description]) == []


def test_a_value_without_a_source_is_refused():
    p = load_visual_profile("preview")
    for bad_df in (3, 8, 4.0, True):
        with pytest.raises(ContractError, match="no recorded source"):
            profile_sources(p, bad_df)  # type: ignore[arg-type]
    edited = load_visual_profile("preview")
    edited.max_steps = 5000
    with pytest.raises(ContractError, match="max_steps 5000 has no recorded upstream source"):
        profile_sources(edited, 4)
    for change in (
        {"strategy": "mcmc"},
        {"packed": True},
        {"ply_steps": [7000]},
    ):
        edited = load_visual_profile("preview")
        edited.backend_args = {**edited.backend_args, **change}
        with pytest.raises(ContractError, match="sources are not recorded"):
            profile_sources(edited, 4)
    edited = load_visual_profile("full")
    edited.requests = {"antialiasing": True}
    with pytest.raises(ContractError, match="sources are not recorded"):
        profile_sources(edited, 4)
    other = load_profile("light")
    with pytest.raises(ContractError, match="not a visual profile"):
        profile_sources(other, 4)


def test_the_module_reads_its_yaml_through_package_resources():
    assert visual_profiles.__package__ == "minegs.visual.profiles"
    for name in VISUAL_PROFILES:
        assert (resources.files(visual_profiles.__package__) / f"{name}.yaml").is_file()


def test_a_profile_file_that_names_itself_otherwise_is_refused(tmp_path, monkeypatch):
    """``load_visual_profile(name)`` returns a profile called ``name``: a shipped file whose own
    ``name`` differs (an edit, a copy under the other name) is refused, not loaded as ``name``."""
    for name in VISUAL_PROFILES:
        text = (resources.files(visual_profiles.__package__) / f"{name}.yaml").read_text(
            encoding="utf-8"
        )
        (tmp_path / f"{name}.yaml").write_text(text, encoding="utf-8")
    fake = SimpleNamespace(files=lambda package: tmp_path, as_file=contextlib.nullcontext)
    monkeypatch.setattr(visual_profiles, "resources", fake)
    for name in VISUAL_PROFILES:  # control: the copies as shipped load through the fake
        assert load_visual_profile(name).name == name
    text = (tmp_path / "preview.yaml").read_text(encoding="utf-8")
    assert text.count("\nname: preview\n") == 1
    (tmp_path / "preview.yaml").write_text(
        text.replace("\nname: preview\n", "\nname: full\n"), encoding="utf-8"
    )
    with pytest.raises(ContractError, match="names itself 'full'"):
        load_visual_profile("preview")

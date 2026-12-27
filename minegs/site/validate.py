"""``minegs site validate SITE.yaml`` (docs/PHASE10_CONTRACT.md §7.1, §6.1, AD-25, P10-T121).

Reads site.yaml (:func:`minegs.site.load.load_site`) and the digest of every pin
(:func:`minegs.site.load.verify_pins`), then reports the normalised site: resolved paths,
``split_sha256``, ``tag_spec_sha256`` and a per-sensor binding summary in site.yaml order. It
writes nothing. Exit 0 valid; 2 SiteRecord refused (a ``ContractError``); 3 the split differs from
the one a pinned DatumRecord or MetricRegistrationRecord was made for (a ``ProtocolViolation``).

When ``datum.record`` is pinned, the DatumRecord must still be the datum of this site: its
``split_sha256`` (exit 3), its ``tag_spec_sha256``, its basis and the sha256 of every datum input it
binds (survey, centerline, reference cloud, E57 tags or picked CSV, E57 dataset) are compared with
site.yaml (exit 2). Nothing else of site.yaml binds it, so a new ``description`` or new sensor pins
keep it valid (§6.1 pin order, P10-T47).

When a K2 sensor pins its registration, the import, the picked CSV and the DatumRecord the
registration was made from must be the ones site.yaml pins (exit 2), and its split the split of
site.yaml (exit 3; :func:`check_pinned_k2`, §13.9 "P10-39").

Console lines are fixed templates (:data:`TEMPLATES`, each checked by the AD-25 guard) filled
with values minegs makes (numbers, codes, digests) and the user's paths and ids verbatim. The
site.yaml free text (``description``, ``exclude.reason``, ``frame_label``, ``tool``,
``operator``) is reported by presence and sha256 only, never by its words (AD-25, §11).
"""

from __future__ import annotations

from typing import Any

from minegs.core.errors import ContractError, ProtocolViolation
from minegs.site import ids
from minegs.site.guard import require_clean
from minegs.site.k2_records import SOURCE_PLY, K2ImportRef
from minegs.site.load import (
    LoadedSite,
    PickedPin,
    SiteRecord,
    VerifiedPin,
    load_site,
    verify_pins,
)

#: Every fixed console text of ``site validate``. A template is checked by the AD-25 guard each
#: time it is used (a hit is a bug: ``AssertionError``); its ``{}`` take verbatim values.
TEMPLATES: dict[str, str] = {
    "head": "site {} (read only; nothing is written)",
    "site_id": "site_id: {}",
    "free_none": "{}: none",
    "free_text": "{}: verbatim text, not shown (sha256 {})",
    "thresholds": "thresholds_id: {}",
    "tags": "tags: family {}, {} ids: {}",
    "side": "tags.side_m: {} m; side_m_by_id: {}",
    "split": "split.{}: {} ({} tags)",
    "split_sha": "split_sha256: {}",
    "tag_spec_sha": "tag_spec_sha256: {}",
    "datum": "datum: basis {}",
    "pin": "  {}: {} (sha256 {}, verified)",
    "not_pinned": "  {}: not pinned",
    "top_pin": "{}: {} (sha256 {}, verified)",
    "top_not_pinned": "{}: not pinned",
    "survey": (
        "  datum.survey: axis_order {}, coordinate_kind {}, combined_scale_factor {}, unit {}, "
        "sigma_m {}"
    ),
    "picked_in": "  datum.e57_tags.picked: picked_in_sha256 {}",
    "datum_record": (
        "  datum.record: datum_id {}; split_sha256, tag_spec_sha256, basis and datum inputs "
        "agree with site.yaml"
    ),
    "check_camera": "check_camera.same_device_as: {}",
    "sensors": "sensors, in site.yaml order: {}",
    "sensor": (
        "  {}. {}: kind {}, role {}, capture_time_min {}, repeat_of {}, excluded {}, geometry {}, "
        "view_model {}"
    ),
    "artifact": "     {}: {} (sha256 {}, verified)",
    "no_artifacts": "     no artifacts pinned",
    "k2_picked_in": "       tags.picked: picked_in_sha256 {}",
    "k2_registration": (
        "       k2_registration: k2reg_id {}; its split, import, picked CSV and datum agree with "
        "site.yaml"
    ),
    "combined": "combined, in site.yaml order: {}",
    "combined_row": (
        "  {}. {}: components {}, role {}, capture_time_min {}, excluded {}, geometry {}, "
        "view_model {}"
    ),
    "scanner_assisted": "scanner_assisted, in site.yaml order: {}",
    "scanner_assisted_row": (
        "  {}. {}: base {}, supervised_by {}, excluded {}, geometry {}, view_model {}"
    ),
    "valid": "site.yaml is valid: SiteRecord {}, every pin verified",
    "none": "none",
    "yes_reason": "yes (reason kept verbatim, not shown)",
    "no": "no",
}


def _line(key: str, *values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], f"site validate console template {key!r}")
    return template.format(*values)


def _word(key: str) -> str:
    return _line(key)


def _value(v: Any) -> str:
    return _word("none") if v is None else str(v)


def _free(what: str, text: str | None) -> str:
    if text is None:
        return _line("free_none", what)
    return _line("free_text", what, ids.sha256_hex(text.encode("utf-8")))


def _not_bound(verified: dict[str, VerifiedPin], who: str, where: str, recorded: str) -> list[str]:
    """Why the pin at *where* is not the input *recorded* in the record *who* (empty: it is)."""
    got = verified.get(where)
    if got is None:
        return [f"{who} binds {where} {recorded}, which site.yaml does not pin"]
    if got.pin.sha256 != recorded:
        return [f"{where}: site.yaml pins {got.pin.sha256}, {who} binds {recorded}"]
    return []


def check_pinned_datum(loaded: LoadedSite, verified: dict[str, VerifiedPin]) -> Any:
    """The pinned DatumRecord when it is still this site's datum; ``None`` when none is pinned.

    The split differing is a ``ProtocolViolation`` (exit 3, §7.1); every other disagreement is a
    ``ContractError`` naming each one (exit 2).
    """
    v = verified.get("datum.record")
    if v is None:
        return None
    rec = v.loaded.record
    site = loaded.site
    split_digest = site.split_sha256()
    if rec.split_sha256 != split_digest:
        raise ProtocolViolation(
            f"{loaded.path}: the split differs from the pinned DatumRecord {rec.datum_id} "
            f"(site.yaml split_sha256 {split_digest}, datum.json {rec.split_sha256}); a datum is "
            "bound to its split (docs/PHASE10_CONTRACT.md AD-13, §7.1). Run `minegs site "
            "datum-check` for this split and pin its record"
        )
    problems: list[str] = []
    if rec.tag_spec_sha256 != site.tag_spec_sha256():
        problems.append(
            f"tag_spec_sha256: site.yaml {site.tag_spec_sha256()}, datum.json "
            f"{rec.tag_spec_sha256} (tags.family, side_m or ids changed)"
        )
    if rec.basis != site.datum.basis:
        problems.append(f"basis: site.yaml {site.datum.basis}, datum.json {rec.basis}")
    declared = site.datum.survey
    if rec.survey is not None and declared is not None:
        # The survey declaration the datum was fitted under (a datum input; its id hashes it).
        k = (
            None
            if declared.combined_scale_factor is None
            else float(declared.combined_scale_factor)
        )
        for field, ours, theirs in (
            ("axis_order", declared.axis_order, rec.survey.axis_order),
            ("coordinate_kind", declared.coordinate_kind, rec.survey.coordinate_kind),
            ("combined_scale_factor", k, rec.survey.k),
        ):
            if ours != theirs:
                problems.append(
                    f"datum.survey.{field}: site.yaml {_value(ours)}, datum.json {_value(theirs)} "
                    "(the datum was fitted under the other declaration)"
                )

    def bound(where: str, recorded: str | None) -> None:
        if recorded is not None:
            problems.extend(_not_bound(verified, "the datum", where, recorded))

    bound("datum.survey", rec.survey.sha256 if rec.survey is not None else None)
    bound("datum.centerline", rec.centerline.sha256)
    bound("datum.reference_cloud", rec.reference_cloud.reference_json_sha256)
    bound("datum.e57_dataset", rec.tls_global_definition.manifest_sha256)
    if rec.e57_tags.origin == "triangulated":
        bound("datum.e57_tags", rec.e57_tags.tags_json_sha256)
    else:
        picked = rec.e57_tags.picked
        bound("datum.e57_tags.picked", picked.sha256)
        tags = site.datum.e57_tags
        if isinstance(tags, PickedPin) and tags.picked.picked_in_sha256 != picked.picked_in_sha256:
            problems.append(
                f"datum.e57_tags.picked.picked_in_sha256: site.yaml {tags.picked.picked_in_sha256}, "
                f"the datum binds {picked.picked_in_sha256}"
            )
    if problems:
        raise ContractError(
            f"{loaded.path}: the pinned DatumRecord {rec.datum_id} is not the datum of this "
            "site.yaml: " + "; ".join(problems)
        )
    return rec


def check_pinned_k2(loaded: LoadedSite, verified: dict[str, VerifiedPin]) -> None:
    """The pinned K2 sets still belong to this site.yaml and to each other.

    A registration made for another split is a ``ProtocolViolation`` (exit 3), as a datum is; every
    other disagreement is named in one ``ContractError`` (exit 2).
    """
    site = loaded.site
    split_digest = site.split_sha256()
    problems: list[str] = []
    for i, s in enumerate(site.sensors):
        at = f"sensors[{i}].artifacts"
        imported = verified.get(f"{at}.k2_import")
        if isinstance(s.artifacts.tags, PickedPin) and imported is not None:
            picked_in = s.artifacts.tags.picked.picked_in_sha256
            cloud = imported.loaded.record.member_shas()[SOURCE_PLY]
            if picked_in != cloud:
                problems.append(
                    f"{at}.tags.picked.picked_in_sha256: site.yaml {picked_in}, the {SOURCE_PLY} "
                    f"of the pinned import {cloud}"
                )
        registration = verified.get(f"{at}.k2_registration")
        if registration is None:
            continue
        rec = registration.loaded.record
        who = f"the registration {rec.k2reg_id}"
        if rec.split_sha256 != split_digest:
            raise ProtocolViolation(
                f"{loaded.path}: the split differs from the one {who} of sensor {s.sensor_id!r} "
                f"was made for (site.yaml split_sha256 {split_digest}, metric_registration.json "
                f"{rec.split_sha256}); a registration is bound to its split "
                "(docs/PHASE10_CONTRACT.md AD-13, §7.2). Run `minegs ingest k2 register` for this "
                "split and pin its record"
            )
        if rec.sensor_id != s.sensor_id:
            problems.append(
                f"{at}.k2_registration: site.yaml pins it at sensor {s.sensor_id}, {who} is of "
                f"sensor {rec.sensor_id}"
            )
        problems += _not_bound(verified, who, f"{at}.k2_import", rec.k2_import.record_sha256)
        problems += _not_bound(verified, who, f"{at}.tags.picked", rec.picked_sha256)
        problems += _not_bound(verified, who, "datum.record", rec.datum_record_sha256)
        if imported is not None:
            pinned = K2ImportRef.of(imported.loaded)
            problems += [
                f"{at}.k2_registration: k2_import.{name} is not what the pinned import says"
                for name in ("cloud_sha256", "files", "unit_evidence")
                if getattr(rec.k2_import, name) != getattr(pinned, name)
            ]
    if problems:
        raise ContractError(
            f"{loaded.path}: the pinned K2 artifacts do not belong together: " + "; ".join(problems)
        )


def _report(loaded: LoadedSite, verified: dict[str, VerifiedPin], datum: Any) -> list[str]:
    site: SiteRecord = loaded.site
    out = [
        _line("head", loaded.path),
        _line("site_id", site.site_id),
        _free("description", site.description),
        _line("thresholds", site.thresholds_id),
        _line("tags", site.tags.family, len(site.tags.ids), ",".join(site.tags.ids)),
        _line(
            "side",
            repr(float(site.tags.side_m)),
            ",".join(f"{t}={float(s)!r}" for t, s in site.tags.side_m_by_id.items())
            or _word("none"),
        ),
    ]
    for name, lst in site.split.as_dict().items():
        out.append(_line("split", name, ",".join(lst) or _word("none"), len(lst)))
    out += [
        _line("split_sha", site.split_sha256()),
        _line("tag_spec_sha", site.tag_spec_sha256()),
        _line("datum", site.datum.basis),
    ]
    for where in (
        "datum.e57_dataset",
        "datum.reference_cloud",
        "datum.e57_tags",
        "datum.survey",
        "datum.centerline",
        "datum.record",
    ):
        if where == "datum.e57_tags" and isinstance(site.datum.e57_tags, PickedPin):
            where = "datum.e57_tags.picked"
        v = verified.get(where)
        if v is None:
            out.append(_line("not_pinned", where))
            continue
        out.append(_line("pin", where, v.pin.path, v.pin.sha256))
        if where == "datum.survey" and site.datum.survey is not None:
            s = site.datum.survey
            out.append(
                _line(
                    "survey",
                    s.axis_order,
                    s.coordinate_kind,
                    _value(s.combined_scale_factor),
                    s.unit,
                    _value(s.sigma_m),
                )
            )
            out.append("  " + _free("datum.survey.frame_label", s.frame_label))
        if where == "datum.e57_tags.picked" and isinstance(site.datum.e57_tags, PickedPin):
            p = site.datum.e57_tags.picked
            out.append(_line("picked_in", p.picked_in_sha256))
            out.append("  " + _free("datum.e57_tags.picked.tool", p.tool))
            out.append("  " + _free("datum.e57_tags.picked.operator", p.operator))
        if where == "datum.record" and datum is not None:
            out.append(_line("datum_record", datum.datum_id))
    v = verified.get("distances")
    out.append(
        _line("top_pin", "distances", v.pin.path, v.pin.sha256)
        if v is not None
        else _line("top_not_pinned", "distances")
    )
    out.append(_line("check_camera", ",".join(site.check_camera.same_device_as) or _word("none")))
    out.append(_line("sensors", len(site.sensors)))
    for i, s in enumerate(site.sensors):
        out.append(
            _line(
                "sensor",
                i + 1,
                s.sensor_id,
                s.kind,
                s.role,
                _value(s.capture_time_min),
                _value(s.repeat_of),
                _word("yes_reason") if s.exclude is not None else _word("no"),
                s.geometry,
                s.view_model,
            )
        )
        out += _artifact_lines(f"sensors[{i}].artifacts", s.artifacts, verified)
    out.append(_line("combined", len(site.combined)))
    for i, c in enumerate(site.combined):
        out.append(
            _line(
                "combined_row",
                i + 1,
                c.combined_id,
                ",".join(c.components),
                c.role,
                _value(c.capture_time_min),
                _word("yes_reason") if c.exclude is not None else _word("no"),
                c.geometry,
                c.view_model,
            )
        )
        out += _artifact_lines(f"combined[{i}].artifacts", c.artifacts, verified)
    if site.schema_version != "1.0":
        out.append(_line("scanner_assisted", len(site.scanner_assisted)))
        for i, r in enumerate(site.scanner_assisted):
            out.append(
                _line(
                    "scanner_assisted_row",
                    i + 1,
                    r.row_id,
                    r.base,
                    r.supervised_by,
                    _word("yes_reason") if r.exclude is not None else _word("no"),
                    r.geometry,
                    r.view_model,
                )
            )
            out += _artifact_lines(f"scanner_assisted[{i}].artifacts", r.artifacts, verified)
    out.append(_line("valid", site.schema_version))
    return out


def _artifact_lines(prefix: str, artifacts: Any, verified: dict[str, VerifiedPin]) -> list[str]:
    lines = []
    for where, _kind, pin in artifacts.pins():
        v = verified[f"{prefix}.{where}"]
        lines.append(_line("artifact", where, v.pin.path, v.pin.sha256))
        if where == "tags.picked":
            lines.append(_line("k2_picked_in", pin.picked_in_sha256))
            lines.append("       " + _free("tags.picked.tool", pin.tool))
            lines.append("       " + _free("tags.picked.operator", pin.operator))
        if where == "k2_registration":
            lines.append(_line("k2_registration", v.loaded.record.k2reg_id))
    return lines or [_line("no_artifacts")]


def validate_site(path: str) -> list[str]:
    """The console report of a valid site.yaml; refusals raise (exit 2 or 3). Writes nothing.

    Every file validate reads is read by ``load_site`` (site.yaml) or ``verify_pins`` (each pin
    and the record it names), and both map a file that cannot be read to exit 2 (§7.2).
    """
    loaded = load_site(path)
    verified = {v.pin.where: v for v in verify_pins(loaded)}
    datum = check_pinned_datum(loaded, verified)
    check_pinned_k2(loaded, verified)
    return _report(loaded, verified, datum)


__all__ = ["TEMPLATES", "check_pinned_datum", "check_pinned_k2", "validate_site"]

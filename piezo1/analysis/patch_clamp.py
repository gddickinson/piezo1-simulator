"""A reader's own recording, beside this project's model and the literature.

Three numbers for one quantity, and the distance between them stated rather
than judged. The fit comes from :mod:`piezo1.analysis.patch_fit`, which
refuses a dataset too small or too flat to carry one. The model comes from the
analyses this project already runs on the entry on screen — the
drift-diffusion conductance and the two-state dome — called rather than
reimplemented. The published values come from the parameter registry, which is
the only place in this project a published number is allowed to live.

**What this module will not do is call it agreement.** A comparison needs an
error on both sides, and three of the four comparisons here cannot have one:

* the model's conductance is one deterministic run and carries no error at all
  — its own stated spread comes from two unmeasured inputs, and the analysis
  says so in its own words, which are quoted rather than paraphrased;
* the model's half-activation is a **tension** in mN/m while a reader's
  midpoint is a **pressure** in mmHg, and converting one to the other needs the
  patch radius, which this project does not hold — so they are not compared at
  all, and the reason is given instead of a conversion;
* no Boltzmann slope factor for PIEZO1 is held in this repository, so the
  fitted slope has nothing published to stand beside and is reported alone.

Where both sides do carry an error — a fitted slope conductance against Coste
et al. 2015's 29.1 +- 0.4 pS, a fitted midpoint against Ridone et al. 2020's
36.4 +- 3 mmHg — the difference is given with the combined standard error and
how many of them it is, and nothing stronger is claimed on four or five points.
"""

from __future__ import annotations

import json
from functools import lru_cache

import numpy as np

from ..parameters import PARAMETERS as _P
from .patch_fit import Fit, fit_boltzmann, fit_line

__all__ = ["fit_series", "model_block", "published_block", "comparison",
           "patch_summary", "drawable", "cited"]


@lru_cache(maxsize=1)
def _references() -> dict:
    """Citation key -> one formatted line.

    The Parameters dialog has its own copy of this, and it stays there: this
    layer must not import ``ui`` (``tests/test_architecture.py`` enforces the
    arrow), and a result window has to be able to name the paper a number came
    from without one.
    """
    from ..config import RESOURCE_DIR

    path = RESOURCE_DIR / "references.json"
    if not path.exists():                      # pragma: no cover - shipped
        return {}
    out = {}
    for entry in json.loads(path.read_text())["references"]:
        bits = [entry.get("authors", ""), entry.get("title", ""),
                entry.get("journal", ""), str(entry.get("year", ""))]
        line = " ".join(b for b in bits if b)
        if entry.get("pmid"):
            line += f" PMID {entry['pmid']}"
        out[entry["key"]] = line
    return out


def cited(key: str) -> str:
    """The reference a registry parameter cites, or its key if unresolved."""
    parameter = _P.parameters.get(key)
    citation = parameter.citation if parameter is not None else ""
    return _references().get(citation, citation or "no citation recorded")


def fit_series(series) -> Fit:
    """Run the fit the protocol calls for. Refusals come back as refusals."""
    if series.kind == "iv":
        return fit_line(series.x, series.y)
    return fit_boltzmann(series.x, series.y)


def model_block(structure, species: str = "human", kind: str = "iv") -> dict:
    """What this project's own model says, for the entry on screen.

    For an I-V that is the drift-diffusion conductance over the measured pore,
    which really is a property of these coordinates. For a Boltzmann it is the
    two-state dome's half-activation **tension**, which is not: it is
    ``dome.delta_g0 / dome.delta_area`` from the registry and would be the same
    number on any entry. The measured dome geometry beside it *is* this entry's,
    and saying which is which is the whole reason both are listed.
    """
    from .report import ANALYSES

    if kind == "iv":
        result = ANALYSES["permeation"](structure, species)
        out = {
            "route": "1-D drift-diffusion over this entry's measured pore "
                     "(Measure ▸ Ion permeation)",
            "conducting": bool(result.get("conducting")),
            "conductance_pS": result.get("conductance_pS"),
            "bottleneck_radius_A": result.get("bottleneck_radius_A"),
            "standard error": "none — one deterministic run, not a sample",
            "the analysis's own caveat": result.get("note", ""),
        }
        if not result.get("conducting"):
            out["why there is no conductance"] = result.get("blocked_by", "")
        return out

    from ..physics.dome import DomeModel

    dome = ANALYSES["dome"](structure, species)
    model = DomeModel()
    return {
        "route": "two-state dome, dG = dG0 - T*dA (Measure ▸ Measure dome)",
        "half_activation_tension_mNm": round(model.half_activation_mnm, 3),
        "from": f"dome.delta_g0 = {model.delta_g0:g} k_BT over "
                f"dome.delta_area = {model.delta_area:g} nm^2, both from the "
                f"registry — this number is NOT a function of the coordinates "
                f"on screen",
        "this entry's measured dome": {
            "radius_of_curvature_nm": dome.get("radius_of_curvature_nm"),
            "excess_area_nm2": dome.get("excess_area_nm2"),
            "n_transmembrane_resolved": dome.get("n_transmembrane_resolved"),
        },
        "standard error": "none — one deterministic evaluation",
    }


def published_block(kind: str = "iv") -> list[dict]:
    """The published values this repository holds for the fitted quantity."""
    if kind == "iv":
        return [{
            "quantity": "unitary conductance, divalents present",
            "value_pS": _P.value("patch.published_conductance_divalent_pS"),
            "error_pS": _P.value("patch.published_conductance_divalent_sem_pS"),
            "registry key": "patch.published_conductance_divalent_pS",
            "source": cited("patch.published_conductance_divalent_pS"),
        }, {
            "quantity": "unitary conductance, native endothelial",
            "value_pS": _P.value("kinetics.conductance_pS"),
            "error_pS": None,
            "registry key": "kinetics.conductance_pS",
            "source": cited("kinetics.conductance_pS"),
        }, {
            "quantity": "unitary conductance, reconstituted",
            "value_pS": _P.value("permeation.published_conductance"),
            "error_pS": None,
            "registry key": "permeation.published_conductance",
            "source": cited("permeation.published_conductance"),
        }]
    return [{
        "quantity": "half-activation pressure, cell-attached",
        "value_mmHg": _P.value("patch.published_p50_mmHg"),
        "error_mmHg": _P.value("patch.published_p50_sd_mmHg"),
        "registry key": "patch.published_p50_mmHg",
        "source": cited("patch.published_p50_mmHg"),
    }, {
        "quantity": "Boltzmann slope factor",
        "value_mmHg": None,
        "error_mmHg": None,
        "registry key": "",
        "source": "MISSING FROM THIS REPOSITORY: no PIEZO1 pressure-response "
                  "slope factor is registered here, so the fitted slope has "
                  "nothing published to stand beside and is reported alone",
    }]


def comparison(fit: Fit, name: str, unit: str, published: list[dict],
               model: dict) -> list[dict]:
    """The distance to each published value, and to the model when it can be.

    Every row says what was compared, or why nothing was. A row with a
    difference and no combined error would be read as agreement; a row with
    neither would be read as nothing at all.
    """
    rows: list[dict] = []
    if not fit or name not in fit.values:
        return [{"against": "anything", "outcome": fit.refusal or
                 f"{name} was not fitted, so there is nothing to compare"}]

    value = float(fit.values[name])
    error = fit.errors.get(name)
    value_key = f"value_{unit}"
    error_key = f"error_{unit}"

    for entry in published:
        their_value = entry.get(value_key)
        if their_value is None:
            rows.append({"against": entry["quantity"],
                         "outcome": entry["source"]})
            continue
        difference = value - float(their_value)
        their_error = entry.get(error_key)
        row = {"against": entry["quantity"],
               "published": f"{float(their_value):.4g} {unit}"
                            + (f" +- {float(their_error):.3g}"
                               if their_error is not None else ""),
               "your fit": fit.stated(name, unit),
               "difference": f"{difference:+.4g} {unit}"}
        if error is None or not np.isfinite(error) or their_error is None:
            row["outcome"] = (
                f"NOT COMPARED: "
                + ("your fit carries no standard error"
                   if error is None or not np.isfinite(error)
                   else f"no error is published with {float(their_value):.4g} "
                        f"{unit}")
                + ". A difference without an error on both sides cannot be "
                  "read as agreement or disagreement.")
        else:
            combined = float(np.hypot(error, float(their_error)))
            row["combined standard error"] = f"{combined:.3g} {unit}"
            row["outcome"] = (
                f"{abs(difference) / combined:.2f} combined standard errors "
                f"apart, on {fit.n_points} points. A two-standard-error band "
                f"on your fit alone spans {value - 2 * error:.4g} to "
                f"{value + 2 * error:.4g} {unit}.")
        rows.append(row)

    model_value = model.get("conductance_pS") if unit == "pS" else None
    if unit == "pS":
        if not model.get("conducting"):
            rows.append({"against": "this project's model on this entry",
                         "outcome": "NOT COMPARED: the model returns no "
                                    "conductance for this entry — "
                                    + str(model.get(
                                        "why there is no conductance", ""))})
        else:
            rows.append({
                "against": "this project's model on this entry",
                "published": f"{float(model_value):.4g} pS (model)",
                "your fit": fit.stated(name, unit),
                "difference": f"{value - float(model_value):+.4g} pS",
                "outcome": "NOT COMPARED: the model is one deterministic run "
                           "and carries no standard error. "
                           + str(model.get("the analysis's own caveat", ""))})
    else:
        rows.append({
            "against": "this project's model on this entry",
            "outcome": "NOT COMPARED: the model's half-activation is a "
                       "TENSION in mN/m and your midpoint is a PRESSURE in "
                       "mmHg. Converting one to the other needs the patch "
                       "radius (Laplace, T = P*r/2), which this project does "
                       "not hold as a registered parameter, so no conversion "
                       "is made here."})
    return rows


def patch_summary(series, structure=None, species: str = "human") -> dict:
    """The whole window: the data read, the fit, the model, the literature."""
    fit = fit_series(series)
    kind = series.kind
    name, unit = (("slope_conductance_pS", "pS") if kind == "iv"
                  else ("midpoint", "mmHg"))
    model = ({} if structure is None
             else model_block(structure, species, kind))
    published = published_block(kind)

    your_fit: dict = {"points used": fit.n_points}
    if fit:
        for key, value in fit.values.items():
            your_fit[key] = fit.stated(key, unit if key == name else "")
        if fit.r_squared is not None:
            your_fit["r_squared"] = round(fit.r_squared, 4)
        if fit.residual_sd is not None:
            your_fit["residual_sd"] = round(fit.residual_sd, 4)
    else:
        your_fit["error"] = fit.refusal

    return {
        "summary": _summary(series, fit, name, unit),
        "your data": {"file": series.path.name, "read as": series.summary(),
                      "x": f"{series.x_name} ({series.x_unit})",
                      "y": f"{series.y_name} ({series.y_unit})"},
        "your fit": your_fit,
        "this project's model": model or
            {"note": "no structure is loaded, so the model has nothing to "
                     "compute on"},
        "comparison": comparison(fit, name, unit, published, model),
        "published, held in this repository": published,
        "how far to trust it": (
            f"{fit.n_points} points. A standard error from a handful of points "
            f"is itself uncertain: the t distribution on "
            f"{max(fit.n_points - 2, 0)} residual degrees of freedom is much "
            f"wider than a normal, so a two-standard-error band understates "
            f"the interval. Read the parameter, its error and the point count "
            f"together or not at all."),
        "drawable": drawable(series, fit, name, unit, published, model),
    }


def _summary(series, fit: Fit, name: str, unit: str) -> str:
    what = ("slope conductance" if series.kind == "iv"
            else "half-activation pressure")
    if not fit:
        return (f"{series.path.name}: {series.n_points} points, and no "
                f"{what} was fitted — {fit.refusal}")
    return (f"{series.path.name}: {what} {fit.stated(name, unit)} from "
            f"{series.n_points} points, r^2 = "
            f"{'-' if fit.r_squared is None else format(fit.r_squared, '.4f')}")


def drawable(series, fit: Fit, name: str, unit: str, published: list[dict],
             model: dict) -> dict:
    """The same numbers again, as numbers, for the chart to draw.

    The blocks above are sentences — ``30.4 +- 0.121 pS (n = 8)`` — because
    that is how a fitted parameter should be read. A chart cannot read a
    sentence, and parsing one back into a number is how a picture ends up
    disagreeing with the table beside it, so the values it needs are carried
    here in machine form from the same :class:`Fit`. Nothing is recomputed.
    """
    out: dict = {
        "kind": series.kind,
        # "assumed", not "read": the fit takes mV and pA because a slope in pS
        # is only a conductance in those units, and the file's header says what
        # the column is, never what it is in.
        "x_label": f"{series.x_name} "
                   f"({'mV assumed' if series.kind == 'iv' else 'mmHg assumed'})",
        "y_label": ("pA assumed" if series.kind == "iv"
                    else "open probability"),
        "x": [float(v) for v in series.x],
        "y": [float(v) for v in series.y],
        "unit": unit,
    }
    if fit:
        out["fit"] = {key: float(value) for key, value in fit.values.items()
                      if np.isfinite(value)}
        out["fit_error"] = {key: float(value)
                            for key, value in fit.errors.items()
                            if value is not None and np.isfinite(value)}
    else:
        out["refusal"] = fit.refusal
    value_key, error_key = f"value_{unit}", f"error_{unit}"
    out["published"] = [
        {"label": entry["quantity"], "value": float(entry[value_key]),
         "error": (None if entry.get(error_key) is None
                   else float(entry[error_key]))}
        for entry in published if entry.get(value_key) is not None]
    if series.kind == "iv" and model.get("conducting"):
        out["model_pS"] = float(model["conductance_pS"])
    return out

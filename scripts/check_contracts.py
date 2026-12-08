#!/usr/bin/env python3
"""Contract checks for contracts/ (paper check; no application code).

Run from the repo root:
    python -I scripts/check_contracts.py            # checks ./contracts
    python -I scripts/check_contracts.py --root DIR # checks DIR/contracts (e.g. an exported older commit)

Needs: jsonschema, referencing, pyyaml, openapi-spec-validator, rfc3339-validator
(rfc3339-validator makes the `date-time` format assert; without it the counts below change,
so the script refuses to run).

Checks (exit 1 on any hard failure, 0 otherwise):
 1. every *.json / *.geojson / *.yaml under contracts/ parses
 2. the 4 schemas under contracts/schemas/ are valid against the JSON Schema 2020-12 metaschema
 3. every `examples` item in those schemas validates against the subschema that holds it,
    with `format` asserted (date, date-time). A failure is ALLOWED only when the failing value
    is a placeholder string such as "{YYYY-MM-DD}"; any other failure is a hard failure.
    Baseline on main da3e1ef: derived 4/28, history 2/5, incident 8/43, lake 1/1 (all placeholders).
 4. every $ref in contracts/openapi.yaml resolves; openapi-spec-validator passes
 5. presets: the Preset schema (schemas/derived.json#/$defs/Preset, the item of openapi PresetList)
    accepts its own example (each property's first example); every preset of contracts/presets.json
    has target_kind edge and, in its served form (build-only keys dropped, the build-resolved fields
    filled with the schema's examples), validates against Preset; negative test: the same Preset with
    target_kind "stop_area" is rejected.
"""
import argparse
import json
import pathlib
import re
import sys

import yaml
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate as oas_validate
from referencing import Registry, Resource

DRAFT = "https://json-schema.org/draft/2020-12/schema"
PLACEHOLDER = re.compile(r"\{[^{}]+\}")

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent))
args = ap.parse_args()
root = pathlib.Path(args.root)
C = root / "contracts"

FC = Draft202012Validator.FORMAT_CHECKER
missing = {"date", "date-time"} - set(FC.checkers)
if missing:
    sys.exit(f"format checkers missing: {sorted(missing)} (pip install rfc3339-validator); counts would not be comparable")

hard = []


def fail(msg):
    hard.append(msg)
    print("HARD FAIL:", msg)


# 1. parse
n_json = n_yaml = 0
for p in sorted(C.rglob("*")):
    try:
        if p.suffix in (".json", ".geojson"):
            json.loads(p.read_text("utf-8"))
            n_json += 1
        elif p.suffix in (".yaml", ".yml"):
            yaml.safe_load(p.read_text("utf-8"))
            n_yaml += 1
    except Exception as e:  # noqa: BLE001
        fail(f"parse {p.relative_to(root)}: {e}")
print(f"[1] parse: {n_json} JSON/GeoJSON and {n_yaml} YAML files")

# 2. metaschema
schemas = {}
for p in sorted((C / "schemas").glob("*.json")):
    s = json.loads(p.read_text("utf-8"))
    schemas[p.name] = s
    errs = list(Draft202012Validator(Draft202012Validator.META_SCHEMA).iter_errors(s))
    if errs:
        fail(f"metaschema {p.name}: {errs[0].message} at {list(errs[0].path)}")
print(f"[2] metaschema 2020-12: {len(schemas)} schemas checked ({', '.join(schemas)})")

registry = Registry()
for name, s in schemas.items():
    res = Resource.from_contents(s)
    registry = registry.with_resource(s.get("$id", name), res).with_resource(name, res)


# 3. examples
def walk(node, path, out):
    if isinstance(node, dict):
        if isinstance(node.get("examples"), list):
            out.append((path, node))
        for k, v in node.items():
            if k in ("examples", "enum", "const", "default"):
                continue
            walk(v, f"{path}/{k}", out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, f"{path}/{i}", out)


ex_counts = {}
for name, s in schemas.items():
    subs = []
    walk(s, "#", subs)
    total = failed = 0
    for path, sub in subs:
        body = {k: v for k, v in sub.items() if k != "examples"}
        v = Draft202012Validator(
            {**body, "$schema": DRAFT, "$defs": s.get("$defs", {}), "$id": s.get("$id", name)},
            registry=registry, format_checker=FC)
        for i, ex in enumerate(sub["examples"]):
            total += 1
            errs = list(v.iter_errors(ex))
            if not errs:
                continue
            failed += 1
            bad = [e for e in errs if not (isinstance(e.instance, str) and PLACEHOLDER.search(e.instance))]
            tag = "placeholder" if not bad else "REAL"
            print(f"    {name} {path} examples[{i}] ({tag}): {errs[0].message[:140]}")
            if bad:
                fail(f"example {name} {path}[{i}]: {bad[0].message[:200]}")
    ex_counts[name] = (failed, total)
print("[3] examples (failing/total): " + ", ".join(f"{k[:-5]} {f}/{t}" for k, (f, t) in ex_counts.items()))

# 4. openapi
oa = yaml.safe_load((C / "openapi.yaml").read_text("utf-8"))
refs = []


def collect(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "$ref" and isinstance(v, str):
                refs.append(v)
            else:
                collect(v)
    elif isinstance(node, list):
        for v in node:
            collect(v)


def pointer(doc, ptr):
    for part in [p for p in ptr.split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        doc = doc[int(part)] if isinstance(doc, list) else doc[part]
    return doc


collect(oa)
for r in refs:
    file, _, frag = r.partition("#")
    try:
        if file:
            tgt = (C / file).resolve()
            text = tgt.read_text("utf-8")
            doc = json.loads(text) if tgt.suffix == ".json" else yaml.safe_load(text)
        else:
            doc = oa
        pointer(doc, frag)
    except Exception as e:  # noqa: BLE001
        fail(f"openapi $ref {r}: {type(e).__name__} {e}")
print(f"[4] openapi $ref: {len(refs)} refs checked")
try:
    oas_validate(oa, base_uri=(C / "openapi.yaml").resolve().as_uri())
    print(f"[4] openapi-spec-validator: OK (openapi {oa.get('openapi')})")
except Exception as e:  # noqa: BLE001
    fail(f"openapi-spec-validator: {str(e)[:400]}")

# 5. presets
d = schemas["derived.json"]
pv = Draft202012Validator({"$schema": DRAFT, "$ref": d["$id"] + "#/$defs/Preset"}, registry=registry, format_checker=FC)
props = d["$defs"]["Preset"]["properties"]
example = {k: v["examples"][0] for k, v in props.items()}
errs = list(pv.iter_errors(example))
if errs:
    fail(f"Preset example rejected: {errs[0].message}")
else:
    print(f"[5] Preset example: OK {json.dumps(example, ensure_ascii=False)}")
pj = json.loads((C / "presets.json").read_text("utf-8"))
for pr in pj["presets"]:
    if pr.get("target_kind") != "edge":
        fail(f"presets.json {pr.get('id')}: target_kind {pr.get('target_kind')!r}, must be edge")
    served = {k: v for k, v in pr.items() if k in props}  # drops build-only keys (target_stop_names)
    if PLACEHOLDER.search(str(served.get("target", ""))):
        served["target"] = example["target"]  # resolved at build time from the timetable
    for k in ("trams_per_h", "lines_n"):
        served.setdefault(k, example[k])  # read from the segment graph at build time
    errs = list(pv.iter_errors(served))
    if errs:
        fail(f"presets.json {pr.get('id')} served form rejected: {errs[0].message}")
if pj.get("generate", {}).get("target_kind") != "edge":
    fail("presets.json generate.target_kind must be edge")
print(f"[5] presets.json: {len(pj['presets'])} named presets checked, generate.target_kind = {pj.get('generate', {}).get('target_kind')}")
neg = dict(example, target_kind="stop_area", target="area:U1019Z1P")
if list(pv.iter_errors(neg)):
    print("[5] negative test: a target_kind stop_area preset is rejected: OK")
else:
    fail("negative test: a target_kind stop_area preset was accepted")

print(f"\nHARD FAILURES: {len(hard)}")
sys.exit(1 if hard else 0)

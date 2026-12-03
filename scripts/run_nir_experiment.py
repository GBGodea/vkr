"""Run the frozen mutation comparison and the independent JBMC depth experiment."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import time

from verify_contracts import ROOT, proof_status, run_jbmc

FIXTURES = ROOT / "verification-experiment"
CORE = ROOT / "formal-verification-core/target/classes"
BANK = ROOT / "bank-application/target/classes"
SOURCE = ROOT / "bank-application/src/main/java/com/example/bank/domain/BankArithmetic.java"
MANUAL = ROOT / "bank-application/src/test/java/com/example/bank/verification/BankOperationVerificationHarness.java"
SEEDS = tuple(str(2026120300 + i) for i in range(10))
OPERATIONS = ("deposit", "withdraw", "transfer")
ENGINES = {"JUnit": "junit-jupiter", "jqwik": "jqwik"}
CAPS = (100, 10_000, 1_000_000, 100_000_000, 10**12)
DEPTHS = (1, 2, 4, 8, 16)
DEPTH_CAP = 10**4
RANGE_DEPTH = 3


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def process(command, where, timeout=60):
    started = time.perf_counter()
    try:
        result = subprocess.run(command, cwd=where, capture_output=True, timeout=timeout)
        output = result.stdout.decode("utf-8", errors="replace")
        output += result.stderr.decode("utf-8", errors="replace")
        return result.returncode, output, time.perf_counter() - started
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT", time.perf_counter() - started


def compile_java(files, output, dependencies):
    output.mkdir(parents=True, exist_ok=True)
    code, log, seconds = process([
        "javac", "-proc:none", "--release", "17", "-encoding", "UTF-8", "-g",
        "-cp", os.pathsep.join(map(str, dependencies)), "-d", str(output), *map(str, files),
    ], ROOT)
    if code != 0:
        raise RuntimeError(f"Compilation failed:\n{log}")
    return seconds


def write_template(name, destination, replacements):
    template = (FIXTURES / name).read_text(encoding="utf-8")
    for marker, value in replacements.items():
        template = template.replace(marker, str(value))
    destination.write_text(template, encoding="utf-8")
    return destination


def make_fixtures(out, jars, seeds):
    sources = out / "fixture-src"
    sources.mkdir(exist_ok=True)
    files = [FIXTURES / "NominalChecks.java", FIXTURES / "Witness.java"]
    for index, seed in enumerate(seeds):
        files.append(write_template("PropertyChecks.java.template", sources / f"PropertyChecks{index}.java",
                                    {"__RUN__": index, "__SEED__": seed}))
    classes = out / "fixture-classes"
    elapsed = compile_java(files, classes, [BANK, *jars])
    return classes, sources, elapsed


def make_variant(out, source, variant):
    directory = out / "variants" / variant["id"]
    directory.mkdir(parents=True, exist_ok=True)
    before, after = variant["from"], variant["to"]
    if source.count(before) != 1 or before == after:
        raise ValueError(f"{variant['id']}: expected exactly one matching source fragment")
    path = directory / "BankArithmetic.java"
    path.write_text(source.replace(before, after, 1), encoding="utf-8")
    classes = directory / "classes"
    seconds = compile_java([path], classes, [CORE])
    return classes, seconds


def check_witness(variant, classes, fixtures):
    arguments = [variant["operation"], *map(str, variant["example"])]
    original = process(["java", "-cp", os.pathsep.join(map(str, [fixtures, BANK])),
                        "experiment.Witness", *arguments], ROOT)
    mutated = process(["java", "-cp", os.pathsep.join(map(str, [fixtures, classes, BANK])),
                       "experiment.Witness", *arguments], ROOT)
    if original[0] != 0 or mutated[0] != 0 or original[1].strip() == "REJECTED" or original[1] == mutated[1]:
        raise RuntimeError(f"{variant['id']}: failed to demonstrate changed behavior: {original[1]} / {mutated[1]}")
    return {"inputs": variant["example"], "reference": original[1].strip(), "variant": mutated[1].strip()}


def junit_command(approach, method, index, classpath):
    test_class = "NominalChecks" if approach == "JUnit" else f"PropertyChecks{index}"
    selector = f"experiment.{test_class}#{method}"
    if approach == "jqwik":
        selector += "(long,long,long)" if method == "transfer" else "(long,long)"
    # Keep jqwik's saved counterexamples from influencing a measured run after warmup.
    return ["java", "-Dfile.encoding=UTF-8", "-Djqwik.database=", "-cp", classpath,
            "org.junit.platform.console.ConsoleLauncher",
            "execute", "--disable-banner", "--disable-ansi-colors", "--details=summary", "--fail-if-no-tests",
            "--include-engine", ENGINES[approach], "--select-method", selector]


def mutation_run(out, args, fixtures, jars, specs, seeds, cases):
    source = SOURCE.read_text(encoding="utf-8")
    for case in cases:
        name, operation = case["id"], case["operation"]
        variant_dir = out / "runs" / name
        variant_dir.mkdir(parents=True, exist_ok=True)
        if "from" in case:
            classes, compile_seconds = make_variant(out, source, case)
            witness = check_witness(case, classes, fixtures)
            write_json(variant_dir / "witness.json", dict(witness, compile_seconds=compile_seconds))
        else:
            classes = BANK
        junit_cp = os.pathsep.join(map(str, [fixtures, classes, BANK, *jars]))
        jbmc_cp = os.pathsep.join(map(str, [classes, BANK, CORE]))
        harness = specs[operation]
        for approach in ("JUnit", "jqwik", "JBMC"):
            repeats = len(seeds) if approach == "jqwik" else args.repeats
            for index in range(-1, repeats):
                if approach == "JBMC":
                    raw = variant_dir / f"JBMC-{index}"
                    raw.mkdir(exist_ok=True)
                    run = run_jbmc(args.jbmc, harness, "verify", jbmc_cp, 8, args.timeout, raw)
                    status = proof_status(run, harness)
                    status = {"PROVED_WITHIN_BOUNDS": "PASSED", "COUNTEREXAMPLE": "DETECTED"}.get(status, status)
                    if run.get("error") == "TIMEOUT":
                        status = "TIMEOUT"
                    seconds = run["seconds"]
                    write_json(raw / "summary.json", {k: v for k, v in run.items() if k != "properties"})
                else:
                    idx = max(index, 0)
                    command = junit_command(approach, operation, idx, junit_cp)
                    code, log, seconds = process(command, variant_dir, timeout=args.timeout)
                    (variant_dir / f"{approach}-{index}.txt").write_text(log, encoding="utf-8")
                    if code == 0 and "1 tests successful" in log:
                        status = "PASSED"
                    elif code == 1 and "1 tests failed" in log and "1 tests started" in log:
                        # Discovery/classloading errors do not count as detected mutations.
                        bad_setup = ("LinkageError", "ClassNotFoundException", "NoSuchMethodError",
                                     "NoClassDefFoundError", "Could not initialize class")
                        status = "INCONCLUSIVE" if any(item in log for item in bad_setup) else "DETECTED"
                    else:
                        status = "TIMEOUT" if code is None else "INCONCLUSIVE"
                if "from" not in case and status != "PASSED":
                    raise RuntimeError(f"Reference failed: {name} {approach} {index}: {status}; see {variant_dir}")
                yield {
                    "variant": name, "operation": operation, "approach": approach, "repeat": index + 1,
                    "seed": seeds[max(index, 0)] if approach == "jqwik" else "",
                    "warmup": int(index == -1), "status": status, "seconds": round(seconds, 6),
                }
        print("Completed " + name, flush=True)


def sequence_run(out, args, sources, classes):
    depth_points = [("length", depth, DEPTH_CAP) for depth in DEPTHS]
    range_points = [("range", RANGE_DEPTH, cap) for cap in CAPS]
    points = sorted({(depth, cap) for _, depth, cap in depth_points + range_points})
    files = [
        write_template("SequenceProbe.java.template", sources / f"SequenceProbeL{depth}C{cap}.java",
                       {"__NAME__": f"L{depth}C{cap}", "__CAP__": cap, "__LENGTH__": depth})
        for depth, cap in points
    ]
    compile_java(files, classes, [BANK, CORE])
    classpath = os.pathsep.join(map(str, [classes, BANK, CORE]))
    for depth, cap in points:
        harness = f"experiment.SequenceProbeL{depth}C{cap}"
        for index in range(-1, args.repeats):
            directory = out / "scaling-raw" / f"L{depth}C{cap}-{index}"
            directory.mkdir(parents=True, exist_ok=True)
            run = run_jbmc(args.jbmc, harness, "verify", classpath, depth + 1, args.sequence_timeout, directory)
            status = "TIMEOUT" if run.get("error") == "TIMEOUT" else proof_status(run, harness)
            write_json(directory / "summary.json", {k: v for k, v in run.items() if k != "properties"})
            for sweep, expected_depth, expected_cap in depth_points + range_points:
                if (depth, cap) == (expected_depth, expected_cap):
                    yield {"sweep": sweep, "length": depth, "domain_max": cap, "repeat": index + 1,
                           "warmup": int(index == -1), "status": status, "seconds": run["seconds"]}
        print(f"Completed sequences k={depth}, cap={cap}", flush=True)


def export(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        first = next(rows)
        writer = csv.DictWriter(stream, fieldnames=list(first))
        writer.writeheader()
        writer.writerow(first)
        for row in rows:
            writer.writerow(row)
            stream.flush()


def manual_code_lines(manifest):
    source = SOURCE.read_text(encoding="utf-8")
    annotations = [line for line in source.splitlines() if line.strip().startswith(
        ("@GenerateVerification", "@Verified", "@Precondition", "@Postcondition", "@Invariant", "@SymbolicRange"))]
    manual = MANUAL.read_text(encoding="utf-8")
    methods = []
    for name in ("Deposit", "Withdraw", "Transfer"):
        start = manual.index(f"    static void verify{name}(")
        end = manual.index("\n    }", start)
        methods.extend(manual[start:end + len("\n    }")].splitlines())
    generated = BANK.parent / "generated-sources/annotations"
    return {
        "manual_harnesses": sum(bool(line.strip()) and not line.lstrip().startswith("//") for line in methods),
        "manual_annotations": len(annotations),
        "generated_harnesses": sum(sum(bool(line.strip()) and not line.lstrip().startswith("//")
                                      for line in (generated / (item["harness"].replace(".", "/") + ".java"))
                                      .read_text(encoding="utf-8").splitlines()) for item in manifest),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=FIXTURES / "target/nir-experiment")
    parser.add_argument("--jbmc", default=os.environ.get("JBMC", "jbmc"))
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed-count", type=int, default=len(SEEDS))
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--sequence-timeout", type=float, default=10)
    parser.add_argument("--only", choices=["all", "mutations", "scaling"], default="all")
    args = parser.parse_args()
    args.out = args.out.resolve()
    if args.repeats < 1 or not 1 <= args.seed_count <= len(SEEDS) or min(args.timeout, args.sequence_timeout) <= 0:
        parser.error("requires positive repeats/timeouts and seed count in 1..10")
    args.out.mkdir(parents=True, exist_ok=True)
    jars = sorted(path for path in (FIXTURES / "target/dependency").glob("*.jar")
                  if path.name.startswith(("junit-platform-console-standalone-", "jqwik-api-", "jqwik-engine-")))
    if len(jars) != 3:
        parser.error("Run Maven copy-dependencies for verification-experiment/pom.xml")
    manifest = json.loads((BANK / "META-INF/formal-verification/manifest.json").read_text(encoding="utf-8"))
    specs = {item["method"].rsplit(".", 1)[-1]: item["harness"] for item in manifest}
    mutations = json.loads((FIXTURES / "mutations.json").read_text(encoding="utf-8"))
    if len(mutations) < 20 or len({case["id"] for case in mutations}) != len(mutations):
        raise ValueError("The catalogue must contain at least 20 unique variants.")
    seeds = SEEDS[:args.seed_count]
    classes, sources, compile_seconds = make_fixtures(args.out, jars, seeds)
    write_json(args.out / "metadata.json", {
        "date_utc": datetime.now(timezone.utc).isoformat(), "platform": platform.platform(),
        "logical_cpus": os.cpu_count(), "java": process(["java", "-version"], ROOT)[1].strip(),
        "jbmc": process([args.jbmc, "--version"], ROOT)[1].strip(),
        "dependencies": [jar.name for jar in jars], "repeats": args.repeats, "seeds": seeds,
        "tries_per_seed": 1000, "mutation_timeout": args.timeout, "sequence_timeout": args.sequence_timeout,
        "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
        "fixture_compile_seconds": round(compile_seconds, 6), "lines": manual_code_lines(manifest),
    })
    if args.only in {"all", "mutations"}:
        cases = [{"id": f"BASE-{op}", "operation": op} for op in OPERATIONS] + mutations
        export(args.out / "mutations.csv", mutation_run(args.out, args, classes, jars, specs, seeds, cases))
    if args.only in {"all", "scaling"}:
        export(args.out / "scaling.csv", sequence_run(args.out, args, sources, classes))


if __name__ == "__main__":
    main()

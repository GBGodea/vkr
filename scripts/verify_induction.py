"""Check the initial state and one arbitrary transition with JBMC."""
import argparse
import json
import os
from pathlib import Path
import re

from verify_contracts import ROOT, run_jbmc

HARNESS = "com.example.bank.verification.BankInductionChecks"
OBLIGATIONS = {
    "base": ["BASE_VALID_STATE", "BASE_EMPTY"],
    "step": ["STEP_NONNEGATIVE", "STEP_CLOSED_STATE", "TRANSFER_CONSERVATION", "BLOCKED_REQUEST_REJECTED"],
}
DEFAULT_CLASSPATH = os.pathsep.join(str(ROOT / module) for module in (
    "bank-application/target/test-classes", "bank-application/target/classes", "formal-verification-core/target/classes",
))


def visible_assignments(prop):
    values = {}
    for step in prop.get("trace", []):
        if step.get("stepType") != "assignment" or step.get("hidden") or step.get("internal"):
            continue
        name = step.get("lhs")
        value = step.get("value", {}).get("data")
        function = step.get("sourceLocation", {}).get("function")
        if name and value is not None and function == "java::" + HARNESS + ".step:()V":
            values[name] = value
    return values


def run_obligations(args):
    results = {}
    passed = True
    for entry, labels in OBLIGATIONS.items():
        run = run_jbmc(args.jbmc, HARNESS, entry, args.classpath, 8, args.timeout, args.output)
        properties = run.get("properties", [])
        numbered = {}
        for prop in properties:
            match = re.fullmatch(rf"java::{re.escape(HARNESS)}\.{entry}:\(\)V\.assertion\.(\d+)",
                                 prop.get("property", ""))
            if match:
                numbered[int(match.group(1))] = prop
        complete = set(numbered) == set(range(1, len(labels) + 1))
        clean = (complete and not any(p.get("status") != "SUCCESS" for p in properties)
                 and run.get("exit_code") == 0 and run.get("tool_status") == "success")
        passed &= clean
        verdict = {
            label: numbered.get(i, {}).get("status", "INCONCLUSIVE") if complete else "INCONCLUSIVE"
            for i, label in enumerate(labels, 1)
        }
        results[entry] = dict(run, verdict=verdict, accepted=clean)
    return passed, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jbmc", default=os.environ.get("JBMC", "jbmc"))
    parser.add_argument("--output", type=Path, default=ROOT / "bank-application/target/induction")
    parser.add_argument("--classpath", default=DEFAULT_CLASSPATH)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    passed, results = run_obligations(args)
    (args.output / "report.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    lines = ["# Индуктивная проверка банковской модели", "",
             "Два счёта одной валюты, последовательные операции, максимум 10¹² копеек на счёт.", "",
             "| Проверка | Требование | Статус JBMC |", "|---|---|---|"]
    for entry, run in results.items():
        lines.extend(f"| {entry} | {label} | {status} |" for label, status in run["verdict"].items())
    lines.extend(["", "Итог: " + ("базис и шаг подтверждены." if passed else "проверка не пройдена."), ""])
    for entry, run in results.items():
        if run.get("error"):
            lines.append(f"- {entry}: {run['error']}")
        for prop in run.get("properties", []):
            if prop.get("status") == "FAILURE":
                lines.extend([f"- {prop.get('property')}", "", "```json",
                              json.dumps(visible_assignments(prop), ensure_ascii=False, indent=2), "```", ""])
    (args.output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("Bank induction: " + ("PASSED" if passed else "FAILED") + " (" + str(args.output / "report.md") + ")")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

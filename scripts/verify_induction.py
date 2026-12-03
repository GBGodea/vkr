"""Check the initial state and one arbitrary transition with JBMC."""
import argparse
import json
import os
from pathlib import Path

from verify_contracts import ROOT, run_jbmc

HARNESS = "com.example.bank.verification.BankInductionChecks"
OBLIGATIONS = {
    "baseValid": ("Базис", "BASE_VALID_STATE"),
    "baseEmpty": ("Базис", "BASE_EMPTY"),
    "stepNonnegative": ("Шаг", "STEP_NONNEGATIVE"),
    "stepClosedState": ("Шаг", "STEP_CLOSED_STATE"),
    "transferConservation": ("Шаг", "TRANSFER_CONSERVATION"),
    "blockedRequestRejected": ("Шаг", "BLOCKED_REQUEST_REJECTED"),
}
INPUTS = {"firstBalance", "secondBalance", "firstStatus", "secondStatus", "operation", "fromFirst", "amount"}
DEFAULT_CLASSPATH = os.pathsep.join(str(ROOT / module) for module in (
    "bank-application/target/test-classes", "bank-application/target/classes", "formal-verification-core/target/classes",
))


def visible_inputs(prop):
    values = {}
    for step in prop.get("trace", []):
        if (step.get("stepType") != "assignment" or step.get("assignmentType") != "variable"
                or step.get("hidden") or step.get("internal")):
            continue
        name = step.get("lhs")
        value = step.get("value", {}).get("data")
        function = step.get("sourceLocation", {}).get("function", "")
        if name in INPUTS and value is not None and function.startswith("java::" + HARNESS + ".arbitraryTransition:"):
            values[name] = value
    return values


def run_obligations(args):
    results = {}
    for entry, (phase, label) in OBLIGATIONS.items():
        run = run_jbmc(args.jbmc, HARNESS, entry, args.classpath, 8, args.timeout, args.output)
        properties = run.get("properties", [])
        marker = f"java::{HARNESS}.{entry}:()V.assertion.1"
        prop = next((p for p in properties if p.get("property") == marker), {})
        clean = (prop.get("status") == "SUCCESS" and all(p.get("status") == "SUCCESS" for p in properties)
                 and run.get("exit_code") == 0 and run.get("tool_status") == "success")
        violation = (prop.get("status") == "FAILURE" and run.get("exit_code") == 10
                     and run.get("tool_status") == "failure")
        verdict = "SUCCESS" if clean else "FAILURE" if violation else "INCONCLUSIVE"
        results[entry] = dict(run, phase=phase, requirement=label, verdict=verdict)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jbmc", default=os.environ.get("JBMC", "jbmc"))
    parser.add_argument("--output", type=Path, default=ROOT / "bank-application/target/induction")
    parser.add_argument("--classpath", default=DEFAULT_CLASSPATH)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = run_obligations(args)
    passed = all(run["verdict"] == "SUCCESS" for run in results.values())
    (args.output / "report.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    lines = ["# Индуктивная проверка банковской модели", "",
             "Два счёта одной валюты, последовательные операции, максимум 10¹² копеек на счёт.", "",
             "| Проверка | Требование | Статус JBMC |", "|---|---|---|"]
    lines.extend(f"| {run['phase']} | {run['requirement']} | {run['verdict']} |" for run in results.values())
    lines.extend(["", "Итог: " + ("базис и шаг подтверждены." if passed else "проверка не пройдена."), ""])
    if not passed:
        lines.extend(["Коды операций: 0 — открытие, 1 — пополнение, 2 — списание, 3 — перевод, 4 — блокировка.",
                      "Статусы счетов: 0 — пустой слот, 1 — активен, 2 — заблокирован.", ""])
    for run in results.values():
        label = run["requirement"]
        if run.get("error"):
            lines.extend([f"- {label}: {run['error']}", ""])
        for prop in run.get("properties", []):
            if prop.get("status") == "FAILURE":
                lines.extend([f"- {label} — {prop.get('property')}", "", "```json",
                              json.dumps(visible_inputs(prop), ensure_ascii=False, indent=2), "```", ""])
    (args.output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("Bank induction: " + ("PASSED" if passed else "FAILED") + " (" + str(args.output / "report.md") + ")")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

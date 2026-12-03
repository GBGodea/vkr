"""Create figures and a summary from completed measurement CSVs."""
import argparse
from collections import defaultdict, Counter
import csv
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("JUnit", "jqwik", "JBMC")
COLORS = ("#31548a", "#238778", "#ad5034")


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return [row for row in csv.DictReader(stream) if row["warmup"] == "0"]


def save(fig, target, name):
    fig.tight_layout()
    fig.savefig(target / (name + ".png"), dpi=180)
    plt.close(fig)


def mutation_figures(data, output, expected_count, metadata):
    grouped = defaultdict(list)
    for row in data:
        if not row["variant"].startswith("BASE-"):
            grouped[row["approach"], row["variant"]].append(row)
    variants = {variant for _, variant in grouped}
    if len(variants) != expected_count:
        raise ValueError(f"Expected {expected_count} variants, found {len(variants)}.")
    totals, failures, times, tool_times = [], [], [], []
    for tool in TOOLS:
        per_variant = [grouped[tool, variant] for variant in sorted(variants)]
        expected_runs = len(metadata["seeds"]) if tool == "jqwik" else metadata["repeats"]
        if any(len(group) != expected_runs for group in per_variant):
            raise ValueError("Incomplete samples for " + tool)
        statuses = Counter(r["status"] for group in per_variant for r in group)
        hits = [[float(r["seconds"]) for r in group if r["status"] == "DETECTED"] for group in per_variant]
        totals.append(sum(bool(series) for series in hits))
        failures.append(statuses["INCONCLUSIVE"] + statuses["TIMEOUT"])
        times.append([median(series) for series in hits if series])
        tool_times.append(median(median(float(r["seconds"]) for r in group) for group in per_variant))

    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(TOOLS, totals, color=COLORS)
    ax.bar_label(bars, labels=[f"{value}/{expected_count}" for value in totals], padding=3)
    ax.set(title="Обнаружение ошибок в расчётных методах", ylabel="Количество вариантов",
           ylim=(0, expected_count + 3))
    save(fig, output, "detected-mutations")

    fig, ax = plt.subplots(figsize=(7, 4))
    groups = [(i, values) for i, values in enumerate(times, 1) if values]
    if groups:
        ax.boxplot([values for _, values in groups], positions=[i for i, _ in groups], patch_artist=True,
                   boxprops={"facecolor": "#c7dae7"}, medianprops={"color": "#8f390d", "linewidth": 2})
    ax.set_xticks(range(1, len(TOOLS) + 1), TOOLS)
    ax.set(title="Время до вердикта, обнаружившего ошибку", ylabel="Секунды",
           xlabel="Одна точка выборки на вариант, медиана успешных обнаружений")
    save(fig, output, "detection-time")
    return totals, failures, times, tool_times


def scaling_figure(data, metadata, output, sweep, key, xlabel, filename):
    grouped = defaultdict(list)
    for row in data:
        if row["sweep"] == sweep:
            grouped[int(row[key])].append(row)
    if len(grouped) != 5 or any(len(value) != metadata["repeats"] for value in grouped.values()):
        raise ValueError("Incomplete JBMC scaling data for " + sweep)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    means, details = [], []
    for x, group in sorted(grouped.items()):
        complete = [float(row["seconds"]) for row in group if row["status"] == "PROVED_WITHIN_BOUNDS"]
        statuses = Counter(row["status"] for row in group)
        value = median(complete) if complete else float("nan")
        means.append((x, value))
        if statuses["TIMEOUT"]:
            ax.scatter(x, metadata["sequence_timeout"], marker="x", s=65, color=COLORS[2],
                       label="Таймаут" if "Таймаут" not in ax.get_legend_handles_labels()[1] else None)
        details.append((x, value, statuses["PROVED_WITHIN_BOUNDS"], statuses["TIMEOUT"],
                        len(group) - statuses["PROVED_WITHIN_BOUNDS"] - statuses["TIMEOUT"]))
    ax.plot(*zip(*means), marker="o", color=COLORS[0], label="Медиана завершённых проверок")
    if sweep == "range":
        ax.set_xscale("log")
    else:
        ax.set_xticks(sorted(grouped))
    ax.set(title="Время проверки последовательности операций в JBMC", xlabel=xlabel, ylabel="Секунды")
    ax.legend()
    save(fig, output, filename)
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "verification-experiment/target/nir-experiment")
    args = parser.parse_args()
    output = args.out / "figures"
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((args.out / "metadata.json").read_text(encoding="utf-8"))
    variants = json.loads((ROOT / "verification-experiment/mutations.json").read_text(encoding="utf-8"))
    totals, failures, times, tool_times = mutation_figures(
        rows(args.out / "mutations.csv"), output, len(variants), metadata)
    scaling = rows(args.out / "scaling.csv")
    length = scaling_figure(scaling, metadata, output, "length", "length",
                            "Число операций при максимуме 10 000 копеек", "jbmc-sequence-length")
    ranges = scaling_figure(scaling, metadata, output, "range", "domain_max",
                            "Максимальный баланс при четырёх операциях, коп.", "jbmc-domain-range")
    date = metadata["date_utc"].removesuffix("+00:00") + " UTC"
    report = ["# Результаты эксперимента НИР", "", f"Запуск: {date}. Платформа: {metadata['platform']}.",
              f"JBMC {metadata['jbmc']}. JUnit и jqwik: {', '.join(metadata['dependencies'])}.", "",
              f"Измеряемых повторов JUnit и JBMC: {metadata['repeats']}. "
              f"Для jqwik: {len(metadata['seeds'])} фиксированных начальных значений, до 1000 примеров на свойство.",
              "", "| Метод | Обнаружено | Ошибок запуска / таймаутов | Медиана времени обнаружения, с | Медиана прогона, с |",
              "|---|---:|---:|---:|---:|"]
    for tool, total, failures_count, sample, full_time in zip(TOOLS, totals, failures, times, tool_times):
        detect_time = f"{median(sample):.3f}" if sample else "—"
        report.append(f"| {tool} | {total}/{len(variants)} | {failures_count} | {detect_time} | {full_time:.3f} |")
    report.extend(["", "Вариант считается обнаруженным, если зафиксирован хотя бы один воспроизводимый вердикт "
                   "о нарушении. Время измеряется от запуска внешнего процесса до его завершения и включает "
                   "запуск инструмента. Компиляция измеряется отдельно. Медианы сначала считаются по вариантам, "
                   "затем по методу. Время обнаружения рассчитано только по прогонам, завершившимся обнаружением. "
                   "Разный набор обнаруженных вариантов влияет на сопоставимость этих времён. Прогрев исключён.",
                   "", "## Масштабирование", ""])
    for heading, data in [("Длина при фиксированном диапазоне", length), ("Диапазон при длине 4", ranges)]:
        report.extend([f"### {heading}", "", "| Значение | Медиана, с | Успех | Таймаут | Другой статус |",
                       "|---:|---:|---:|---:|---:|"])
        for x, value, success, timeout, other in data:
            elapsed = f"{value:.3f}" if success else "—"
            report.append(f"| {x} | {elapsed} | {success} | {timeout} | {other} |")
        report.append("")
    counts = metadata["lines"]
    report += ["## Объём ручного кода", "",
               f"Три ручных метода проверки: **{counts['manual_harnesses']}** строк. "
               f"Ручные аннотации для трёх новых проверок: **{counts['manual_annotations']}** строк. "
               f"Сгенерированные классы: **{counts['generated_harnesses']}** строк.", "",
               "Учтены непустые строки без строковых комментариев. Размер генератора и кода бизнес-логики "
               "в эти числа не включён. Это оценка количества кода на три операции в данном проекте.", "",
               "Графики: [обнаружение](detected-mutations.png), [время обнаружения](detection-time.png), "
               "[масштабирование по длине](jbmc-sequence-length.png), [масштабирование по диапазону](jbmc-domain-range.png).", ""]
    (output / "summary.md").write_text("\n".join(report), encoding="utf-8")


if __name__ == "__main__":
    main()

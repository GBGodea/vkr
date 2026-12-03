# Проверка контрактов — этап 3 НИР

Время UTC: 2026-10-13T09:10:04.255081+00:00
JBMC: 6.9.0 (cbmc-6.9.0)

Проверяются методы арифметического ядра, используемого приложением. Результаты относятся к указанным границам входных данных; Spring, БД и транзакции здесь не моделируются.

| Метод | Допустимые входы | Проверка свойств | Время, с |
|---|---|---|---:|
| DEMO-BROKEN-WITHDRAW | SATISFIABLE | COUNTEREXAMPLE | 0.109 |
| DEMO-CONTRADICTORY-PRECONDITIONS | NO_ADMISSIBLE_INPUTS | NO_ADMISSIBLE_INPUTS | 0.042 |
| DEMO-PRECONDITION-OUTSIDE-BOUNDS | NO_ADMISSIBLE_INPUTS | NO_ADMISSIBLE_INPUTS | 0.038 |

## Границы и спецификации

### DEMO-BROKEN-WITHDRAW

Исходный метод: `examples.Stage3Examples.brokenWithdraw`.

Границы: balance ∈ [0, 1000]; amount ∈ [0, 1000].

Предусловия: `balance >= amount && amount > 0`.

Постусловия и инварианты результата: `result == old(balance) - amount`; `result >= 0`.

Контрпример (присваивания из трассы):

```json
{
  "balance": "5L",
  "amount": "5L",
  "__fv_old0": "5L",
  "result": "10L"
}
```

### DEMO-CONTRADICTORY-PRECONDITIONS

Исходный метод: `examples.Stage3Examples.impossible`.

Границы: amount ∈ [0, 1000].

Предусловия: `amount > 100 && amount < 50`.

Постусловия и инварианты результата: `result == amount`.

### DEMO-PRECONDITION-OUTSIDE-BOUNDS

Исходный метод: `examples.Stage3Examples.outsideBounds`.

Границы: amount ∈ [0, 1000].

Предусловия: `amount > 1000`.

Постусловия и инварианты результата: `result == amount`.

## Значение статусов

- SATISFIABLE: найдено хотя бы одно допустимое сочетание входов.
- NO_ADMISSIBLE_INPUTS: в заданных границах нет входов, удовлетворяющих предусловиям. Корректность метода не подтверждается.
- PROVED_WITHIN_BOUNDS: утверждения и служебные проверки JBMC выполнены в заданных границах.
- COUNTEREXAMPLE: найдены входные данные, нарушающие свойство или безопасность выполнения.
- INCONCLUSIVE: ошибка инструмента, таймаут, незавершённое разворачивание циклов или неполный результат.

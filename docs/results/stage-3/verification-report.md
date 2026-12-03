# Проверка контрактов — этап 3 НИР

Время UTC: 2026-10-13T09:10:00.632275+00:00
JBMC: 6.9.0 (cbmc-6.9.0)

Проверяются методы арифметического ядра, используемого приложением. Результаты относятся к указанным границам входных данных; Spring, БД и транзакции здесь не моделируются.

| Метод | Допустимые входы | Проверка свойств | Время, с |
|---|---|---|---:|
| BANK-DEPOSIT-CENTS | SATISFIABLE | PROVED_WITHIN_BOUNDS | 0.105 |
| BANK-TRANSFER-CENTS | SATISFIABLE | PROVED_WITHIN_BOUNDS | 0.751 |
| BANK-WITHDRAW-CENTS | SATISFIABLE | PROVED_WITHIN_BOUNDS | 0.133 |

## Границы и спецификации

### BANK-DEPOSIT-CENTS

Исходный метод: `com.example.bank.domain.BankArithmetic.deposit`.

Границы: balance ∈ [0, 1000000000000]; amount ∈ [0, 1000000000000].

Предусловия: `balance >= 0 && amount > 0`; `balance <= Long.MAX_VALUE - amount`.

Постусловия и инварианты результата: `result == old(balance) + amount`; `result >= 0`.

### BANK-TRANSFER-CENTS

Исходный метод: `com.example.bank.domain.BankArithmetic.transfer`.

Границы: source ∈ [0, 1000000000000]; target ∈ [0, 1000000000000]; amount ∈ [0, 1000000000000].

Предусловия: `source >= 0 && target >= 0 && amount > 0 && amount <= source`; `target <= Long.MAX_VALUE - amount`; `source <= Long.MAX_VALUE - target`.

Постусловия и инварианты результата: `result != null && result.length == 2`; `result[0] == old(source) - amount`; `result[1] == old(target) + amount`; `result[0] + result[1] == old(source + target)`; `result[0] >= 0 && result[1] >= 0`.

### BANK-WITHDRAW-CENTS

Исходный метод: `com.example.bank.domain.BankArithmetic.withdraw`.

Границы: balance ∈ [0, 1000000000000]; amount ∈ [0, 1000000000000].

Предусловия: `balance >= 0 && amount > 0 && amount <= balance`.

Постусловия и инварианты результата: `result == old(balance) - amount`; `result >= 0`.

## Сопоставление с ручными проверками прошлого семестра

| Проверка | Результат | Время, с |
|---|---|---:|
| verifyDeposit | PROVED_WITHIN_BOUNDS | 0.501 |
| verifyWithdraw | PROVED_WITHIN_BOUNDS | 0.570 |
| verifyTransfer | PROVED_WITHIN_BOUNDS | 5.526 |

Это контрольное сопоставление трёх операций. Один прогон не оценивает эффективность методов и не заменяет эксперимент этапа 5.

## Значение статусов

- SATISFIABLE: найдено хотя бы одно допустимое сочетание входов.
- NO_ADMISSIBLE_INPUTS: в заданных границах нет входов, удовлетворяющих предусловиям. Корректность метода не подтверждается.
- PROVED_WITHIN_BOUNDS: утверждения и служебные проверки JBMC выполнены в заданных границах.
- COUNTEREXAMPLE: найдены входные данные, нарушающие свойство или безопасность выполнения.
- INCONCLUSIVE: ошибка инструмента, таймаут, незавершённое разворачивание циклов или неполный результат.

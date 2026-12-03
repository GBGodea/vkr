# Этап 3. Вывод JBMC с результатами проверки

Результат этапа: вердикты проверки пополнения, списания и перевода и выдержки из сохранённого вывода JBMC. Это результаты фактически выполненного запуска от 13.10.2026; при подготовке данного файла новый запуск не выполнялся.

## Условия проверки

- JBMC: `6.9.0 (cbmc-6.9.0)`.
- Java: JDK 21.0.8.
- Числовые входы: от 0 до 1 000 000 000 000 копеек, дополнительно ограниченные предусловиями методов.
- Предел разворачивания: `--unwind 8`, включён контроль достаточности разворачивания `--unwinding-assertions`.
- Цель анализа: методы арифметического ядра `BankArithmetic`, используемого приложением.
- SHA-256 исходного `BankArithmetic.java`: `8142295d7e6f2afe9fff66084480343f1841772f18e7ffa6894f406c69b0fb34`. При подготовке документа контрольная сумма текущего файла совпала с сохранённой.

## Сводные результаты

| Операция | Допустимые входы | Итоговый вердикт | Время, с |
|---|---|---|---:|
| Пополнение | SATISFIABLE | PROVED_WITHIN_BOUNDS | 0.105 |
| Списание | SATISFIABLE | PROVED_WITHIN_BOUNDS | 0.133 |
| Перевод | SATISFIABLE | PROVED_WITHIN_BOUNDS | 0.751 |

Обозначения `SATISFIABLE` и `PROVED_WITHIN_BOUNDS` формирует наш сценарий обработки результатов. `SATISFIABLE` означает наличие допустимого входа; `PROVED_WITHIN_BOUNDS` — успешную проверку свойств и служебных проверок JBMC в заданной модели.

Время включает проверку существования допустимых входов и основную проверку метода. Это один сохранённый прогон, а не экспериментальная оценка эффективности.

## Выдержки из журнала запусков

Ниже дословно перенесены строки сохранённого журнала: команда, код завершения, общий статус и результаты пользовательских утверждений. Строки служебных проверок для краткости не показаны. Полный журнал и исходные JSON-файлы сохранены отдельно.

### 1. Пополнение

Проверяются увеличение баланса ровно на сумму пополнения и неотрицательность результата.

```text
BANK-DEPOSIT-CENTS proof_run exit=0 status=success
command: jbmc com.example.bank.domain.BankArithmetic_deposit_long_long_Verification --classpath bank-application/target/classes;formal-verification-core/target/classes --function com.example.bank.domain.BankArithmetic_deposit_long_long_Verification.verify --unwind 8 --unwinding-assertions --json-ui --trace
java::com.example.bank.domain.BankArithmetic_deposit_long_long_Verification.verify:()V.assertion.1 SUCCESS
java::com.example.bank.domain.BankArithmetic_deposit_long_long_Verification.verify:()V.assertion.2 SUCCESS
```

Итоговый объект из исходного JSON-вывода JBMC:

```json
{
  "cProverStatus": "success"
}
```

### 2. Списание

Проверяются уменьшение баланса ровно на сумму списания и неотрицательность результата.

```text
BANK-WITHDRAW-CENTS proof_run exit=0 status=success
command: jbmc com.example.bank.domain.BankArithmetic_withdraw_long_long_Verification --classpath bank-application/target/classes;formal-verification-core/target/classes --function com.example.bank.domain.BankArithmetic_withdraw_long_long_Verification.verify --unwind 8 --unwinding-assertions --json-ui --trace
java::com.example.bank.domain.BankArithmetic_withdraw_long_long_Verification.verify:()V.assertion.1 SUCCESS
java::com.example.bank.domain.BankArithmetic_withdraw_long_long_Verification.verify:()V.assertion.2 SUCCESS
```

Итоговый объект из исходного JSON-вывода JBMC:

```json
{
  "cProverStatus": "success"
}
```

### 3. Перевод

Проверяются наличие массива из двух балансов, правильное списание и зачисление, сохранение общей суммы и неотрицательность обоих балансов.

```text
BANK-TRANSFER-CENTS proof_run exit=0 status=success
command: jbmc com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification --classpath bank-application/target/classes;formal-verification-core/target/classes --function com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification.verify --unwind 8 --unwinding-assertions --json-ui --trace
java::com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification.verify:()V.assertion.1 SUCCESS
java::com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification.verify:()V.assertion.2 SUCCESS
java::com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification.verify:()V.assertion.3 SUCCESS
java::com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification.verify:()V.assertion.4 SUCCESS
java::com.example.bank.domain.BankArithmetic_transfer_long_long_long_Verification.verify:()V.assertion.5 SUCCESS
```

Итоговый объект из исходного JSON-вывода JBMC:

```json
{
  "cProverStatus": "success"
}
```

## Почему в проверке предусловий есть FAILURE

Отдельный метод `preconditions()` заканчивается намеренным `assert false`. Для каждой из трёх исправных операций JBMC нашёл путь к этому утверждению: существует вход, удовлетворяющий диапазонам и предусловиям. Поэтому ожидаемые `FAILURE` и код завершения 10 именно в этой проверке означают подтверждение допустимости входов. Основные проверки `verify()` завершились с кодом 0 и статусом `success`.

Если допустимых входов нет, сценарий выдаёт `NO_ADMISSIBLE_INPUTS` и не объявляет метод корректным. Ошибка инструмента, таймаут или недостаточное разворачивание учитываются отдельно как незавершённая проверка.

## Область вывода

Заданные свойства пополнения, списания и перевода подтверждены в рассмотренной модели. Результат относится к арифметическому ядру, а не ко всему Spring-приложению: преобразование `BigDecimal`, проверки блокировок и валют, сохранение данных, транзакции и последовательности операций в это доказательство не включены.

## Исходные материалы

- [Полный сохранённый журнал команд, кодов завершения и результатов](results/stage-3/jbmc-results.txt).
- [Исходные JSON-файлы вывода JBMC](results/stage-3/raw/).
- [Сводка с версиями, вердиктами, временем и контрольными суммами](results/stage-3/verification-summary.json).
- [Отчёт о специально внесённой ошибке и пустой области входов](results/stage-3/negative-examples-report.md).
- [Полные сгенерированные проверки трёх операций](stage-3-generated-checks.md).

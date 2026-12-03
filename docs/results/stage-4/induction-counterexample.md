# Индуктивная проверка банковской модели

Два счёта одной валюты, последовательные операции, максимум 10¹² копеек на счёт.

| Проверка | Требование | Статус JBMC |
|---|---|---|
| Базис | BASE_VALID_STATE | SUCCESS |
| Базис | BASE_EMPTY | SUCCESS |
| Шаг | STEP_NONNEGATIVE | FAILURE |
| Шаг | STEP_CLOSED_STATE | FAILURE |
| Шаг | TRANSFER_CONSERVATION | FAILURE |
| Шаг | BLOCKED_REQUEST_REJECTED | SUCCESS |

Итог: проверка не пройдена.

Коды операций: 0 — открытие, 1 — пополнение, 2 — списание, 3 — перевод, 4 — блокировка.
Статусы счетов: 0 — пустой слот, 1 — активен, 2 — заблокирован.

- STEP_NONNEGATIVE — java::com.example.bank.verification.BankInductionChecks.stepNonnegative:()V.assertion.1

```json
{
  "firstBalance": "513430553418L",
  "secondBalance": "0L",
  "firstStatus": "1",
  "secondStatus": "1",
  "operation": "3",
  "fromFirst": "true",
  "amount": "513430553418L"
}
```

- STEP_CLOSED_STATE — java::com.example.bank.verification.BankInductionChecks.stepClosedState:()V.assertion.1

```json
{
  "firstBalance": "274877906944L",
  "secondBalance": "275492704256L",
  "firstStatus": "1",
  "secondStatus": "1",
  "operation": "2",
  "fromFirst": "true",
  "amount": "274877906944L"
}
```

- TRANSFER_CONSERVATION — java::com.example.bank.verification.BankInductionChecks.transferConservation:()V.assertion.1

```json
{
  "firstBalance": "536868865L",
  "secondBalance": "2048L",
  "firstStatus": "1",
  "secondStatus": "1",
  "operation": "3",
  "fromFirst": "false",
  "amount": "1L"
}
```

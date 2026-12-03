# Индуктивная проверка банковской модели

Два счёта одной валюты, последовательные операции, максимум 10¹² копеек на счёт.

| Проверка | Требование | Статус JBMC |
|---|---|---|
| Базис | BASE_VALID_STATE | SUCCESS |
| Базис | BASE_EMPTY | SUCCESS |
| Шаг | STEP_NONNEGATIVE | SUCCESS |
| Шаг | STEP_CLOSED_STATE | SUCCESS |
| Шаг | TRANSFER_CONSERVATION | SUCCESS |
| Шаг | BLOCKED_REQUEST_REJECTED | SUCCESS |

Итог: базис и шаг подтверждены.

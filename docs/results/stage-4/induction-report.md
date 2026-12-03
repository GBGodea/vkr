# Индуктивная проверка банковской модели

Два счёта одной валюты, последовательные операции, максимум 10¹² копеек на счёт.

| Проверка | Требование | Статус JBMC |
|---|---|---|
| base | BASE_VALID_STATE | SUCCESS |
| base | BASE_EMPTY | SUCCESS |
| step | STEP_NONNEGATIVE | SUCCESS |
| step | STEP_CLOSED_STATE | SUCCESS |
| step | TRANSFER_CONSERVATION | SUCCESS |
| step | BLOCKED_REQUEST_REJECTED | SUCCESS |

Итог: базис и шаг подтверждены.

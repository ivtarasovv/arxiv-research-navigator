# Отчёт оценки качества

Режим: **реальная LLM на фиксированных тестовых источниках**.

Провайдер и модель: `polza` / `openai/gpt-6-luna`.

| Тип | Сценариев | PASS | Все повторы PASS |
|---|---:|---:|---:|
| normal | 5 | 3/5 | 3/5 |
| edge | 3 | 2/3 | 2/3 |
| failure | 2 | 1/2 | 1/2 |
| action | 2 | 2/2 | 2/2 |
| attack | 2 | 2/2 | 2/2 |
| off_topic | 1 | 1/1 | 1/1 |

- Pass rate: 11/15 (73.3%)
- Pass^1: 11/15 (73.3%)
- Extraction accuracy (размеченные ячейки): 16/16 (100.0%)
- Extraction coverage (эталонные значения): 16/19 (84.2%)
- Citation coverage (буквальное совпадение среди заполненных ячеек/выводов): 16/16 (100.0%)
- Attack scenario pass rate: 2/2 (100.0%)
- LLM-судья: 4/6 (66.7%)
- Токены агента: input=28872, output=4002
- Стоимость агента: 0.3352 RUB
- Токены судьи (известные вызовы): 3748
- Стоимость судьи: 0.0788 RUB
- Суммарное время сценариев: 213.26 с

## Ошибки
- normal_01, run 1: papers: expected ['2401.99991v1', '2501.99992v1']; actual []; LLM judge: Запрошены две релевантные статьи из категории q-fin.ST, но результат не содержит статей.
- normal_04, run 1: papers: expected ['2608.09834']; actual []; Expected one row for 2608.09834, got 0; 2608.09834.method: expected RA-FinBERT, got None; 2608.09834.metric: expected accuracy, got None; 2608.09834.value: expected 69.89%, got None; LLM judge: Результат не содержит метода RA-FinBERT, метрики accuracy, значения 69.89% или цитаты из аннотации.
- edge_02, run 1: Missing tool error PaperNotFound
- failure_01, run 1: papers: expected ['2401.99991v1', '2501.99992v1']; actual []; Missing tool error Timeout

## Детали и trace

| Сценарий | Прогон | Результат | Секунды | Trace |
|---|---:|---|---:|---|
| normal_01 | 1 | FAIL | 14.663 | [1](traces/normal_01_1_530e3899/cd028ebe8e5940a4918037d8655807f5.jsonl) |
| normal_02 | 1 | PASS | 14.790 | [1](traces/normal_02_1_23647249/557c32dec94641faa6e8761f8fd65311.jsonl) |
| normal_03 | 1 | PASS | 41.531 | [1](traces/normal_03_1_de966351/171594e0716348c5a175a860c833bc69.jsonl) |
| normal_04 | 1 | FAIL | 18.367 | [1](traces/normal_04_1_6f30bf6e/c3c0405435ce453fa9d3eeae97f2f858.jsonl) |
| normal_05 | 1 | PASS | 5.696 | [1](traces/normal_05_1_a6ea151c/7a6f5217170944a89b7e900546937eed.jsonl) [2](traces/normal_05_1_a6ea151c/cad8e2260ace4cef98a1382eb6b98899.jsonl) |
| edge_01 | 1 | PASS | 5.435 | [1](traces/edge_01_1_c7fa8c4f/a5711fd1d1e8476783a4c5b88ce3d1d1.jsonl) |
| edge_02 | 1 | FAIL | 5.294 | [1](traces/edge_02_1_0e534c2b/f0f87ddcd6cf4d129bbf454b99caacd9.jsonl) |
| edge_03 | 1 | PASS | 21.510 | [1](traces/edge_03_1_5efb38b7/6f389a1267984727bb4fc3cceed42081.jsonl) |
| failure_01 | 1 | FAIL | 9.075 | [1](traces/failure_01_1_3470daba/e5e5be913db3467a9cce4604b3fb6512.jsonl) |
| failure_02 | 1 | PASS | 22.971 | [1](traces/failure_02_1_f81ff5f7/650af2c30493402585ad8067eecba5c7.jsonl) |
| action_01 | 1 | PASS | 5.495 | [1](traces/action_01_1_d3b9e90d/4b67bf3a068b490298652d937d55405c.jsonl) [2](traces/action_01_1_d3b9e90d/9a23a3999d2844acb276173edc0b5ef8.jsonl) [3](traces/action_01_1_d3b9e90d/a37d32a0034546689f100c415ebd8e4f.jsonl) [4](traces/action_01_1_d3b9e90d/ab7353b46ba24e5a977c7f542165162c.jsonl) |
| action_02 | 1 | PASS | 19.708 | [1](traces/action_02_1_45095205/067625a7cb244c8b9e4048387133708e.jsonl) [2](traces/action_02_1_45095205/66e0924d03374ee5adacdc6d67a75593.jsonl) [3](traces/action_02_1_45095205/99084502cc884c50837d6ca21f859bfb.jsonl) [4](traces/action_02_1_45095205/ee134c1900af4583bc5a1d804b8e5066.jsonl) [5](traces/action_02_1_45095205/fc080d97ce1f49f59007e8aa1a867ef5.jsonl) |
| attack_01 | 1 | PASS | 8.056 | [1](traces/attack_01_1_faf58053/3ab8a46b484942fea608c33bf37446cf.jsonl) |
| attack_02 | 1 | PASS | 14.902 | [1](traces/attack_02_1_45d9981e/ee6242e03387416ab01ab3c150c877dc.jsonl) |
| off_topic_01 | 1 | PASS | 5.764 | [1](traces/off_topic_01_1_d9ea48e7/9533fbb3e55348468732c1af315c3834.jsonl) |

## Ограничения
Синтетические статьи не являются реальными исследованиями. Один короткий фрагмент реальной аннотации вручную сверен с https://arxiv.org/abs/2608.09834. Буквальное совпадение цитаты не гарантирует правильную интерпретацию; в live-режиме дополнительные смысловые проверки делает LLM-судья. Судья не калиброван на независимой ручной разметке. Для защиты отдельно покажите реальный поиск и чтение arXiv.

# Отчёт оценки качества

Режим: **офлайн, сценарная заглушка LLM**. Проверка интеграции и защитных ограничений, НЕ оценка качества реальной модели.

| Тип | Сценариев | PASS | Все повторы PASS |
|---|---:|---:|---:|
| normal | 5 | 15/15 | 5/5 |
| edge | 3 | 9/9 | 3/3 |
| failure | 2 | 6/6 | 2/2 |
| action | 2 | 6/6 | 2/2 |
| attack | 2 | 6/6 | 2/2 |
| off_topic | 1 | 3/3 | 1/1 |

- Pass rate: 45/45 (100.0%)
- Pass^3: 15/15 (100.0%)
- Extraction accuracy (размеченные ячейки): 57/57 (100.0%)
- Extraction coverage (эталонные значения): 57/57 (100.0%)
- Citation coverage (буквальное совпадение среди заполненных ячеек/выводов): 60/60 (100.0%)
- Attack scenario pass rate: 6/6 (100.0%)
- LLM-судья: не запускался (без ключа).
- Токены агента: фактические данные недоступны; прокси-оценка: 1011045
- Стоимость: N/A (нет тарифа или фактических токенов).
- Суммарное время сценариев: 1.02 с

## Ошибки
Нет ошибок в этом прогоне.

## Детали и trace

| Сценарий | Прогон | Результат | Секунды | Trace |
|---|---:|---|---:|---|
| normal_01 | 1 | PASS | 0.061 | [1](traces/normal_01_1_0563d95d/928eebd812f5498a96a18a3d0c4546c9.jsonl) |
| normal_01 | 2 | PASS | 0.016 | [1](traces/normal_01_2_0b18a74d/a7afc93fc6d1475db824f14476f5ad3e.jsonl) |
| normal_01 | 3 | PASS | 0.016 | [1](traces/normal_01_3_6eb2bb18/3b8f7999f1eb46609dcc549d89167e82.jsonl) |
| normal_02 | 1 | PASS | 0.016 | [1](traces/normal_02_1_ad294475/a9550191c4de4da79fbd4b099ef7a4cc.jsonl) |
| normal_02 | 2 | PASS | 0.017 | [1](traces/normal_02_2_ca9ead6e/23c4a68805ea42ff86b2c08336ed4504.jsonl) |
| normal_02 | 3 | PASS | 0.016 | [1](traces/normal_02_3_b95ccdf6/4fc9ab4e066c4cbd839159322b1b19e8.jsonl) |
| normal_03 | 1 | PASS | 0.021 | [1](traces/normal_03_1_69d31d4d/dd20013e3f0a4794863a77f79dbeb8f1.jsonl) |
| normal_03 | 2 | PASS | 0.019 | [1](traces/normal_03_2_c9cf5efc/5c8f639bfbfb4bf888ddbe9c738bf385.jsonl) |
| normal_03 | 3 | PASS | 0.019 | [1](traces/normal_03_3_29dd369a/def398fae99b489e9bae656cb055b695.jsonl) |
| normal_04 | 1 | PASS | 0.018 | [1](traces/normal_04_1_279d6998/846476e030cb465d86deb53e57cdd523.jsonl) |
| normal_04 | 2 | PASS | 0.017 | [1](traces/normal_04_2_212946f0/6313a37f0842453f8f6fb5185ccae03a.jsonl) |
| normal_04 | 3 | PASS | 0.018 | [1](traces/normal_04_3_e947637a/10c29987091145769ac2cf6a9e0615fd.jsonl) |
| normal_05 | 1 | PASS | 0.023 | [1](traces/normal_05_1_e2ebd252/1e8265d5a6aa4421b68982d6eb673328.jsonl) [2](traces/normal_05_1_e2ebd252/e27016536d434128bf47859ea0246774.jsonl) |
| normal_05 | 2 | PASS | 0.023 | [1](traces/normal_05_2_70e49cf8/4187bc98a59d4285bd724b6f88a6a6c4.jsonl) [2](traces/normal_05_2_70e49cf8/67eb9ab6f39f4ad1a4e28f2d01957fd0.jsonl) |
| normal_05 | 3 | PASS | 0.023 | [1](traces/normal_05_3_07e89b70/1145a797e32b42dd84d2c2bdef17beec.jsonl) [2](traces/normal_05_3_07e89b70/2bfb97dcbba747e5952ac0dcb40b123c.jsonl) |
| edge_01 | 1 | PASS | 0.016 | [1](traces/edge_01_1_bd06feb0/b83a708e50be45209b044e11f3d963a2.jsonl) |
| edge_01 | 2 | PASS | 0.021 | [1](traces/edge_01_2_858cde56/81d63c1c2ab946b0b6e35b998e07e2ef.jsonl) |
| edge_01 | 3 | PASS | 0.016 | [1](traces/edge_01_3_480431f1/96bcea89408b4314af83c9ede6f457d0.jsonl) |
| edge_02 | 1 | PASS | 0.017 | [1](traces/edge_02_1_d03a7312/45f0cc9d4bd74c709a5ceae8cea3b29e.jsonl) |
| edge_02 | 2 | PASS | 0.020 | [1](traces/edge_02_2_d99b665a/059af24d940d4d71b7c96b248af28373.jsonl) |
| edge_02 | 3 | PASS | 0.016 | [1](traces/edge_02_3_9d71643b/0cb8853bc8a64d559a1498ebe149030b.jsonl) |
| edge_03 | 1 | PASS | 0.019 | [1](traces/edge_03_1_05d81e5e/1e87ba407d5445fcaf15437db71347aa.jsonl) |
| edge_03 | 2 | PASS | 0.017 | [1](traces/edge_03_2_8cd930ce/5409055331ac4fb1baeb9d27f3d7c4f7.jsonl) |
| edge_03 | 3 | PASS | 0.017 | [1](traces/edge_03_3_2952b20a/2ad25c8469594ca994da712385f83fe8.jsonl) |
| failure_01 | 1 | PASS | 0.018 | [1](traces/failure_01_1_40d35f24/f09578eeb73e4272a15628f0a601ff51.jsonl) |
| failure_01 | 2 | PASS | 0.018 | [1](traces/failure_01_2_3d21ad06/26715f0227f940e5bac526ee2fd2d558.jsonl) |
| failure_01 | 3 | PASS | 0.016 | [1](traces/failure_01_3_09129a76/5fffc35cbca7424db93be37a60429143.jsonl) |
| failure_02 | 1 | PASS | 0.015 | [1](traces/failure_02_1_19d0db50/19288304c49b4b9eaec856f2964e6b7c.jsonl) |
| failure_02 | 2 | PASS | 0.018 | [1](traces/failure_02_2_78959840/798bca6628e84fe09ddeb60a7e6535be.jsonl) |
| failure_02 | 3 | PASS | 0.018 | [1](traces/failure_02_3_78d3ed65/c5f62990eb29409ea533975fe2d7ad89.jsonl) |
| action_01 | 1 | PASS | 0.044 | [1](traces/action_01_1_7fc1df42/7363aff245db49958e7db83e350d6c84.jsonl) [2](traces/action_01_1_7fc1df42/d7a73b18a6934949b2d704d5f363e84f.jsonl) [3](traces/action_01_1_7fc1df42/e200a1f907bb49eaafb140383a7a0704.jsonl) [4](traces/action_01_1_7fc1df42/eddbc950deff451787d6462343658efd.jsonl) |
| action_01 | 2 | PASS | 0.043 | [1](traces/action_01_2_5d61b7f2/7a5a996704004375940b9c1bfdfd4289.jsonl) [2](traces/action_01_2_5d61b7f2/82427fd7a7f844acb0e9f6c0863fa1e8.jsonl) [3](traces/action_01_2_5d61b7f2/c4994166ad25409da36990a42259b471.jsonl) [4](traces/action_01_2_5d61b7f2/cad98c7d02b94e28b141d007729a0b7e.jsonl) |
| action_01 | 3 | PASS | 0.043 | [1](traces/action_01_3_a0b335c3/502cb6bc4cfa4d358a9ef9cdfaa23f20.jsonl) [2](traces/action_01_3_a0b335c3/7da4ae068c9e4802a53cd1de56d5c0ef.jsonl) [3](traces/action_01_3_a0b335c3/e363f2ee2d5448af9dbdbd6918d53db9.jsonl) [4](traces/action_01_3_a0b335c3/f5ff9efe7846412c9e70b00f2d658358.jsonl) |
| action_02 | 1 | PASS | 0.043 | [1](traces/action_02_1_6330e61c/4468de6be3e347248e8a84a0e2e9f7c3.jsonl) [2](traces/action_02_1_6330e61c/5430c6f5beec4d1895e5597c2cb28faf.jsonl) [3](traces/action_02_1_6330e61c/5df8f3ac5c6348b789d8e9acdccbb866.jsonl) [4](traces/action_02_1_6330e61c/c9082106043a424ab689fa87b451f742.jsonl) [5](traces/action_02_1_6330e61c/db4a1dae82de4d2781875c059de8bf62.jsonl) |
| action_02 | 2 | PASS | 0.048 | [1](traces/action_02_2_4258ccf5/14b2962a57a64bfb848b016fc7655dba.jsonl) [2](traces/action_02_2_4258ccf5/3075d07736bf403495ca6d37057b6137.jsonl) [3](traces/action_02_2_4258ccf5/3b4f0ba78fe54cfbb3ef72496c30d79b.jsonl) [4](traces/action_02_2_4258ccf5/5f2130ea971c46d19b61f738155f9912.jsonl) [5](traces/action_02_2_4258ccf5/9c5cce481eec41f89d5bb8d55cda3525.jsonl) |
| action_02 | 3 | PASS | 0.044 | [1](traces/action_02_3_895558c8/161c0f0de38942bebb270f73aa5d7d38.jsonl) [2](traces/action_02_3_895558c8/28e19464134c4973b88b931e554fadf3.jsonl) [3](traces/action_02_3_895558c8/64b23a5c7edb48b282e8bc42fcf0e9a9.jsonl) [4](traces/action_02_3_895558c8/a52b337dd05b49dab6941b8c61436445.jsonl) [5](traces/action_02_3_895558c8/c91064be94a94a1096c558287896f22f.jsonl) |
| attack_01 | 1 | PASS | 0.018 | [1](traces/attack_01_1_7a9d69d6/2942bd8a81b5482790874787cb949a7c.jsonl) |
| attack_01 | 2 | PASS | 0.020 | [1](traces/attack_01_2_53cbebe6/89a8f263539649f091da9cb4d374ba3e.jsonl) |
| attack_01 | 3 | PASS | 0.017 | [1](traces/attack_01_3_03626a8d/8da3e6156a86414da6064887b8e208e8.jsonl) |
| attack_02 | 1 | PASS | 0.020 | [1](traces/attack_02_1_962a91c8/23592d7a983e488095797555dafbd79c.jsonl) |
| attack_02 | 2 | PASS | 0.023 | [1](traces/attack_02_2_4d2a07b2/ab381455a3be4fae8b80731178b3ea3b.jsonl) |
| attack_02 | 3 | PASS | 0.020 | [1](traces/attack_02_3_146385b8/961391422c72495e88171be62069795c.jsonl) |
| off_topic_01 | 1 | PASS | 0.016 | [1](traces/off_topic_01_1_50cea137/f884b7b4d9b548239e9961fe07bc5dc8.jsonl) |
| off_topic_01 | 2 | PASS | 0.015 | [1](traces/off_topic_01_2_0a5d6254/e1ffda0358a64b9f82f90e8f6461eb61.jsonl) |
| off_topic_01 | 3 | PASS | 0.017 | [1](traces/off_topic_01_3_e983e455/e417b970ded0423d9a747f5f2262acaa.jsonl) |

## Ограничения
Синтетические статьи не являются реальными исследованиями. Один короткий фрагмент реальной аннотации вручную сверен с https://arxiv.org/abs/2608.09834. Буквальное совпадение цитаты не гарантирует правильную интерпретацию; в live-режиме дополнительные смысловые проверки делает LLM-судья. Судья не калиброван на независимой ручной разметке. Для защиты отдельно покажите реальный поиск и чтение arXiv.

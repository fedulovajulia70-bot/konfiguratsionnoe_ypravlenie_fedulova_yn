# Практическая работа: УВМ, вариант 26

Ассемблер и интерпретатор стековой учебной виртуальной машины на Python 3.10+.
Исходная программа описывается на YAML; команда занимает ровно 3 байта.

## Установка и запуск

```console
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python src/main.py assemble examples/specification.yaml output/spec.bin --ir-only
.venv\Scripts\python -m unittest discover -s tests -v
```

В Linux/macOS используйте `.venv/bin/python`. Скрипты `run.bat` и `run.sh`
автоматически выбирают локальное окружение. Переменная `PYTHON` позволяет
задать другой интерпретатор. Сборка не требуется.

## Язык ассемблера

Программа — YAML-список словарей. Регистр имен команд значим.
У каждой команды ровно два поля: `op` и ее операнд. Разрешены комментарии
YAML и десятичные/шестнадцатеричные целые числа. Логические, дробные и
строковые операнды, повторные ключи, лишние поля и неизвестные команды
отвергаются. Пустая программа записывается как `[]`.

| Команда | Поле B | Диапазон B | A | Действие |
| --- | --- | --- | --- | --- |
| `LOAD_CONST` | `value` | 0..511 | 51 | Поместить B на стек |
| `READ_MEM` | `offset` | 0..32767 | 227 | Снять адрес, положить memory[адрес+B] |
| `WRITE_MEM` | `address` | 0..1023 | 30 | Снять значение, записать в memory[B] |
| `BITREVERSE` | `address` | 0..1023 | 43 | Снять адрес, обратить биты memory[адрес], записать в memory[B] |

```yaml
- op: LOAD_CONST
  value: 480
- op: WRITE_MEM
  address: 100
```

Промежуточное представление — список неизменяемых объектов `Instruction`.
`--ir-only` воспроизводит этап 1: печатает поля `A=..., B=...`, не записывая
бинарный файл. Тест `examples/specification.yaml` содержит все примеры PDF.

## Проверка качества

```console
python -m unittest discover -s tests -v
python -m pycodestyle src tests
python -m ruff check src tests
```

Строки Python не длиннее 79 символов. Тесты используют стандартный `unittest`.

## Машинный код: этап 2

```console
python src/main.py assemble examples/specification.yaml output/spec.bin --test
```

Вывод режима `--test` (без `--ir-only`):

```text
0x33, 0xE0, 0x01
0xE3, 0x4E, 0x02
0x1E, 0x07, 0x02
0x2B, 0xC0, 0x02
Assembled instructions: 4
```

Порядок байтов little-endian. A занимает младшие 8 бит, B начинается с
бита 8; остальные биты равны нулю. Заголовка, разделителей и HALT нет.
Длина файла — `3 * количество команд`. Декодер отвергает неизвестные коды,
ненулевые резервные биты и длину, не кратную трем.

Файл `specification.yaml` проверяет кодирование: он не предназначен для
исполнения, поскольку после `WRITE_MEM` стек пуст, а `BITREVERSE` снимает адрес.

`codec.encode_instruction` / `encode_program` формируют машинный код;
`decode_instruction` / `decode_program` проверяют и разбирают его;
`format_bytes` готовит тестовый вывод.

## Функции и настройки этапа 1

| Модуль | Функции / классы | Назначение |
| --- | --- | --- |
| `spec` | `Operation`, `Instruction`, `Instruction.opcode` | Форматы и проверка полей A/B |
| `assembler` | `UniqueKeyLoader.construct_mapping` | Безопасный YAML без повторных ключей |
| `assembler` | `parse_instruction`, `parse_program`, `format_ir` | Разбор, проверка и вывод промежуточного представления |
| `files` | `check_paths`, `write_bytes` | Защита входного файла и запись результата |
| `cli` | `assemble`, `build_parser`, `main` | Параметры, выполнение и обработка ошибок |

Код возврата: 0 при успехе, 1 при ошибке данных/файлов/исполнения, 2 при
неверных аргументах CLI. Пути задаются относительно текущего каталога.

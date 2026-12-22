# Паттерны проектирования. Вариант № 11 «Расчёт стоимости поездки»

Комплект содержит 15 отчётов Word и 15 консольных приложений. В основной части отчёта приведены задание, UML-диаграмма, листинг приложения, запуск с фактическим выводом, дополнительный сценарий и код общего модуля.

## Запуск

Клонируйте репозиторий и откройте терминал в папке `src`. Нужен Python 3.10 или новее. Используется стандартная библиотека.

```powershell
python lab01_builder.py
python lab01_builder.py --km 18.2 --back-km 7 --pax 3 --night --promo
python lab12_mvc.py --interactive
python lab13_circuit_breaker.py --mode van --pax 5
python lab15_producer_consumer.py --workers 4
```

Запуск без аргументов воспроизводит демонстрацию из отчёта. Команда `python имя_файла.py --help` показывает параметры. В Windows доступную команду `py -3` можно использовать вместо `python`.

Общие параметры включают расстояния туда и обратно, число пассажиров и мест багажа, минуты ожидания и ночной режим. Тарифы учебные. Программы хранят суммы в копейках, расстояния в метрах и округляют расчётные позиции до копейки.

| Работа | Сценарий | Команда запуска |
| --- | --- | --- |
| 1 | Сборка неизменяемого заказа и сравнение каналов | `python lab01_builder.py` |
| 2 | Семейства городского и загородного тарифа, клонирование заявки | `python lab02_factory.py` |
| 3 | Импорт маршрута из CSV, текстовый чек или JSON | `python lab03_adapter_bridge.py --format json` |
| 4 | Дерево маршрута с пересадкой, доплаты и скидка | `python lab04_composite.py --promo` |
| 5 | Тарифные зоны и сравнение подходящего транспорта | `python lab05_facade.py --place аэропорт --pax 5` |
| 6 | Отложенная загрузка JSON-каталога и кэш | `python lab06_proxy.py --reload` |
| 7 | Отмена и повтор изменений, снимок списка предложений | `python lab07_command_iterator.py` |
| 8 | Проверки заявки и трассировка ошибок | `python lab08_chain.py` |
| 9 | Форма бронирования с многошаговой отменой | `python lab09_mediator_memento.py` |
| 10 | Состояния заказа и наблюдатели | `python lab10_state_observer.py --cancel` |
| 11 | Стратегии расчёта и правила оплаты | `python lab11_strategy_template.py --mode shuttle --pax 6` |
| 12 | MVC и интерактивный терминал | `python lab12_mvc.py --interactive` |
| 13 | Отказоустойчивый запрос к симулятору тарификации | `python lab13_circuit_breaker.py` |
| 14 | Архив смет в SQLite и редакции записей | `python lab14_repository.py --db trip-quotes.sqlite3` |
| 15 | Пакетный расчёт через ограниченную очередь | `python lab15_producer_consumer.py --workers 4` |

Для ЛР 12 подойдут команды `show`, `km 19,5`, `pax 6`, `choose van web`, `compare` и `quit`. ЛР 13 использует локальную симуляцию и управляемые часы. Для ЛР 14 параметр `--db` задаёт постоянный файл, а демонстрация по умолчанию использует временную базу.

## Отчёты

[Все отчёты в PDF](reports/all-reports.pdf)

| Лабораторная работа | Документ Word |
| --- | --- |
| ЛР 1 | [lab-01.docx](reports/lab-01.docx) |
| ЛР 2 | [lab-02.docx](reports/lab-02.docx) |
| ЛР 3 | [lab-03.docx](reports/lab-03.docx) |
| ЛР 4 | [lab-04.docx](reports/lab-04.docx) |
| ЛР 5 | [lab-05.docx](reports/lab-05.docx) |
| ЛР 6 | [lab-06.docx](reports/lab-06.docx) |
| ЛР 7 | [lab-07.docx](reports/lab-07.docx) |
| ЛР 8 | [lab-08.docx](reports/lab-08.docx) |
| ЛР 9 | [lab-09.docx](reports/lab-09.docx) |
| ЛР 10 | [lab-10.docx](reports/lab-10.docx) |
| ЛР 11 | [lab-11.docx](reports/lab-11.docx) |
| ЛР 12 | [lab-12.docx](reports/lab-12.docx) |
| ЛР 13 | [lab-13.docx](reports/lab-13.docx) |
| ЛР 14 | [lab-14.docx](reports/lab-14.docx) |
| ЛР 15 | [lab-15.docx](reports/lab-15.docx) |

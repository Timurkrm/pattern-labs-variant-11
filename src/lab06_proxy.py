import json
from dataclasses import replace
from pathlib import Path
from typing import Protocol

from journey import BOOKING_FEE, RATES, Bill, Journey, rub, trip_from, trip_parser


class QuoteService(Protocol):
    def quote(self, trip: Journey, mode: str, channel: str) -> Bill: ...


class FareCatalog:
    def __init__(self, path: Path):
        with path.open(encoding="utf-8-sig") as file:
            table = json.load(file)
        if not isinstance(table, dict) or set(table) != set(RATES):
            raise ValueError("Каталог должен содержать taxi, shuttle и van")
        if any(type(value) is not int or not 1 <= value <= 100_000
               for value in table.values()):
            raise ValueError("Ставки в каталоге задаются в копейках за километр")
        self._rates = {mode: replace(RATES[mode], per_km=per_km)
                       for mode, per_km in table.items()}

    def quote(self, trip, mode, channel):
        return self._rates[mode].calculate(trip).add(
            "Сбор за оформление", BOOKING_FEE[channel]
        )


class LazyQuoteProxy:
    def __init__(self, path: Path):
        self._path = path
        self._real = None
        self._cache = {}
        self.loads = 0
        self.hits = 0

    def quote(self, trip, mode, channel):
        if mode not in RATES or channel not in BOOKING_FEE:
            raise ValueError("Неизвестный транспорт или канал")
        if trip.passengers > RATES[mode].capacity:
            raise ValueError("Недостаточно мест")
        key = trip, mode, channel
        if key in self._cache:
            self.hits += 1
            return self._cache[key]
        if self._real is None:
            self._real = FareCatalog(self._path)
            self.loads += 1
        bill = self._real.quote(trip, mode, channel)
        self._cache[key] = bill
        return bill

    def invalidate(self):
        self._cache.clear()
        self._real = None


def show(service: QuoteService, trip, mode, channel):
    print(f"{mode}/{channel}: {rub(service.quote(trip, mode, channel).total)}")


def main():
    parser = trip_parser("Ленивая загрузка каталога тарифов")
    default_catalog = Path(__file__).with_name("data") / "tariffs.json"
    parser.add_argument("--catalog", type=Path, default=default_catalog)
    parser.add_argument("--mode", choices=RATES, default="taxi")
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    service = LazyQuoteProxy(args.catalog)
    try:
        trip = trip_from(args)
        print(f"Загрузок при создании заместителя: {service.loads}")
        try:
            service.quote(trip, "unknown", "web")
        except ValueError as error:
            print(f"Отклонено до загрузки: {error}")
        print(f"Загрузок после отклонения: {service.loads}")
        for channel in ("web", "web", "desk"):
            show(service, trip, args.mode, channel)
        if args.reload:
            service.invalidate()
            show(service, trip, args.mode, "web")
        print(f"Загрузок: {service.loads}, попаданий в кэш: {service.hits}")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

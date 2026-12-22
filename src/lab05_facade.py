from dataclasses import dataclass, replace
from typing import Iterable

from journey import BOOKING_FEE, RATES, Journey, Rate, rub, trip_from, trip_parser


class TariffPool:
    def __init__(self):
        self._shared: dict[tuple[str, str], Rate] = {}

    def get(self, zone, mode):
        key = zone, mode
        if key not in self._shared:
            base = RATES[mode]
            self._shared[key] = (base if zone == "city"
                                 else replace(base, per_km=base.per_km + 900))
        return self._shared[key]

    def count(self):
        return len(self._shared)


@dataclass(frozen=True)
class PlannedQuote:
    mode: str
    zone: str
    tariff: Rate
    trip: Journey
    channel: str
    promo: bool = False

    def bill(self):
        result = self.tariff.calculate(self.trip)
        if self.promo:
            result = result.discount(10)
        return result.add("Сбор за оформление", BOOKING_FEE[self.channel])


class RouteDirectory:
    landmarks = {"вокзал": 12_500, "парк": 8_000, "аэропорт": 42_000}

    def resolve(self, destination, trip):
        if destination != "custom":
            trip = replace(trip, meters=self.landmarks[destination])
        return ("city" if trip.total_meters <= 30_000 else "regional", trip)


class FareFacade:
    def __init__(self):
        self._pool = TariffPool()
        self._directory = RouteDirectory()

    def compare(self, destination, trip, choices: Iterable[str], channel, promo=False):
        zone, resolved = self._directory.resolve(destination, trip)
        quotes = []
        for mode in choices:
            tariff = self._pool.get(zone, mode)
            if resolved.passengers <= tariff.capacity:
                quotes.append(PlannedQuote(mode, zone, tariff, resolved, channel, promo))
        return sorted(quotes, key=lambda quote: quote.bill().total)

    def count_rates(self):
        return self._pool.count()


def main():
    parser = trip_parser("Сравнение предложений через фасад")
    parser.add_argument("--place", choices=("custom", *RouteDirectory.landmarks),
                        default="custom")
    parser.add_argument("--channel", choices=BOOKING_FEE, default="web")
    parser.add_argument("--promo", action="store_true")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        facade = FareFacade()
        quotes = facade.compare(args.place, trip, RATES, args.channel, args.promo)
        for quote in quotes:
            print(f"{quote.tariff.title} ({quote.zone}): {rub(quote.bill().total)}")
        if not quotes:
            print("Подходящего тарифа нет")
            return
        best = quotes[0]
        repeated = facade.compare(args.place, trip, (best.mode,), "desk")[0]
        print(best.bill().receipt("Самое доступное предложение"))
        print(f"Тот же объект тарифа в новом расчёте: {repeated.tariff is best.tariff}")
        print(f"Объектов в пуле: {facade.count_rates()}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

import csv
import json
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, replace
from io import StringIO
from typing import Protocol

from journey import Bill, Journey, calculate, trip_from, trip_parser


class RouteSource(Protocol):
    def journey(self) -> Journey: ...


@dataclass(frozen=True)
class DirectRoute:
    trip: Journey

    def journey(self):
        return self.trip


class LegacyCSV:
    def __init__(self, record):
        self._record = record

    def read_row(self):
        return next(csv.reader(StringIO(self._record), delimiter=";"), [])


class MeterCSVAdapter:
    def __init__(self, legacy: LegacyCSV, options: Journey):
        self._legacy = legacy
        self._options = options

    def journey(self):
        try:
            outward, back, passengers = map(int, self._legacy.read_row())
        except ValueError as error:
            raise ValueError("Запись: метры туда;метры обратно;пассажиры") from error
        return replace(self._options, meters=outward,
                       return_meters=back, passengers=passengers)


class PriceView(Protocol):
    def render(self, title: str, bill: Bill) -> str: ...


class Receipt:
    def render(self, title, bill):
        return bill.receipt(title)


class JsonView:
    def render(self, title, bill):
        return json.dumps(
            {"тариф": title, "итого_коп": bill.total,
             "позиции": [asdict(item) for item in bill.items]},
            ensure_ascii=False,
            indent=2,
        )


class Quote(ABC):
    title: str

    def __init__(self, view: PriceView):
        self._view = view

    @abstractmethod
    def price(self, trip: Journey) -> Bill:
        raise NotImplementedError

    def render(self, source: RouteSource):
        return self._view.render(self.title, self.price(source.journey()))


class TaxiQuote(Quote):
    title = "Такси"

    def price(self, trip):
        return calculate(trip, "taxi", "web")


class ShuttleQuote(Quote):
    title = "Шаттл"

    def price(self, trip):
        return calculate(trip, "shuttle", "desk")


def main():
    parser = trip_parser("Совместимость источников маршрута")
    parser.add_argument("--legacy", help="метры туда;метры обратно;пассажиры")
    parser.add_argument("--source", choices=("legacy", "direct"), default="legacy")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        legacy = args.legacy or f"{trip.meters};{trip.return_meters};{trip.passengers}"
        source = (MeterCSVAdapter(LegacyCSV(legacy), trip)
                  if args.source == "legacy" else DirectRoute(trip))
        view = Receipt() if args.format == "text" else JsonView()
        print(f"Расстояние из источника: {source.journey().total_meters} м")
        for quote in (TaxiQuote(view), ShuttleQuote(view)):
            try:
                print(quote.render(source))
            except ValueError as error:
                print(f"{quote.title}: {error}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

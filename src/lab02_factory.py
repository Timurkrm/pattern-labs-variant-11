from abc import ABC, abstractmethod
from copy import deepcopy
from dataclasses import dataclass, field, replace

from journey import RATES, Journey, Rate, rub, trip_from, trip_parser


@dataclass
class Booking:
    trip: Journey
    services: dict[str, int] = field(default_factory=dict)

    def clone(self):
        return deepcopy(self)

    def add_service(self, name, cents):
        if cents < 0:
            raise ValueError("Цена услуги должна быть неотрицательной")
        self.services[name] = cents


@dataclass(frozen=True)
class Policy:
    route_kind: str
    booking_fee: int
    baggage_allowance: int
    maximum_meters: int

    def prepare(self, trip):
        if trip.total_meters > self.maximum_meters:
            raise ValueError(f"{self.route_kind}: превышен предел маршрута")
        return replace(trip, bags=max(0, trip.bags - self.baggage_allowance))


class QuoteFactory(ABC):
    @abstractmethod
    def create_rate(self) -> Rate:
        raise NotImplementedError

    @abstractmethod
    def create_policy(self) -> Policy:
        raise NotImplementedError


class CityFactory(QuoteFactory):
    def create_rate(self):
        return RATES["taxi"]

    def create_policy(self):
        return Policy("Городской тариф", 3_000, 0, 60_000)


class RegionalFactory(QuoteFactory):
    def create_rate(self):
        return replace(RATES["van"], per_km=4_400)

    def create_policy(self):
        return Policy("Загородный тариф", 4_500, 1, 1_000_000)


def compose_quote(factory: QuoteFactory, booking: Booking):
    rate, policy = factory.create_rate(), factory.create_policy()
    bill = rate.calculate(policy.prepare(booking.trip))
    for label, amount in booking.services.items():
        bill = bill.add(label, amount)
    return bill.add("Сбор за оформление", policy.booking_fee)


def main():
    parser = trip_parser("Семейства тарифов поездки")
    parser.add_argument("--family", choices=("city", "regional", "all"), default="all")
    args = parser.parse_args()
    try:
        prototype = Booking(trip_from(args))
    except ValueError as error:
        parser.error(str(error))

    upgraded = prototype.clone()
    upgraded.add_service("Детское кресло", 9_000)
    upgraded.add_service("Встреча с табличкой", 12_000)
    factories = {"city": CityFactory(), "regional": RegionalFactory()}
    options = factories if args.family == "all" else (args.family,)
    for key in options:
        factory = factories[key]
        title = factory.create_policy().route_kind
        try:
            basic = compose_quote(factory, prototype)
            print(basic.receipt(title))
            print(f"  С двумя услугами: {rub(compose_quote(factory, upgraded).total)}")
        except ValueError as error:
            print(f"  {error}")
    print(f"Услуг в прототипе: {len(prototype.services)}")
    print(f"Услуг в копии: {len(upgraded.services)}")


if __name__ == "__main__":
    main()

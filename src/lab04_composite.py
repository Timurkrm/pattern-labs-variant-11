from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from journey import BOOKING_FEE, RATES, Bill, rounded, rub
from journey import trip_from, trip_parser


class Component(Protocol):
    def quote(self) -> Bill: ...


@dataclass(frozen=True)
class Leg:
    label: str
    meters: int
    per_km: int

    def quote(self):
        return Bill().add(self.label, rounded(Decimal(self.meters * self.per_km) / 1000))


@dataclass(frozen=True)
class Itinerary:
    children: tuple[Component, ...]

    def quote(self):
        items = tuple(item for child in self.children for item in child.quote().items)
        return Bill(items)


@dataclass(frozen=True)
class Fee:
    wrapped: Component
    label: str
    cents: int

    def quote(self):
        return self.wrapped.quote().add(self.label, self.cents)


@dataclass(frozen=True)
class Discount:
    wrapped: Component
    percent: int

    def quote(self):
        return self.wrapped.quote().discount(self.percent)


def round_trip(outward, back, per_km):
    split = outward // 3
    if split:
        first = Itinerary((Leg("До пересадки", split, per_km),
                           Leg("После пересадки", outward - split, per_km)))
    else:
        first = Leg("Туда", outward, per_km)
    return Itinerary((first, Leg("Обратно", back, per_km))) if back else first


def main():
    parser = trip_parser("Дерево маршрута и обёртки стоимости")
    parser.add_argument("--mode", choices=RATES, default="taxi")
    parser.add_argument("--promo", action="store_true")
    parser.add_argument("--channel", choices=BOOKING_FEE, default="web")
    parser.set_defaults(back_km="8")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        rate = RATES[args.mode]
        if trip.passengers > rate.capacity:
            raise ValueError(f"{rate.title}: максимум {rate.capacity} пассажиров")
    except ValueError as error:
        parser.error(str(error))

    seats = trip.passengers if rate.per_passenger else 1
    route = round_trip(trip.meters, trip.return_meters, seats * rate.per_km)
    subtotal = Fee(route, "Посадка / подача", seats * rate.start)
    if trip.night:
        surcharge = rounded(Decimal(subtotal.quote().total) * rate.night_percent / 100)
        subtotal = Fee(subtotal, "Ночная надбавка", surcharge)
    subtotal = Fee(subtotal, "Багаж", trip.bags * rate.per_bag)
    wait_fee = max(0, trip.waiting - 5) * rate.per_minute
    subtotal = Fee(subtotal, "Ожидание сверх 5 мин", wait_fee)
    if args.promo:
        subtotal = Discount(subtotal, 10)
    invoice = Fee(subtotal, "Сбор за оформление", BOOKING_FEE[args.channel])

    print(invoice.quote().receipt("Маршрут с доплатами"))
    print(f"Голый маршрут после обёрток: {rub(route.quote().total)}")


if __name__ == "__main__":
    main()

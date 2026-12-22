from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol

from journey import BOOKING_FEE, RATES, Bill, Journey, rub, trip_from, trip_parser


class Strategy(Protocol):
    def fare(self, trip: Journey) -> Bill: ...


class TaxiStrategy:
    def fare(self, trip):
        return RATES["taxi"].calculate(trip)


class ShuttleStrategy:
    def fare(self, trip):
        full = RATES["shuttle"].calculate(trip)
        return full.discount(5, 15_000) if trip.passengers >= 5 else full


class VanStrategy:
    def fare(self, trip):
        full = RATES["van"].calculate(trip)
        return full.discount(7, 25_000) if trip.return_meters else full


@dataclass(frozen=True)
class Quote:
    base: Bill
    payable: Bill
    payment_label: str


class Checkout(ABC):
    def __init__(self, strategy: Strategy):
        self._strategy = strategy

    def prepare(self, trip, promo):
        base = self._strategy.fare(trip)
        adjusted = self.apply_offer(base, promo)
        payable = adjusted.add("Сбор за оформление", self.booking_fee())
        return Quote(base, payable, self.payment_label())

    @abstractmethod
    def apply_offer(self, base, promo):
        raise NotImplementedError

    @abstractmethod
    def booking_fee(self):
        raise NotImplementedError

    @abstractmethod
    def payment_label(self):
        raise NotImplementedError


class WebCheckout(Checkout):
    def apply_offer(self, base, promo):
        return base.discount(10) if promo else base

    def booking_fee(self):
        return BOOKING_FEE["web"]

    def payment_label(self):
        return "онлайн"


class DeskCheckout(Checkout):
    def apply_offer(self, base, promo):
        return base

    def booking_fee(self):
        return BOOKING_FEE["desk"]

    def payment_label(self):
        return "касса"


def main():
    parser = trip_parser("Расчёт стоимости разными тарифами и каналами")
    parser.add_argument("--mode", choices=("all", *RATES), default="all")
    parser.add_argument("--no-promo", action="store_true")
    args = parser.parse_args()
    strategies = {
        "taxi": TaxiStrategy(), "shuttle": ShuttleStrategy(), "van": VanStrategy(),
    }
    try:
        trip = trip_from(args)
    except ValueError as error:
        parser.error(str(error))
    modes = strategies if args.mode == "all" else (args.mode,)
    for mode in modes:
        try:
            strategy = strategies[mode]
            web = WebCheckout(strategy).prepare(trip, not args.no_promo)
            desk = DeskCheckout(strategy).prepare(trip, not args.no_promo)
            print(f"{RATES[mode].title}, базовый тариф: {rub(web.base.total)}")
            for quote in (web, desk):
                print(quote.payable.receipt(quote.payment_label))
        except ValueError as error:
            print(f"{RATES[mode].title}: {error}")


if __name__ == "__main__":
    main()

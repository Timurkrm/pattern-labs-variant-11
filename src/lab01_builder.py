from dataclasses import dataclass

from journey import BOOKING_FEE, RATES, Journey, calculate, trip_from, trip_parser


@dataclass(frozen=True)
class Plan:
    journey: Journey
    mode: str
    channel: str
    promo: bool

    def quote(self):
        return calculate(self.journey, self.mode, self.channel, self.promo)


class PlanBuilder:
    def __init__(self):
        self._outward = None
        self._back = 0
        self._passengers = 1
        self._bags = 0
        self._waiting = 0
        self._night = False
        self._mode = "taxi"
        self._channel = "desk"
        self._promo = False

    def route(self, outward, back=0):
        self._outward, self._back = outward, back
        return self

    def party(self, passengers, bags):
        self._passengers, self._bags = passengers, bags
        return self

    def add_conditions(self, waiting, night):
        self._waiting, self._night = waiting, night
        return self

    def choose(self, mode, channel="desk", promo=False):
        self._mode, self._channel, self._promo = mode, channel, promo
        return self

    def build(self):
        if self._outward is None:
            raise ValueError("Добавьте основной маршрут")
        trip = Journey(self._outward, self._passengers, self._bags,
                       self._waiting, self._night, self._back)
        if self._mode not in RATES or self._channel not in BOOKING_FEE:
            raise ValueError("Неизвестный тариф или канал")
        if trip.passengers > RATES[self._mode].capacity:
            raise ValueError("Транспорт не вмещает указанную группу")
        return Plan(trip, self._mode, self._channel, self._promo)


def main():
    parser = trip_parser("Конструктор заказа поездки")
    parser.add_argument("--mode", choices=RATES, default="taxi")
    parser.add_argument("--channel", choices=BOOKING_FEE, default="desk")
    parser.add_argument("--promo", action="store_true")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        builder = (PlanBuilder().route(trip.meters, trip.return_meters)
                   .party(trip.passengers, trip.bags)
                   .add_conditions(trip.waiting, trip.night))
        current = builder.choose(args.mode, args.channel, args.promo).build()
        alternative = "web" if args.channel == "desk" else "desk"
        other = builder.choose(args.mode, alternative, args.promo).build()
    except ValueError as error:
        parser.error(str(error))

    print(current.quote().receipt(f"Заказ A ({current.channel})"))
    print(other.quote().receipt(f"Заказ B ({other.channel})"))
    print(f"Канал заказа A после перенастройки: {current.channel}")
    try:
        PlanBuilder().build()
    except ValueError as error:
        print(f"Неполная сборка: {error}")


if __name__ == "__main__":
    main()

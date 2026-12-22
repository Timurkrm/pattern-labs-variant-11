from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from journey import BOOKING_FEE, RATES, Bill, Journey, calculate, trip_from, trip_parser


@dataclass
class Request:
    trip: Journey
    mode: str
    channel: str
    promo_code: str
    trace: list[str] = field(default_factory=list)
    bill: Bill | None = None


class Handler(ABC):
    label: str

    def __init__(self, next_handler=None):
        self._next = next_handler

    def handle(self, request):
        request.trace.append(self.label)
        self.process(request)
        if self._next is not None:
            self._next.handle(request)

    @abstractmethod
    def process(self, request):
        raise NotImplementedError


class CapacityCheck(Handler):
    label = "вместимость"

    def process(self, request):
        rate = RATES[request.mode]
        if request.trip.passengers > rate.capacity:
            raise ValueError(f"{rate.title}: максимум {rate.capacity} пассажиров")
        if request.trip.bags > request.trip.passengers * 2:
            raise ValueError("Допустимо до двух мест багажа на пассажира")


class ZoneCheck(Handler):
    label = "зона"

    def process(self, request):
        limits = {"taxi": 60_000, "shuttle": 120_000, "van": 500_000}
        if request.trip.total_meters > limits[request.mode]:
            raise ValueError("Маршрут превышает предел для тарифа")


class PromoCheck(Handler):
    label = "промокод"

    def process(self, request):
        if request.promo_code and request.promo_code != "TRIP10":
            raise ValueError("Код не найден")
        if request.promo_code and request.channel != "web":
            raise ValueError("TRIP10 действует при заказе через сайт")


class PriceHandler(Handler):
    label = "расчёт"

    def process(self, request):
        request.bill = calculate(
            request.trip, request.mode, request.channel, bool(request.promo_code)
        )


def show(chain, title, request):
    print(title)
    try:
        chain.handle(request)
        if request.bill is not None:
            print(request.bill.receipt("Предварительный счёт"))
    except ValueError as error:
        print(f"  Отказ: {error}")
    print(f"  Пройдено: {' → '.join(request.trace)}")


def main():
    parser = trip_parser("Проверка заказа перед расчётом")
    parser.add_argument("--mode", choices=RATES, default="taxi")
    parser.add_argument("--channel", choices=BOOKING_FEE, default="web")
    parser.add_argument("--code", default="TRIP10")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
    except ValueError as error:
        parser.error(str(error))
    chain = CapacityCheck(ZoneCheck(PromoCheck(PriceHandler())))
    show(chain, "Основная заявка", Request(trip, args.mode, args.channel, args.code))
    show(chain, "Неверный код", Request(trip, args.mode, "web", "UNKNOWN"))
    too_many = Journey(12_500, passengers=6)
    show(chain, "Нехватка мест", Request(too_many, "taxi", "web", ""))


if __name__ == "__main__":
    main()

from dataclasses import dataclass
from typing import Protocol

from journey import RATES, Bill, Journey, calculate, rub, trip_from, trip_parser


class Unavailable(OSError):
    pass


class OpenCircuit(RuntimeError):
    pass


class Backend(Protocol):
    def price(self, trip: Journey, mode: str) -> Bill: ...


class QuoteBackend:
    def __init__(self):
        self.calls = 0
        self.available = True

    def price(self, trip, mode):
        self.calls += 1
        if not self.available:
            raise Unavailable("Тарифный сервис временно недоступен")
        return calculate(trip, mode, "web")


@dataclass
class Clock:
    seconds: int = 0

    def now(self):
        return self.seconds


class CircuitBreaker:
    def __init__(self, backend: Backend, clock, threshold=2, cooldown=5):
        self._backend = backend
        self._clock = clock
        self._threshold = threshold
        self._cooldown = cooldown
        self._retry_at = None
        self._failures = 0
        self.state = "CLOSED"
        self.last_attempt = "-"

    def price(self, trip, mode):
        self.last_attempt = "-"
        if self._retry_at is not None:
            if self._clock() < self._retry_at:
                raise OpenCircuit("Период ожидания")
            self.state = "HALF_OPEN"
        self.last_attempt = self.state
        try:
            bill = self._backend.price(trip, mode)
        except Unavailable:
            self._failures += 1
            if self._failures >= self._threshold or self.state == "HALF_OPEN":
                self.state = "OPEN"
                self._retry_at = self._clock() + self._cooldown
            raise
        except ValueError:
            self._close()
            raise
        else:
            self._close()
            return bill

    def _close(self):
        self.state = "CLOSED"
        self._failures = 0
        self._retry_at = None


class FareClient:
    def __init__(self, breaker, now, max_age=10):
        self._breaker = breaker
        self._now = now
        self._max_age = max_age
        self._cache = {}

    def price(self, trip, mode):
        key = trip, mode
        try:
            bill = self._breaker.price(trip, mode)
        except (Unavailable, OpenCircuit):
            cached = self._cache.get(key)
            if cached is None or self._now() - cached[0] > self._max_age:
                return None, "нет актуальной цены"
            return cached[1], "цена из кэша"
        self._cache[key] = self._now(), bill
        return bill, "цена сервиса"


def main():
    parser = trip_parser("Отказоустойчивый запрос стоимости")
    parser.add_argument("--mode", choices=RATES, default="taxi")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        backend, clock = QuoteBackend(), Clock()
        breaker = CircuitBreaker(backend, clock.now)
        client = FareClient(breaker, clock.now)
        for seconds, available in ((0, True), (1, False), (2, False), (3, False),
                                   (7, False), (11, False), (12, True)):
            clock.seconds, backend.available = seconds, available
            bill, source = client.price(trip, args.mode)
            amount = rub(bill.total) if bill is not None else "—"
            print(f"t={seconds:02d}: {source}, {amount}, "
                  f"{breaker.last_attempt} → {breaker.state}, вызовов {backend.calls}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

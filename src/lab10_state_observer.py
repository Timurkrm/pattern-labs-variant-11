from dataclasses import dataclass, replace
from typing import Protocol

from journey import RATES, Journey, calculate, rub, trip_from, trip_parser


class State(Protocol):
    name: str

    def dispatch(self, order, event, value): ...


@dataclass(frozen=True)
class Event:
    operation: str
    status: str
    fare: int | None


class Observer(Protocol):
    def updated(self, event: Event) -> None: ...


class Draft:
    name = "черновик"

    def dispatch(self, order, event, value):
        if event == "quote":
            return Quoted(), order.price(order.trip)
        raise ValueError("Сначала рассчитайте цену")


class Quoted:
    name = "рассчитан"

    def dispatch(self, order, event, value):
        if event == "book":
            return Booked(), order.fare
        if event == "cancel":
            return Cancelled(), None
        raise ValueError("После расчёта можно подтвердить или отменить")


class Booked:
    name = "подтверждён"

    def dispatch(self, order, event, value):
        if event == "finish":
            actual = replace(order.trip, waiting=value)
            return Completed(), order.price(actual)
        if event == "cancel":
            return Cancelled(), 10_000
        raise ValueError("Подтверждённую поездку можно завершить или отменить")


class Completed:
    name = "завершён"

    def dispatch(self, order, event, value):
        raise ValueError("Заказ уже завершён")


class Cancelled:
    name = "отменён"

    def dispatch(self, order, event, value):
        raise ValueError("Заказ уже отменён")


class TripOrder:
    def __init__(self, trip: Journey, mode):
        self.trip = trip
        self.mode = mode
        self.state: State = Draft()
        self.fare = None
        self._subscribers: list[Observer] = []

    def price(self, trip):
        return calculate(trip, self.mode, "web").total

    def subscribe(self, subscriber):
        self._subscribers.append(subscriber)

    def unsubscribe(self, subscriber):
        self._subscribers.remove(subscriber)

    def send(self, operation, value=None):
        state, fare = self.state.dispatch(self, operation, value)
        self.state, self.fare = state, fare
        event = Event(operation, state.name, fare)
        for subscriber in tuple(self._subscribers):
            subscriber.updated(event)


class ConsoleLogger:
    def updated(self, event):
        fare = rub(event.fare) if event.fare is not None else "без суммы"
        print(f"{event.operation}: {event.status}, {fare}")


class AuditJournal:
    def __init__(self):
        self.events = []

    def updated(self, event):
        self.events.append(event)


def main():
    parser = trip_parser("Жизненный цикл заказа")
    parser.add_argument("--mode", choices=RATES, default="taxi")
    parser.add_argument("--actual-wait", type=int, default=16)
    parser.add_argument("--cancel", action="store_true")
    args = parser.parse_args()
    try:
        order = TripOrder(trip_from(args), args.mode)
        logger, audit = ConsoleLogger(), AuditJournal()
        order.subscribe(logger)
        order.subscribe(audit)
        try:
            order.send("book")
        except ValueError as error:
            print(f"Отклонено: {error}")
        order.send("quote")
        order.send("book")
        order.unsubscribe(logger)
        order.send("cancel" if args.cancel else "finish", args.actual_wait)
        print(f"Финальное состояние: {order.state.name}, {rub(order.fare)}")
        print(f"Событий в журнале: {len(audit.events)}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

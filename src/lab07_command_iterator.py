from dataclasses import dataclass, replace
from typing import Protocol

from journey import RATES, Bill, Journey, calculate, rub, trip_from, trip_parser


@dataclass(frozen=True)
class QuoteView:
    label: str
    bill: Bill


class QuoteIterator:
    def __init__(self, quotes):
        self._snapshot = tuple(quotes)
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index == len(self._snapshot):
            raise StopIteration
        result = self._snapshot[self._index]
        self._index += 1
        return result


class Basket:
    def __init__(self, trip):
        self._trip = trip

    @property
    def trip(self):
        return self._trip

    def reset(self, trip):
        self._trip = trip

    def __iter__(self):
        return QuoteIterator(
            QuoteView(rate.title, calculate(self._trip, mode, "web"))
            for mode, rate in RATES.items()
            if self._trip.passengers <= rate.capacity
        )


class Command(Protocol):
    def execute(self, basket: Basket) -> Journey: ...


@dataclass(frozen=True)
class ChangeOption:
    option: str
    amount: int

    def execute(self, basket):
        if self.option not in ("bags", "waiting", "passengers"):
            raise ValueError("Неизвестный параметр")
        previous = basket.trip
        value = getattr(previous, self.option) + self.amount
        basket.reset(replace(previous, **{self.option: value}))
        return previous


class History:
    def __init__(self, basket):
        self._basket = basket
        self._undo: list[tuple[Command, Journey]] = []
        self._redo: list[Command] = []

    def run(self, command):
        self._undo.append((command, command.execute(self._basket)))
        self._redo.clear()

    def undo(self):
        if not self._undo:
            return False
        command, previous = self._undo.pop()
        self._basket.reset(previous)
        self._redo.append(command)
        return True

    def redo(self):
        if not self._redo:
            return False
        command = self._redo[-1]
        self._undo.append((command, command.execute(self._basket)))
        self._redo.pop()
        return True


def display(label, quotes):
    values = ", ".join(f"{quote.label} {rub(quote.bill.total)}" for quote in quotes)
    print(f"{label}: {values}")


def main():
    parser = trip_parser("Редактор поездки с историей команд")
    parser.add_argument("--add-bags", type=int, default=1)
    parser.add_argument("--add-wait", type=int, default=10)
    args = parser.parse_args()
    try:
        basket = Basket(trip_from(args))
        history = History(basket)
        snapshot = iter(basket)
        display("Сначала", basket)
        history.run(ChangeOption("bags", args.add_bags))
        history.run(ChangeOption("waiting", args.add_wait))
        display("После двух команд", basket)
        display("Ранее созданный итератор", snapshot)
        history.undo()
        display("После отмены ожидания", basket)
        history.undo()
        display("После отмены багажа", basket)
        history.redo()
        display("После повтора багажа", basket)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

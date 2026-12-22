from dataclasses import dataclass, replace
from typing import Protocol

from journey import BOOKING_FEE, RATES, Journey, calculate, rub, trip_from, trip_parser


@dataclass(frozen=True)
class Form:
    trip: Journey
    mode: str = "taxi"
    channel: str = "desk"
    promo: bool = False


@dataclass(frozen=True)
class Snapshot:
    form: Form


class BookingModel:
    def __init__(self, initial):
        self._form = initial

    @property
    def form(self):
        return self._form

    def snapshot(self):
        return Snapshot(self._form)

    def restore(self, snapshot):
        self._form = snapshot.form

    def update(self, **changes):
        trial = replace(self._form, **changes)
        calculate(trial.trip, trial.mode, trial.channel, trial.promo)
        self._form = trial


class FormMediator(Protocol):
    def notify(self, event: str, value=None) -> str: ...


@dataclass(frozen=True)
class Control:
    mediator: FormMediator
    event: str

    def trigger(self, value=None):
        return self.mediator.notify(self.event, value)


class BookingMediator:
    def __init__(self, model):
        self._model = model
        self._history: list[Snapshot] = []

    def notify(self, event, value=None):
        current = self._model.form
        if event == "undo":
            if not self._history:
                return "История пуста"
            self._model.restore(self._history.pop())
        elif event in ("mode", "channel", "promo", "bags"):
            previous = self._model.snapshot()
            changes = {"trip": replace(current.trip, bags=value)} if event == "bags" else {
                event: value
            }
            if event == "mode" and value not in RATES:
                raise ValueError("Неизвестный тариф")
            if event == "channel" and value not in BOOKING_FEE:
                raise ValueError("Неизвестный канал")
            self._model.update(**changes)
            self._history.append(previous)
        elif event != "quote":
            raise ValueError("Неизвестное событие")
        form = self._model.form
        bill = calculate(form.trip, form.mode, form.channel, form.promo)
        return (f"{form.mode}/{form.channel}, багаж {form.trip.bags}, "
                f"скидка {'да' if form.promo else 'нет'} — {rub(bill.total)}")


def main():
    parser = trip_parser("Форма бронирования с отменой")
    parser.add_argument("--start", choices=RATES, default="taxi")
    parser.add_argument("--select", choices=RATES, default="shuttle")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        mediator = BookingMediator(BookingModel(Form(trip, mode=args.start)))
        for name, event, value in (
            ("Старт", "quote", None), ("Новый тариф", "mode", args.select),
            ("Онлайн", "channel", "web"), ("Промокод", "promo", True),
            ("Отмена скидки", "undo", None), ("Отмена канала", "undo", None),
            ("Отмена тарифа", "undo", None), ("Ещё отмена", "undo", None),
        ):
            try:
                print(f"{name}: {Control(mediator, event).trigger(value)}")
            except ValueError as error:
                print(f"{name}: отказ — {error}")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

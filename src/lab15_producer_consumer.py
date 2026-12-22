from dataclasses import dataclass, replace
from queue import Queue
from threading import Thread

from journey import BOOKING_FEE, RATES, Journey, calculate, rub
from journey import trip_from, trip_parser


@dataclass(frozen=True)
class Job:
    index: int
    label: str
    trip: Journey
    mode: str
    channel: str


@dataclass(frozen=True)
class Result:
    job: Job
    cents: int | None
    error: str | None = None


class Producer:
    def __init__(self, pending, workers):
        self._pending = pending
        self._workers = workers

    def submit(self, jobs):
        try:
            for job in jobs:
                self._pending.put(job)
        finally:
            for _ in range(self._workers):
                self._pending.put(None)


class Consumer:
    def __init__(self, pending, results):
        self._pending = pending
        self._results = results

    def run(self):
        while True:
            job = self._pending.get()
            try:
                if job is None:
                    return
                try:
                    bill = calculate(job.trip, job.mode, job.channel)
                    self._results.put(Result(job, bill.total))
                except (ValueError, KeyError) as error:
                    self._results.put(Result(job, None, str(error)))
            finally:
                self._pending.task_done()


def compare(jobs, workers):
    pending, results = Queue(maxsize=3), Queue()
    threads = [Thread(target=Consumer(pending, results).run,
                      name=f"fare-{i + 1}") for i in range(workers)]
    for thread in threads:
        thread.start()
    Producer(pending, workers).submit(jobs)
    pending.join()
    for thread in threads:
        thread.join()
    completed = [results.get_nowait() for _ in jobs]
    return sorted(completed, key=lambda result: result.job.index)


def make_jobs(trip):
    scenarios = [("исходный", trip), ("большая группа", replace(trip, passengers=6))]
    rows = [(label, request, mode, channel) for label, request in scenarios
            for mode in RATES for channel in BOOKING_FEE]
    return [Job(index, *row) for index, row in enumerate(rows, 1)]


def main():
    parser = trip_parser("Пакетный расчёт предложений")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    try:
        jobs = make_jobs(trip_from(args))
    except ValueError as error:
        parser.error(str(error))
    results = compare(jobs, args.workers)
    for result in results:
        job = result.job
        value = rub(result.cents) if result.cents is not None else result.error
        print(f"{job.index:02d} {job.label}, {job.mode}/{job.channel}: {value}")
    successes = sum(result.cents is not None for result in results)
    print(f"Потоков: {args.workers}. Успешно: {successes}, ошибок: {len(jobs) - successes}")


if __name__ == "__main__":
    main()

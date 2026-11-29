"""Simulated nightly billing run that pushes its metrics to a Pushgateway"""

import os
import random
import time

from prometheus_client import CollectorRegistry, Gauge, push_to_gateway

PUSHGATEWAY_URL = os.environ.get("PUSHGATEWAY_URL", "localhost:9091")
INTERVAL_SECONDS = int(os.environ.get("RUN_INTERVAL_SECONDS", "60"))
FAILURE_RATE = float(os.environ.get("FAILURE_RATE", "0"))
JOB_NAME = "billing_nightly"

registry = CollectorRegistry()

last_run_invoices = Gauge(
    "billing_last_run_invoices",
    "Number of invoices produced by the last billing run.",
    registry=registry,
)
last_run_errors = Gauge(
    "billing_last_run_errors",
    "Number of customer records that failed in the last billing run.",
    registry=registry,
)
last_run_duration = Gauge(
    "billing_last_run_duration_seconds",
    "Duration of the last billing run in seconds.",
    registry=registry,
)
last_success = Gauge(
    "billing_last_success_timestamp_seconds",
    "Unix time of the last successful billing run.",
    registry=registry,
)


def run_billing():
    """Simulate one billing run and return (invoices, errors)."""
    customers = random.randint(800, 1200)
    time.sleep(random.uniform(2, 6))  # to pretend to work for a few seconds
    if random.random() < FAILURE_RATE:
        raise RuntimeError("simulated billing failure")
    errors = random.randint(0, 5)
    return customers - errors, errors


def push_metrics():
    """Push the registry; a monitoring problem must never stop the billing"""
    try:
        push_to_gateway(PUSHGATEWAY_URL, job=JOB_NAME, registry=registry)
    except OSError as exc:
        print(f"Push failed: {exc}", flush=True)


def main():
    while True:
        start = time.monotonic()
        try:
            invoices, errors = run_billing()
        except RuntimeError as exc:
            # Failed run: record its duration and push, but NOT a new success time.
            last_run_duration.set(time.monotonic() - start)
            push_metrics()
            print(f"Run failed: {exc}", flush=True)
            time.sleep(INTERVAL_SECONDS)
            continue
        duration = time.monotonic() - start

        last_run_invoices.set(invoices)
        last_run_errors.set(errors)
        last_run_duration.set(duration)
        last_success.set_to_current_time()

        push_metrics()

        print(
            f"Run done: {invoices} invoices, {errors} errors, {duration:.1f}s",
            flush=True,
        )
        time.sleep(INTERVAL_SECONDS)  # Sleeps between every run


if __name__ == "__main__":
    main()

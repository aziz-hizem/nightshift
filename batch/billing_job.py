from prometheus_client import CollectorRegistry, Gauge, push_to_gateway


registry = CollectorRegistry()

invoices = Gauge (
    "billing_last_run_invoices",
    "Number of invoices produced by the last billing run.",
    registry=registry,
)

invoices.set(999)   #1043 Factures

push_to_gateway("localhost:9091", job="billing_nightly", registry=registry)
print("Pushed")



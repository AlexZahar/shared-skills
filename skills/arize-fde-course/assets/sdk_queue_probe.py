import argparse
from threading import Event

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult


class HeldExporter(SpanExporter):
    def __init__(self):
        self.started = Event()
        self.release = Event()
        self.names = []

    def export(self, spans):
        self.started.set()
        if not self.release.wait(10):
            return SpanExportResult.FAILURE
        self.names.extend(span.name for span in spans)
        return SpanExportResult.SUCCESS


def main():
    parser = argparse.ArgumentParser(description="Observe SDK queue loss without network calls")
    parser.add_argument("queue_size", type=int)
    args = parser.parse_args()
    if args.queue_size < 1:
        parser.error("queue_size must be positive")

    exporter = HeldExporter()
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(
        exporter,
        max_queue_size=args.queue_size,
        max_export_batch_size=1,
        schedule_delay_millis=2000,
    ))
    tracer = provider.get_tracer("sdk-queue-exercise")
    try:
        with tracer.start_as_current_span("in_flight"):
            pass
        assert exporter.started.wait(5), "Exporter did not start"
        for number in range(10):
            with tracer.start_as_current_span(f"burst_{number}"):
                pass
        exporter.release.set()
        assert provider.force_flush(timeout_millis=5000), "Flush did not complete"
        sent = len(exporter.names)
        assert sent == 1 + min(args.queue_size, 10), "Unexpected queue behavior; inspect this SDK version"
        print(f"created=11 exported={sent} missing={11 - sent} queue_size={args.queue_size}")
    finally:
        exporter.release.set()
        provider.shutdown()


if __name__ == "__main__":
    main()

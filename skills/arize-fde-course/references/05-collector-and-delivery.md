# 5. Follow a trace through a collector

**Time:** 2 hours 30 minutes, including notes. **Outcome:** observe SDK queue loss and recovery, configure your collector, prove delivery and distinguish recovery from guaranteed delivery.

## Why now and prerequisites

You can explain the spans from [manual instrumentation](03-manual-instrumentation.md). Now follow the same data after it leaves the process. Use your own workspace, the `fde-auto` project, Docker with Compose, and the app that calls `load_dotenv()` before `register()`. Stop after 15 minutes of a setup blocker and bring the error to the onboarding owner.

Check `docker ps` for existing services using host ports 14317 or 18888 before starting this lab. Do not stop an unrelated service. If you choose other host ports, update every local app/probe endpoint and metrics URL consistently, including Module 6's fixture; the container receiver port stays 4317.

Three concepts:

- **Receiver:** accepts telemetry into the collector.
- **Processor:** changes, limits or groups telemetry before export.
- **Exporter:** sends telemetry to a destination, with its own credentials and optional queue/retries.

The app's BatchSpanProcessor (BSP) holds finished spans in app memory. The collector's exporter queue is a different buffer in another process. Neither memory buffer survives its process disappearing.

## Try it

### 1. Fill the application SDK queue, then fix it — 30 minutes

Copy the provided [SDK queue fixture](../assets/sdk_queue_probe.py) into your exercise repository. It blocks a local exporter while ten finished spans queue behind one in-flight span. It makes no network or model call. Predict what fits, then run:

```bash
uv run python sdk_queue_probe.py 2
uv run python sdk_queue_probe.py 32
```

The pinned SDK exports 3 of 11 spans with the small queue and all 11 with the larger queue. Explain why flushing cannot recover spans already dropped. This is a controlled saturation experiment, not a production sizing recommendation or proof of backend delivery.

Locate four settings in the fixture and SDK docs: maximum queue size, maximum export batch size, scheduled delay and export timeout. The batch size must fit inside the queue. A scheduled delay controls batching; a timeout belongs to a particular operation and is not an end-to-end delivery guarantee. The fixture's barrier makes overload reproducible without assuming an arbitrary live burst must overflow.

Keep the created/exported/missing counts. Now follow the separate collector queue.

### 2. Separate the app and backend endpoints — 10 minutes

Before editing, predict which endpoint the app uses and which endpoint the collector uses. Keep credentials in your ignored `.env`. Obtain your workspace's **OTLP gRPC ingest host and port**, then set `BACKEND_OTLP_GRPC_ENDPOINT` to that exact `host:port`. Keep your existing `ARIZE_SPACE_ID` and `ARIZE_API_KEY`. Do not paste their values into notes.

Replace the existing app endpoint in `.env` with `ARIZE_COLLECTOR_ENDPOINT=http://localhost:14317`; do not append a second definition. Keep this route for the remaining modules and keep the collector running. Only Module 7 temporarily adds a second backend; AX remains the destination for later work. That value must never become the collector's backend endpoint. Keep `register(project_name="fde-auto")`; the resource carries the project name while the collector exporter supplies backend authentication.

### 3. Wire your own collector — 25 minutes

Create `collector/collector.yaml`. Explain the path through this configuration before starting it:

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
processors:
  memory_limiter:
    check_interval: 1s
    limit_mib: 256
    spike_limit_mib: 64
  batch:
    timeout: 1s
    send_batch_size: 64
    send_batch_max_size: 128
exporters:
  otlp_grpc/arize:
    endpoint: ${env:BACKEND_OTLP_GRPC_ENDPOINT}
    tls:
      insecure: false
    headers:
      arize-space-id: ${env:ARIZE_SPACE_ID}
      arize-api-key: ${env:ARIZE_API_KEY}
    timeout: 2s
    sending_queue:
      enabled: true
      num_consumers: 1
      queue_size: 32
    retry_on_failure:
      enabled: true
      initial_interval: 1s
      max_interval: 5s
      max_elapsed_time: 20s
service:
  telemetry:
    metrics:
      readers:
        - pull:
            exporter:
              prometheus:
                host: 0.0.0.0
                port: 8888
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp_grpc/arize]
```

`memory_limiter` goes first so overload can be refused early. `batch` groups what remains. Batch sizes count spans; the exporter queue defaults to counting requests, so `32` does not mean 32 spans. These small values make a lab observable; they are not production sizing guidance. See the tagged [batch](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.164.0/processor/batchprocessor/README.md) and [queue/retry](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.164.0/exporter/exporterhelper/README.md) references.

Create `compose.yaml` beside `app.py`:

```yaml
services:
  otel-collector:
    image: otel/opentelemetry-collector-contrib:0.164.0
    command: ["--config=/etc/otelcol-contrib/config.yaml"]
    mem_limit: 512m
    ports:
      - "127.0.0.1:14317:4317"
      - "127.0.0.1:18888:8888"
    environment:
      BACKEND_OTLP_GRPC_ENDPOINT: ${BACKEND_OTLP_GRPC_ENDPOINT:?set backend endpoint}
      ARIZE_SPACE_ID: ${ARIZE_SPACE_ID:?set space}
      ARIZE_API_KEY: ${ARIZE_API_KEY:?set key}
      GOMEMLIMIT: 200MiB
    volumes:
      - ./collector/collector.yaml:/etc/otelcol-contrib/config.yaml:ro
```

The host ports stay local; the backend uses TLS. The [0.164.0 release](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.164.0) fixes the component vocabulary used here. Do not substitute `latest` during this exercise.

### 4. Validate and show delivery — 25 minutes

```bash
docker compose config --quiet
docker compose run --rm --no-deps otel-collector validate --config=/etc/otelcol-contrib/config.yaml
docker compose up -d
```

Create `delivery_probe.py` beside `app.py`. It isolates delivery from LLM behavior:

```python
from arize.otel import register
from dotenv import load_dotenv

load_dotenv()
provider = register(project_name="fde-auto", endpoint="http://localhost:14317")
app_tracer = provider.get_tracer(__name__)
with app_tracer.start_as_current_span("delivery_probe") as root:
    for number in range(3):
        with app_tracer.start_as_current_span(f"probe_{number}"):
            pass
    print(f"trace_id={root.get_span_context().trace_id:032x}")
flushed = provider.force_flush()
provider.shutdown()
assert flushed, "The local exporter did not flush"
```

Run `uv run python delivery_probe.py`. Find its four spans in Arize. Then run the app once through the same local route:

```bash
ARIZE_COLLECTOR_ENDPOINT=http://localhost:14317 uv run python app.py
```

Send one ordinary request and exit normally. Confirm the banner points locally. Keep the trace ID and inspect that trace in Arize.

Before and after another run, read:

```bash
curl -fsS http://localhost:18888/metrics | grep -E '^otelcol_(receiver_accepted_spans|exporter_(sent_spans|send_failed_spans|enqueue_failed_spans|queue_size))'
```

Look for accepted and sent count increases for the intended receiver/exporter. Read labels rather than adding unrelated series. A failure series may be absent before any failure. A queue of zero can mean a request is already in flight; it does not prove delivery. Counters reset when the container is recreated. Use the backend trace as independent evidence.

### 5. Break only the destination, then recover — 25 minutes

Predict what the user of the app will notice. Temporarily replace the collector's destination with a closed local port:

```bash
BACKEND_OTLP_GRPC_ENDPOINT=127.0.0.1:1 docker compose up -d
uv run python delivery_probe.py
```

Inspect metrics and `docker compose logs --tail=30 otel-collector`. Allow about 30 seconds for this short retry budget. Look for accepted telemetry without successful export, followed by failed-send evidence. The probe can flush to the receiver while the collector fails downstream. Stop generating traffic; more requests teach nothing here.

Restore the endpoint from `.env` with `docker compose up -d`. Rerun the probe and prove that its fresh trace arrives. Recreation discards this memory queue: you have shown restored delivery of fresh data, not rescue of the faulted batch. A finite retry budget and a finite queue cannot promise no loss.

### 6. Test a disk-backed queue across restart — 15 minutes

With the standard contrib image, add this top-level extension and include `file_storage/queue` in `service.extensions`:

```yaml
extensions:
  file_storage/queue:
    directory: /var/lib/otelcol/queue
    create_directory: true
```

Add `storage: file_storage/queue` under the Arize exporter's existing `sending_queue`. For this short test, set its retry `max_elapsed_time` to `60s`. Give the collector a Docker named volume at `/var/lib/otelcol`. The named volume must be writable by its process; for the isolated lab use service `user: "0:0"`, then restore the image's normal user afterward. Add a top-level `volumes: {collector_queue: {}}` and mount `collector_queue:/var/lib/otelcol` in the service.

Validate the changed configuration. Point the backend at the closed local port as before, send one probe, save its trace ID, and inspect queue/failure evidence. Recreate the collector with the working backend before the retry budget expires, preserving the named volume. Do not generate a replacement trace. Find the original trace in AX by its ID and export it; distinguish recovery of queued data from delivery of fresh data. If it is absent, record the timing, retry and storage evidence rather than claiming durability.

Do not use `docker compose down -v`: that deletes the queue volume. This test is limited to its configuration and timing; it is not a general no-loss guarantee. After recording the result, remove the storage reference, extension, volume mount and lab user override; restore the previous in-memory settings. Module 7's custom image does not include `file_storage`.

### 7. Draw and explain — 20 minutes

Draw app, SDK/BSP, collector and Arize. Label both endpoints, queues, credentials and project selection. Include the signal that exposed your fault. Keep the drawing for [privacy](06-privacy-and-filtering.md).

## Answer these three questions

1. Which component selected the project, and which supplied the outgoing credentials?
2. Why did the app continue working while telemetry failed, and which evidence identified the failing hop?
3. Why did the small SDK queue lose spans, and what did the collector recovery prove about loss and durability?

## What to note

Keep the SDK queue counts, drawing, image version, AX trace link/export, before/after collector counters and recovery evidence. Record one unresolved limitation.

**Done:** another FDE can follow your route and distinguish application success, receiver acceptance and backend delivery.

**Optional:** use the tagged [memory-limiter guidance](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.164.0/processor/memorylimiterprocessor/README.md) to identify what additional measurements production sizing would require.

Primary docs: [collector internal telemetry](https://opentelemetry.io/docs/collector/internal-telemetry/), [Arize collector patterns](https://arize.com/docs/ax/observe/tracing/configure/otel-collector-deployment-patterns). Configuration checking is separate from a completed live delivery test.

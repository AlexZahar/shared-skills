# 7. Prove AX filtering and parent repair with a reference pipeline

**Time:** 2 hours 30 minutes, including build time, questions and notes. **Outcome:** inspect AX traces and exports, use a temporary reference pipeline to prove a plain-filter orphan and its repaired parent, then return your collector to AX-only delivery.

## Why this comes here

Your own [collector](05-collector-and-delivery.md) receives the app's spans, and your [privacy rules](06-privacy-and-filtering.md) are tested. AX remains the course workspace for trace inspection, datasets, evaluators and experiments. In this chapter only, use Jaeger as a temporary local reference for the full branch while the AX branch changes. You edit the configuration, build the custom collector and verify the results. Save the three paired exports for the handover, then continue Modules 8–10 with AX-only delivery.

Three concepts matter:

- **Fan-out** sends received telemetry down more than one export path.
- **Filtering** removes records; ordinary filtering does not reconnect their children.
- **Remapping** changes a retained span's parent ID to a retained ancestor known to the processor. It does not recreate removed information or repair missing propagation.

Use fabricated data. Keep your collector's Arize endpoint and credentials from the previous module. Keep the app routed to that collector.

## 1. Add a temporary reference backend — 10 minutes

Add this service to your existing `compose.yaml`. Jaeger's ingest port stays inside Compose; only its local query port is published. Use the API exports below for comparison; AX is the UI you inspect:

```yaml
  jaeger:
    image: jaegertracing/jaeger:2.21.0
    ports:
      - "127.0.0.1:16687:16686"
```

If 16687 is occupied, choose a free host port and use it consistently below. Keep the collector's existing local ports. Add this exporter under `exporters:`:

```yaml
  otlp_grpc/jaeger:
    endpoint: jaeger:4317
    tls:
      insecure: true
```

This plaintext hop is local to the lab network; the existing backend exporter retains its workspace TLS settings.

## 2. Put privacy before the fork — 20 minutes

Add a forward connector:

```yaml
connectors:
  forward/fanout: {}
```

Keep your receiver, memory limiter, complete privacy processor, backend exporter and metrics configuration. Replace the single traces pipeline with these three under `service.pipelines`. Add `batch/full` and `batch/arize` processor definitions, each with `timeout: 1s`:

```yaml
traces/intake:
  receivers: [otlp]
  processors: [memory_limiter, transform/pii]
  exporters: [forward/fanout]
traces/full:
  receivers: [forward/fanout]
  processors: [batch/full]
  exporters: [otlp_grpc/jaeger]
traces/arize:
  receivers: [forward/fanout]
  processors: [batch/arize]
  exporters: [otlp_grpc/arize]
```

The intake processes content before both destinations receive it. The later Arize-only filter must not remove Jaeger's reference spans. Explain this path before running `docker compose config --quiet` and the collector's `validate` command from Module 5. Then run `docker compose up -d` followed by `docker compose restart otel-collector`. A mounted YAML change does not necessarily recreate or reload a running collector. Verify delivery to the new backend; `Running` alone is insufficient.

## 3. Establish the unfiltered reference — 20 minutes

Create `fanout_probe.py`. Use Module 5's imports, `load_dotenv()`, explicit local endpoint, `register(project_name="fde-auto")`, tracer and final flush/shutdown. Replace its span body with this shape:

```python
with app_tracer.start_as_current_span("request", openinference_span_kind="agent") as root:
    with app_tracer.start_as_current_span("framework_wrapper") as wrapper:
        with app_tracer.start_as_current_span("model_call", openinference_span_kind="llm") as model:
            model.set_input("Synthetic request; no model actually runs")
            model.set_output("Synthetic answer")
            model.set_attribute("sample.email", "student@example.com")
            model.add_event("synthetic", {"sample.card": "4111 1111 1111 1111"})
    with app_tracer.start_as_current_span("request_middleware"):
        pass
    print(f"trace_id={root.get_span_context().trace_id:032x}")
```

Print each span's ID and parent ID while assembling the probe. There are four spans. `framework_wrapper` and `request_middleware` deliberately have no OpenInference kind. Their ordinary OTel parent relationships still exist.

Run the probe. Find its trace in the AX UI and inspect its input/output, attributes and parent tree. AX should contain four spans, with `model_call` under `framework_wrapper`. Make `exports/`, then save the AX export and Jaeger reference export for the current trace:

```bash
ax spans export fde-auto --space 'YOUR_SPACE_ID' --trace-id 'YOUR_TRACE_ID' --stdout > exports/arize-full.json
curl -fsS 'http://localhost:16687/api/traces/YOUR_TRACE_ID' > exports/jaeger-full.json
```

Inspect the actual JSON shapes. Confirm that the Jaeger reference also contains four spans. Find the same model span ID, trace ID and parent ID in both. Verify the email attribute and card event are masked at both destinations. If the AX export omits events, check its Events UI; absence in that export proves nothing about masking. A collector's accepted counter alone is not backend delivery evidence.

## 4. Create and prove an orphan — 25 minutes

With the standard contrib image still selected, add:

```yaml
  filter/openinference:
    error_mode: propagate
    traces:
      span:
        - 'attributes["openinference.span.kind"] == nil'
```

Change only `traces/arize.processors` to `[filter/openinference, batch/arize]`. Validate, restart and send a **new trace**. Save separate `arize-plain.json` and `jaeger-plain.json` exports.

Predict the result first. Jaeger should retain all four spans. Arize should retain the AGENT root and LLM span. Its LLM `parent_id` still names the removed wrapper, so that parent ID is absent from Arize's retained span IDs. The UI may display this as a separate root or another incomplete tree; the IDs are the decisive check.

Do not reuse an old trace ID to represent another stage. Deduplication or updates can hide the comparison. Each new stage has new IDs; compare the same trace across its two destinations.

## 5. Build and configure the remapping collector — 35 minutes

The [Arize filter-remap processor](https://github.com/Arize-ai/filter-remap-processor/tree/cacf2d2ecae0fd6db62f92c07a9096dc78b5c5f6) is compiled into a custom collector. It is not a YAML plugin that the standard image can load. Build the pinned source in a separate sibling checkout:

```bash
git clone https://github.com/Arize-ai/filter-remap-processor.git ../fde-filter-remap-source
git -C ../fde-filter-remap-source checkout --detach cacf2d2ecae0fd6db62f92c07a9096dc78b5c5f6
docker build --build-arg TARGETARCH=arm64 -t fde-filter-remap:cacf2d2 ../fde-filter-remap-source
```

Use `arm64` for Apple Silicon or `amd64` for an Intel/AMD host. Count dependency-download/build delays in your time log; ask for help at the course's blocker threshold.

Change your collector service's image to `fde-filter-remap:cacf2d2`. Keep its explicit config command and volume path. This build uses collector components **0.150.0**, while the previous standard image uses **0.164.0**. Validate the whole configuration after the change. The custom build supports the OTLP gRPC exporters used here, but does not include the standard filter processor: remove the `filter/openinference` definition and replace it with:

```yaml
  filter_remap/openinference:
    max_trace_retention: 5s
    last_span_timeout: 1s
    num_traces: 100
    expected_average_spans_per_trace: 4
    drop_root_spans: false
    remap_orphaned_spans: false
    flush_on_shutdown: true
    traces:
      span:
        - 'attributes["openinference.span.kind"] == nil'
```

Change only the Arize branch to `[filter_remap/openinference, batch/arize]`. Validate using the new image before recreating the collector. The complete privacy processor remains before fan-out. Add a `health_check` extension with `endpoint: 0.0.0.0:13133`, and include it in `service.extensions`. The custom image checks this internal endpoint; no host health port is needed. Its stock manifest does not include `file_storage`: finish the earlier disk-queue exercise first and remove that extension/storage reference before this image switch, or build it explicitly into your custom distribution.

## 6. Verify the repaired parent — 20 minutes

Send a fresh probe after `docker compose up -d`. Allow several seconds: the processor buffers trace relationships before forwarding. Save `arize-remap.json` and `jaeger-remap.json`. Inspect the repaired trace in the AX UI, then verify the paired exports.

Jaeger should still show four original spans. Arize should show two; its retained `model_call.parent_id` must now equal its retained `request.span_id`. The model's trace/span IDs match across the two destinations; its parent differs. No removed wrapper content was recovered.

The one-second idle timeout and five-second maximum are small fixture values. A late parent, lost ancestor or spans split across collector instances can prevent the intended repair. The processor needs relationships available in its trace buffer. `remap_orphaned_spans: true` can turn an unknown-parent span into a root; it cannot discover a missing real ancestor. Keep this limitation separate from the successful fixture result.

## 7. Return to AX-only delivery — 10 minutes

Keep all six full/plain/remap exports and the configuration/image revision in ignored local evidence. The handover uses those saved comparisons; Jaeger is no longer needed for the remaining chapters.

Replace the three traces pipelines with this single pipeline under `service.pipelines`:

```yaml
traces:
  receivers: [otlp]
  processors: [memory_limiter, transform/pii, filter_remap/openinference, batch/arize]
  exporters: [otlp_grpc/arize]
```

Keep the pinned custom image, complete privacy processor, `filter_remap/openinference`, `batch/arize`, AX exporter, metrics configuration and `health_check` extension/service reference. Remove the unused `forward/fanout` connector, `otlp_grpc/jaeger` exporter and `batch/full` definition. Keep the application pointed at your own collector.

Run `docker compose config --quiet` and validate the whole configuration with the custom image, then restart `otel-collector`. Send a fresh synthetic probe. Confirm in AX UI and export that it still has two spans and the model parent equals the retained request span ID. Stop only the lab's reference service with `docker compose stop jaeger`, then remove its service definition from this Compose file.

Send one normal SE assistant request through your collector. Locate its trace in AX UI and with `ax`; inspect the retained input/output and parent IDs. Real app counts can differ from four/two. Keep this AX-only route running for [evaluation data](08-evaluation-data.md).

## Three checkpoint questions — 10 minutes

1. Which IDs prove that the plain filter created an orphan and the remapping processor reattached it?
2. Why must privacy run before fan-out while filtering runs only on the Arize branch?
3. Why can remapping not replace context propagation, and which missing or late information can prevent repair?

## What to note

Keep the configuration/image revision, three paired backend exports, span counts, model parent IDs, the final AX-only probe export, a real app AX trace link, buffering delay and one limitation. If an export hits its row limit, obtain complete data before checking for missing parents.

## Done

Show four spans in both unfiltered destinations, a four/two plain-filter comparison with an orphan, and a four/two remapped comparison with the model attached to the retained root. Use the saved paired exports to prove each result. Show the final AX-only probe and real SE telemetry arriving in AX through your collector. Startup logs, local-only sinks or a diagram alone do not complete the backend checks.

Sources: [pinned processor configuration](https://github.com/Arize-ai/filter-remap-processor/blob/cacf2d2ecae0fd6db62f92c07a9096dc78b5c5f6/README.md), [parent traversal implementation](https://github.com/Arize-ai/filter-remap-processor/blob/cacf2d2ecae0fd6db62f92c07a9096dc78b5c5f6/filterremapprocessor/trace.go), [Jaeger deployment](https://www.jaegertracing.io/docs/2.21/getting-started/).

# Local performance measurements

## Synthetic workload

`benchmarks/synthetic_pipeline.py` generates invented MGC prices and weekday windows in an isolated temporary directory. It imports the source, builds an evidence run and a paper replay, ingests the minute stream into a simulated monitor, reopens the monitor and calls the local chart routes. The supplied windows are benchmark fixtures. Read and restart times are medians of five measurements. Import, replay and ingestion are single measurements. Each chart output has a stable SHA-256 digest for parity comparisons.

```sh
.venv/bin/python benchmarks/synthetic_pipeline.py --sessions 20
.venv/bin/python benchmarks/synthetic_pipeline.py --sessions 60
```

## Baseline on 2026-11-10

macOS arm64, Python 3.12.7 and SQLite 3.45.3. Each session has 360 synthetic minutes.

| Operation | 7,200 minutes | 21,600 minutes |
| --- | ---: | ---: |
| Import and persist | 117 ms | 317 ms |
| Evidence replay and persist | 274 ms | 845 ms |
| Paper replay and persist | 279 ms | 852 ms |
| Monitor ingest | 10.20 s | 32.87 s |
| Monitor restart | 249 ms | 774 ms |
| Historical chart, first window | 49 ms | 145 ms |
| Historical chart, recent window | 45 ms | 143 ms |
| Monitor chart, recent window | 116 ms | 335 ms |

The larger run stored 15,904 historical evidence events and 20,224 monitor market events. Its baseline chart digests are:

- Historical first window `a2de1d4349eeb5ffadc49f02b95e23cf81eb32ef2b8bfac1f0a03b2f10ce581f`
- Historical recent window `6aa28e7e083562e04cb583abd69947f92490bf8cdc7cea66d460bc0cb52f37af`
- Monitor recent window `594c7214cab60b4adf18c84ca43357a80a40093e6495f5ba86d090bcdf078e88`

Chart time grew with journal length for fixed-width views, even when the requested historical window was at the beginning. Monitor restart replayed its whole applied prefix while holding a write transaction. Those are the first optimization targets. Live provider latency and strategy performance require authorized data.

## Bounded monitor projection

At 21,600 synthetic minutes the recent monitor chart median decreased from 335.1 ms to 11.7 ms. The output retained the baseline digest. The monitor chart counts actual analyzed primary closes before the earliest observation in view, then starts no later than the maximum configured span lifetime plus two bars. Recovery can make a much earlier source bar available within the view. The lower bound follows that observation and the upper bound follows the pinned applied cursor. The v9 fallback still scans the relevant full journal.

The 60-session simulated ingestion measurement moved from 32.87 s to 33.47 s after adding the indexes. These are single measurements and include SQLite commits per minute.

## Indexed historical projection and restart lock scope

On the same 21,600-minute workload, the first historical chart took 6.3 ms and the recent historical chart took 10.0 ms, compared with 144.9 and 143.1 ms in the baseline. The recent monitor chart took 11.8 ms. All three projection digests remained unchanged. Evidence replay and persistence measured 883.6 ms versus 845.3 ms before indexing. A historical backtest with carried positions still reads its earlier order prefix when the view might intersect an open bracket.

Restart reconstruction still processes the applied prefix when a process has no in-memory state. The concurrency test verified that another writer commits while reconstruction is paused. Benchmark restart times above precede that lock-scope change.

## Bounded recovery transactions

`.venv/bin/python benchmarks/synthetic_pipeline.py --sessions 60 --batch-size 256` processed 21,600 synthetic minutes in 4.36 s, versus 33.73 s for individual commits with the same chart indexes. Every chart digest and event count matched. The restart median was 801 ms with continuity validation and short read pages. Live ingestion still commits one frame at a time.

## Source verification during monitor restart

On 2026-11-11, the same 60-session/21,600-minute synthetic workload measured
4.519 s batched ingestion and 1.168 s restart after adding retained-frame
validation to reconstruction. The earlier restart measurement was approximately
0.8 s. Every historical/monitor chart projection digest was unchanged. Early
history, recent history and monitor projections measured 6.8, 9.5 and 12.6 ms.
These are single-run workload timings with five read/restart repetitions,
not real-market latency measurements. The extra restart work checks source
equivalence before feeding stored candles into the strategy.

## Economic release availability

Run `.venv/bin/python benchmarks/synthetic_economic_calendar.py` for 4,000
invented announcements, revisions and cancellations and 20,000 deterministic
point-in-time queries. On macOS arm64 and Python 3.12.7, the linear lookup
took 7.3090 s and the indexed lookup took 0.1113 s. Snapshot construction
increased from 0.0146 s to 0.0197 s. These are single measurements including
result hashing. Both runs returned 2,775 elevated assessments and SHA-256
`979455975fc118499147e448b22ee661e33b3ebd5a3ddc265c73862d59a5dba9`.

The index narrows the scan by release time and checks publication and
retirement within that slice. Actual times only replace the scheduled time
once known. The output preserves the snapshot's original event order.

## CSV import preparation

On 2026-12-20, the same invented fixture was run against the eager decoder at
`8824032` and the incremental decoder, using Python 3.12.7 on macOS arm64.
The fixture has 250 sessions of 600 minutes, with 150,000 rows and 10,468,652
source bytes. Both runs used the same benchmark script, interpreter and
dependency environment. The process printed the resolved importer path
for each run to confirm the source checkout.

```sh
.venv/bin/python benchmarks/synthetic_import.py --sessions 250 --minutes 600 --repetitions 3
```

Compare against the committed baseline by extracting `git archive 8824032 src`
into a temporary directory and running the same command with `PYTHONPATH`
set to that directory's `src`. Verify that `aurum.market_data.__file__` points
to the intended source before each run.

| Operation | Baseline median time | Incremental median time | Baseline peak Python allocation | Incremental peak Python allocation |
| --- | ---: | ---: | ---: | ---: |
| Decode and consume CSV rows | 87.5 ms | 93.7 ms | 52,344,149 bytes | 43,723 bytes |
| Prepare normalized dataset | 1,014 ms | 958 ms | 97,207,643 bytes | 57,727,664 bytes |

Time and memory are medians of separate groups of three calls after a warmup.
Timing runs without tracing. Memory uses `tracemalloc` to count Python
allocations made during each call. The decode input is already resident when
that phase begins. Dataset preparation includes reading the source and
normalizing rows. Fixture generation, result hashing and SQLite persistence
are outside the measurement. Process RSS and native allocations were not
measured. The main observed gain is 40.6% lower peak Python allocations for
preparation. Timing differences on this machine are descriptive.

Row count and raw byte length matched. Both runs verified preservation of the
input, and these fields matched across versions:

- Raw SHA-256 `63733cc440160ee933ece7382a584153952f8caebf19626e4030632324f14393`
- Dataset ID `72dbef4638b91ee92bc0afb5e88db8755bd8fecc693768fb77eb394c178c5b24`
- Normalized candle SHA-256 `a8c956d88e5b7e8dacfbb409a3aa2ef254c3716bc30d8015530a452c755b171c`

Preparation still holds raw bytes and normalized rows in memory. Choose
bounded export windows until representative authorized inputs justify
broader changes to storage or validation.

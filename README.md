# AURUM

AURUM is a paper-only research project for COMEX Micro Gold futures. This checkpoint supports local, calendar-validated import and chronological replay of historical 1-minute OHLCV for one dated contract per dataset.

Start with the [Databento and Telegram setup guide](docs/SETUP.md) for the exact
inputs needed from you, a small historical export and read-only bot inspection.

## Protect private files

Run `python3 scripts/check_privacy.py` from the repository root to review
the current Git index locally. See [the privacy check](docs/PRIVACY.md)
for its scope and limits. Keep credentials and private exports out of Git.

## Install

For the local container service workflow, see [operations](docs/OPERATIONS.md).

For full finalized research integrity, run `aurum --db data/aurum.sqlite verify-run RUN_ID`.
It reconstructs the original structure, evidence, strategy or paper backtest
through the shared engine and compares every saved event, trade and summary.
Use `verify-store --verify-research` or `backup OUTPUT --verify-research` for
the same opt-in journal checks alongside source normalization. These are
full-run integrity operations, separate from held-out configuration selection.
They do not establish a strategy advantage or reconstruct separate analysis,
monitor or forward-paper journals. Unsupported original versions stop the audit.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
mkdir -p data
```

## Import and replay

`import-databento-csv` accepts single-contract `ohlcv-1m` exports created with
`pretty_ts=True`, `pretty_px=True` and `map_symbols=True`. Use UTC source time,
the dated AURUM contract, a reviewed calendar and the usual import flags.
Prices must have the nine decimal places produced by this export mode.
The importer validates the raw MGC month/year symbol, publisher and instrument
identity and retains the original CSV bytes for integrity reproduction.
Vendor interval timestamps follow received-trade aggregation. Missing records
stay missing and keep the ordinary replay gate in place.
[Databento CSV export](https://databento.com/docs/api-historical/helpers?lang=python) ·
[Databento OHLCV conventions](https://databento.com/docs/schemas/ohlcv)

Provide an authorized UTF-8 CSV with this exact header.

```csv
timestamp,contract,open,high,low,close,volume
```

Use a dated identifier such as `MGC-2025-04` in every row. Export unadjusted prices for that contract. Prices must be multiples of USD 0.10 and volume must be an integer contract count. Set the IANA source timezone and indicate whether the timestamp labels the candle open or close. Explicit offsets must agree with the source timezone. Local timestamps during a repeated clock hour require an explicit offset.

Install `.[dev,parquet]` to enable `import-parquet`. Use the same columns and import flags. Parquet accepts native minute timestamps and numeric OHLCV, with the same validation as CSV. Use `import-https URL --format csv` or `--format parquet` for an authorized endpoint that serves this schema. Pass an environment variable name with `--token-env` if a bearer token is required. The raw response is preserved and only its origin enters endpoint provenance.

Supply a JSON snapshot of the applicable MGC trading windows. For real data, review the effective exchange schedule and record its source and revision. A session can open the previous evening and belong to the following exchange trade date. [CME Globex Reference Guide](https://www.cmegroup.com/content/dam/cmegroup/globex/files/GlobexRefGd.pdf) · [CME trading hours and holiday schedules](https://www.cmegroup.com/trading-hours.html)

Use `schema_version: 2` for new snapshots. Set `coverage` to the expected export period and include the full open windows for each intersecting session, even when they extend beyond coverage. Enter `trade_date` as assigned by the exchange. Use ISO timestamps with explicit offsets. All intervals include their start and exclude their end. Omit closed periods and use separate windows around a halt in the same session. For an early close, end the last window at that close. The importer expects one bar per open minute inside coverage and preserves the full session boundaries in provenance.

This **synthetic schema example** covers two minutes of a full session.

```json
{
  "schema_version": 2,
  "instrument": "MGC",
  "source": "synthetic schema example",
  "version": "example-revision-1",
  "coverage": {"start": "2025-03-10T13:00:00Z", "end": "2025-03-10T13:02:00Z"},
  "sessions": [{
    "trade_date": "2025-03-10",
    "windows": [{"start": "2025-03-09T17:00:00-05:00", "end": "2025-03-10T16:00:00-05:00"}]
  }]
}
```

```sh
.venv/bin/aurum --db data/aurum.sqlite import-csv data/mgc.csv \
  --calendar data/schedule.json --provider 'your authorized source' \
  --contract MGC-2025-04 --source-timezone UTC --timestamp-label open \
  --data-kind historical --price-basis unadjusted
.venv/bin/aurum --db data/aurum.sqlite inspect DATASET_ID
.venv/bin/aurum --db data/aurum.sqlite trade-prints TRADE_DATASET_ID --limit 20
.venv/bin/aurum --db data/aurum.sqlite reconcile-datasets PRIMARY_ID COMPARISON_ID
.venv/bin/aurum --db data/aurum.sqlite replay DATASET_ID
.venv/bin/aurum --db data/aurum.sqlite aggregate DATASET_ID --timeframe 5m --timeframe 1d
.venv/bin/aurum --db data/aurum.sqlite structure DATASET_ID --break-mode close
.venv/bin/aurum --db data/aurum.sqlite structure DATASET_ID --evidence --min-gap-ticks 2
.venv/bin/aurum --db data/aurum.sqlite structure-events RUN_ID
.venv/bin/aurum --db data/aurum.sqlite strategy DATASET_ID --variant sweep_mss_ifvg
.venv/bin/aurum --db data/aurum.sqlite strategy-events RUN_ID
.venv/bin/aurum --db data/aurum.sqlite backtest DATASET_ID --variant sweep_mss_ifvg
.venv/bin/aurum --db data/aurum.sqlite backtest-events RUN_ID
.venv/bin/aurum --db data/aurum.sqlite backtest-summary RUN_ID
.venv/bin/aurum --db data/aurum.sqlite compare-intrabar STOP_FIRST_RUN_ID ORDERED_PRINT_RUN_ID
.venv/bin/aurum --db data/aurum.sqlite validate RUN_A RUN_B \
  --validation-start 2025-04-01T00:00Z --holdout-start 2025-07-01T00:00Z
.venv/bin/aurum --db data/aurum.sqlite parameter-sensitivity VALIDATION_ID BASELINE_RUN_ID \
  --factor minimum_gap_ticks
.venv/bin/aurum --db data/aurum.sqlite matched-control VALIDATION_ID MSS_RUN_ID \
  --replications 30 --strata session_direction --seed 42
.venv/bin/aurum --db data/aurum.sqlite monte-carlo --paths 1000 --trades 1000
.venv/bin/aurum --db data/aurum.sqlite account data/paper-ledger.json \
  --calendar data/account-schedule.json --phase funded
.venv/bin/aurum --db data/aurum.sqlite report REPORT_ID
.venv/bin/aurum --db data/aurum.sqlite contracts data/contract-catalog.json \
  --as-of 2025-03-10T13:00Z --current MGC-2025-04
.venv/bin/aurum --db data/aurum.sqlite continuous data/series-plan.json
.venv/bin/aurum --db data/aurum.sqlite continuous-bars REPORT_ID
.venv/bin/aurum --db data/aurum.sqlite monitor-replay DATASET_ID
.venv/bin/aurum --db data/aurum.sqlite monitor-status MONITOR_ID
.venv/bin/aurum --db data/aurum.sqlite monitor-events MONITOR_ID
.venv/bin/aurum --db data/aurum.sqlite monitor-alerts MONITOR_ID
```

Import reports a stable dataset ID and any quality findings. Replay emits one JSON object per completed bar with UTC `opened_at` and `available_at` fields. Prices in replay are integer ticks. Dated snapshots add a `trade_date` to each replay event. Legacy snapshots with a top-level `windows` array continue to import and replay with their original IDs and event shape. A missing expected minute is preserved as a quality incident and prevents replay. Invalid prices, duplicate candles, mixed contracts, and rows outside open windows reject the import. Out-of-order rows are sorted and reported. Use `--data-kind synthetic` for generated fixtures.

For a normalized authorized trade export, use `import-trades FILE.csv` with a reviewed dated calendar, provider, dated contract, source timezone, data kind and unadjusted price basis. The header is `timestamp,contract,sequence,price,size`. Timestamps identify execution instants with up to nine fractional digits. The sequence must be a unique nonnegative integer for the export. AURUM retains the source bytes and normalized prints, then derives minute OHLC from chronological prices and sums size. Missing scheduled minutes continue to block research replay. The print reader supports an inclusive `--start`, exclusive `--end` and a paired `--after-timestamp` and `--after-sequence` cursor.

Use `import-quotes FILE.csv` with the same source flags for best bid and ask observations. Its header is `observed_at,contract,sequence,bid,ask,bid_size,ask_size`. Use the source observation time and leave unknown sizes blank. Quote series remain separate from candle datasets. Use `quote-series` to inspect provenance and `quote-at SERIES_ID --at 2025-03-10T13:00:01Z --maximum-age-ms 1000` to inspect the most recent observation strictly before the requested instant within the same open window. The response labels stale or unavailable data. Use `spread-observations BACKTEST_RUN_ID QUOTE_SERIES_ID` to save quote coverage and spread distributions at qualified setup decisions, modeled entry opens and ordered bracket touches. Add `--quote-cost-proxy` to replace the recorded spread charge with half the quoted width at each reference for the paired subset with fresh quotes. This sensitivity calculation uses the same recorded fill prices, size, commission and slippage.

Dataset reconciliation compares two distinct imports for the same dated contract and data kind. It audits normalized UTC minute opens, both reviewed schedules and exact integer OHLCV values. Use `--start` and `--end` together to scope the comparison inside shared calendar coverage. Bounded discrepancy examples and source checksums are saved in the report. Inspect an incomplete import through reconciliation while its ordinary replay gate remains enforced.

Aggregation requires a dated calendar. Omit `--timeframe` to emit all supported intervals (5m, 15m, 1h, 4h and 1d). Intraday buckets start at each open window and restart after closures. When an open window ends inside a bucket, a complete shorter bar is emitted with `shortened: true`. Daily bars combine all open windows on the trade date. Every published aggregate contains all expected source minutes and is emitted at its scheduled close. Export boundaries do not shorten a bucket.

Structure replay defaults to 5m candles, 3-left/3-right internal pivots, 5-left/5-right external pivots and close-based breaks. Strict local extrema reject ties inside the pivot window. Use `--internal-pivot LEFT RIGHT`, `--external-pivot LEFT RIGHT` and `--break-mode` to run separate configurations. Break modes are `wick`, `close`, `buffered_close` and `displacement_close`. Volatility filters use the full window of earlier true ranges. The manifest records the exact configuration, versions and event count. Each event identifies its source and confirmation candles.

Add `--evidence` to include price-derived liquidity levels, sweeps, FVGs and IFVGs. Use `--min-gap-ticks` and `--inversion-closes` to compare gap definitions. Each event contains its source prices and availability. Liquidity levels are observable price proxies. OHLCV supplies an observation window for a sweep, so the output reports elapsed bars and seconds between observed timestamps.

Strategy replay stores paper setup transitions, contextual measurements, sizing and reasons a setup matched or failed. Variants include `mss`, `sweep_mss`, `mss_fvg`, `mss_ifvg`, `sweep_mss_fvg`, `sweep_mss_ifvg` and `sweep_mss_ifvg_htf`. Use `--session`, `--regime`, volatility bounds and `--minimum-score` for filtered experiments. The default gross cap is USD 50, with optional `--net-risk-cents` for an all-in cap. Choose `--target-mode structural` to use the closest favorable confirmed pivot. The experimental score has no calibrated probability interpretation.

Supply `--economic-calendar` only when you have a reviewed point-in-time snapshot. Its JSON fields are `source`, `version`, `coverage` with `start` and `end`, `coverage_known_at` and `events`. Each event has `event_id`, `title`, `scheduled_at`, `published_at` and optional `actual_at` plus `actual_known_at`. Use offset-bearing ISO timestamps. Use optional `supersedes` to replace an earlier announcement ID at the new publication time. A cancellation also sets `cancelled: true`. Set `coverage_complete: false` for partial sources, which can indicate elevated risk but leave other periods unknown. Without effective coverage, the calendar status is unknown. `--require-clear-event-risk` blocks signals unless the snapshot establishes clear coverage around the decision.

Install `.[calendar]` to normalize a reviewed local iCalendar capture with
`normalize-economic-ics FILE.ics`. Supply `--source`, UTC coverage with
`--start` and `--end`, one or more `--title-prefix` values and an explicit
`--data-kind`. Use `observed_publication` for a reviewed release source and
`synthetic` for fixtures. By default the capture is known at normalization
time. Supply `--observed-at` only for a preserved earlier capture. The output
is compatible with `--economic-calendar` and provider settings. It is a partial
snapshot that can flag known releases. BLS publishes an iCalendar covering many
scheduled releases, including releases of interest to this workflow.
[BLS iCalendar documentation](https://www.bls.gov/help/hlpiCAL.htm)

Use `compare-economic-ics` with the same source, scope, filters and data kind
to process 2–64 preserved copies of one publication. Repeat
`--capture OBSERVED_AT FILE.ics` in increasing order with offset-bearing
timestamps that include seconds. The output is a compatible partial snapshot
and lists every input checksum, parser version and observation time. An
existing UID keeps its identity through a title or time change. A missing UID
leaves its last observed schedule in place. Only an explicit
`STATUS:CANCELLED` for a known UID records a cancellation. Duplicate UIDs,
recurrence and inconsistent supplied sequence numbers on schedule changes
require source review. Keep the original files with their capture records.
[RFC 5545](https://www.rfc-editor.org/rfc/rfc5545.html)

Fetch a public publication explicitly with
`aurum capture-economic-calendar bea`, `bls` or `fed`. The original
`capture-economic-ics` name remains an alias. The
selected local store archives the exact bytes, official endpoint, checksum
and completed receipt time. Use `aurum economic-captures` to list receipts
and `aurum economic-capture-raw CAPTURE_ID` to review the original bytes.
Normalize a receipt with `aurum normalize-economic-captures CAPTURE_ID`
and the same `--start`, `--end` and `--title-prefix` options. Provide
multiple same-publisher IDs in increasing receipt order to compare captures.
The commands establish partial evidence and retain the actual receipt clocks.
In provider Settings, expand **Economic event risk** to preview archived
captures and copy the reviewed snapshot into the profile. Profile saving is
a separate action. `verify-store --verify-normalized` and verified backups
also check archived receipt metadata, raw checksums and source structure.

The Fed adapter captures the current **America/New_York calendar month** from
the official monthly HTML page. It uses only explicit release dates and times
in the FOMC section, including minutes, meetings and press conferences. Meeting
description date ranges do not become release timestamps. Monthly HTML omits
the timezone: the versioned New York interpretation is an inference checked
against official EST/EDT statement headers. Unknown times or changed layouts
fail closed. Review one Fed receipt at a time, keep `--start`/`--end` inside
its source month and use `--title-prefix FOMC`. It is partial scheduled-event
evidence, with availability beginning at actual receipt, not historical
publication dates. It does not establish actual release times, cancellations
or complete news coverage. Separate Fed captures cannot be merged as revisions
because the source has no stable event UID.
[Official Fed calendar](https://www.federalreserve.gov/newsevents/calendar.htm) ·
[Winter release header](https://www.federalreserve.gov/newsevents/pressreleases/monetary20260128a.htm) ·
[Summer release header](https://www.federalreserve.gov/newsevents/pressreleases/monetary20260916a.htm)

`verify-monitor MONITOR_ID` reconstructs saved monitor candles from retained
normalized WebSocket, replay or native Databento frame evidence. It checks the
dated contract, reviewed applied prefix, receipt and known application clocks,
and necessary execution-eligibility conditions in bounded pages. It is read-only.
Whole-store normalized checks and verified backups include these input audits.
Monitor restart verifies source evidence before rebuilding analysis; a mismatch
latches an integrity fault and suspends research alerts. The audit does not
reproduce detector-event journals or establish vendor entitlements. Legacy
unknown application clocks stay explicitly unknown.
[BLS iCalendar documentation](https://www.bls.gov/help/hlpiCAL.htm) ·
[BEA calendar subscription](https://www.bea.gov/news/schedule/icalendar)

`poll-economic-calendar bea` (or `bls`/`fed`) captures only when its durable cadence is due.
Add `--watch` for an explicitly running foreground worker. The default interval
is one hour; `--interval-seconds`, `--retry-seconds` and `--max-retry-seconds`
configure bounded cadence and exponential failure recovery. Restart retains the
next due time. Concurrent copies share a claim, and an interrupted claim becomes
uncertain after its lease. `--watch --max-attempts 1` stops after one due fetch.
Use `economic-pollers` and `economic-poll-attempts POLLER_ID` for stored health
and audit. Settings displays these states beside archived captures. Polling
preserves receipts for review; it does not adopt changes into a monitor or
establish complete event coverage. Verified backups audit the attempt journal.

Use `compose-economic-calendars A.json B.json --source "Reviewed US releases"`
to combine separately reviewed publications. Provide 2–16 original
snapshots with matching explicit source classes and distinct source names.
The combined snapshot retains each publication's coverage, normalized hash,
capture history and original event IDs. Rescheduling and cancellation remain
specific to the originating publication. The combined coverage is partial,
including inside the overlapping source windows. Keep the original snapshots
to reproduce the bundle.


Backtest replay accepts the strategy options and simulates a single position at a time. It uses the next eligible minute open after a signal, applies the structural bracket and rechecks sizing at the fill price. Use `--latency-minutes`, `--entry-timeout-minutes`, `--round-trip-spread-ticks`, `--commission-cents` and `--slippage-ticks` to set execution assumptions. It uses stop-first for ambiguous same-minute touches, adverse opening prices for stop gaps and the target price for favorable opening gaps. On a trade-print dataset, `--resolve-with-trade-prints` creates a separate run that uses the first ordered trade print crossing either bracket in a dual-touch minute. The audit includes the print timestamp and sequence. Modeled bracket prices, observation at minute close and costs retain the minute paper assumptions. The execution sensitivity report pairs the saved runs and quantifies the net difference attributable to dual-touch ordering across the unpartitioned replay. It flattens at scheduled window close unless `--carry-across-closures` is set. Backtest audit distinguishes forced end-of-data exits. The summary reports actual sample size, net returns and closed-trade equity drawdown.

Validation compares runs with the same input dataset, timeframe, cost profile and execution assumptions. Set the two UTC boundaries inside the observed dataset range before evaluating results. Use `--embargo-minutes` and `--minimum-selection-trades` to define eligibility. Only the selected candidate's holdout is reported. Candidate differences, walk-forward windows and uncertainty are recorded in the saved report. Use `parameter-sensitivity` for a set of saved candidates varying just one setting. The report contains only development and validation outcomes. For a subset, supply `--candidate` once per included run, including the baseline.

To stage the final evaluation, run `aurum validate RUN_ID ... --selection-only`
with the usual boundaries and options. The selection report reads only
completed outcomes from before the final boundary. When the plan is fixed,
run `aurum evaluate-holdout SELECTION_ID`. This starts paper execution flat
after the recorded embargo and uses qualified decisions from the selected
run's causal journal. The final report records each source decision and
modeled fill. The dashboard defaults to saving the pre-holdout selection and
offers a separate **Evaluate final holdout** form. The original combined
report remains available for comparing slices of existing full replays.

For a matched random control, choose a broader opportunity variant before inspecting holdout results. Build its backtest with the same settings as the reference except for the variant, such as `mss` in place of `sweep_mss_ifvg`. The control fits admission rates on development decisions, then replays all arms from flat after the holdout embargo. The comparison describes sampled structural opportunities on one shared period. Record the opportunity rule, strata and seed in the research plan before evaluation.

Monte Carlo defaults to the reference assumed win rates of 30%, 35%, 40%, 45%, 50% and 60%. Set `--mode block_bootstrap --backtest RUN_ID` to resample net backtest outcomes, or use `shuffle` with a trade count at or below the observed sample size. Simulated paths use a generic fixed floor at trade closes. They are conditional on the source and assumptions.

Reports separate unrestricted strategy paths, which continue through the full
horizon even after breach, from account outcomes stopped at the first breach.
The stopped account retains the crossing loss, including any floor overshoot.
Surviving accounts complete the configured horizon. Both use trade closes and
exclude intratrade equity fluctuations. Older saved reports lack the account
distributions; re-run their assumptions to create a version 2 report.

The account command models a separate $25K LucidFlex paper ledger. Supply a dated schedule adjusted for the provider's applicable closing cutoff and holidays. The ledger has `data_kind` (`synthetic` or `paper_marks`), `source`, `started_at` and chronological `actions`. A `mark` action uses `at`, `trade_date`, optional `closed_trade_nets_cents`, `unrealized_cents`, `open_micros` and `end_of_day`. The EOD mark must be flat and match the scheduled final close. `payout` actions use `at` and `gross_cents`. `activate_funded` uses `at` after a simulated pass. All action objects include `kind`.

Use `--consistency-bps 5000` for the evaluation add-on profile and supply an explicit `--daily-loss-cents` for a daily-loss scenario. Default marked-equity checks are a conservative research assumption. Add `--lucidflex-trades-per-session` to Monte Carlo for an EOD-trailing drawdown scenario using trade closes and the specified session grouping. See the [rule sources and assumptions](docs/VALIDATION.md).

The contract catalog JSON contains `source`, `version`, `data_kind`, `listings` and optional `activity`. A listing uses `contract`, `first_trade_at`, `last_trade_at` and `known_at`. An activity row uses `contract`, `period_start`, `period_end`, `available_at` and volume or open interest. Roll decisions use only comparable periods available at `--as-of`. Supply independently reviewed listing and expiry timestamps. [CME expiration calendar](https://www.cmegroup.com/tools-information/calendars/expiration-calendar.html)

A continuous plan contains `basis` (`unadjusted` or `forward_adjusted`) and ordered `segments` with `dataset_id`, `start` and `end`. Forward adjustment requires `reference_open` for each successor, identifying a completed overlapping minute before the switch. Source calendars and provenance must be compatible. Output separates research OHLC from the dated unadjusted source candle. The Reports workspace can create rollover assessments and continuous plans from reviewed JSON. Its continuous preview keeps dated and research closes in separate columns. The REST route `/api/reports/REPORT_ID/continuous-bars` accepts a bounded limit and optional half-open UTC `start` and `end`.

Install `.[stream]` for `monitor WSS_URL --calendar SCHEDULE --contract MGC-YYYY-MM --source NAME --feed-status real_time`. Use the status supplied by the authorized provider. The normalized JSON frame has `event: candle_closed`, `contract`, `opened_at`, integer OHLC fields with the `_ticks` suffix and integer `volume`. An optional `source_status` must match the feed configuration. Pass a token variable name with `--token-env` when needed. The reviewed coverage determines the first expected open minute. The stream preserves transport receipt time and records processing time after the SQLite write transaction starts. It can retry a held frame twice after a transient store lock. Recovered frames remain ineligible for new alerts or forward execution. Direct monitoring and monitor replay also accept `--economic-calendar` and `--require-clear-event-risk`. The provider profile form supports the same reviewed JSON snapshot and filter. For the exchange schedule, choose an imported dataset or supply a reviewed dated calendar JSON and explicit MGC contract. A standalone schedule lets you save a profile before importing any historical data. Each supplied snapshot is frozen into the monitor definition. Expired or missing coverage yields unknown risk. The monitor retains the source-close assessment and separately checks the configured clear-risk policy at actual observation. A late publication can suppress the alert and a new forward entry while preserving the recorded setup evidence.

The monitor retains pending and applied minutes and reconstructs its research state from durable data on restart. A gap can be filled by ordered arrivals or by an optional `--backfill-url` returning the normalized CSV schema for the requested `contract`, `start` and `end`. Recovered, delayed and simulated setups remain in the event journal. The in-app alert queue requires a fresh real-time close outside a known gap. A conflicting duplicate latches an integrity fault for the monitor run.

An explicitly started `deliver MONITOR_ID --channel telegram --destination-env AURUM_TELEGRAM_CHAT_ID --token-env AURUM_TELEGRAM_TOKEN` worker consumes eligible alerts. For Discord use `--channel discord --destination-env AURUM_DISCORD_WEBHOOK`. Add `--watch` for polling and `--quiet 22:00 07:00 --timezone Europe/Prague` for local quiet hours. Filters include score, session and severity. `delivery-status` reads attempts, and `cancel-delivery MONITOR_ID ALERT_ID` cancels queued or retrying deliveries.

See [the roadmap](docs/ROADMAP.md), [the architecture](docs/ARCHITECTURE.md), and [the handoff](docs/HANDOFF.md) for implementation status.

## Local research dashboard

Install the API extra, then start the API and frontend in separate terminals.

```sh
.venv/bin/python -m pip install -e '.[dev,parquet,stream,api]'
.venv/bin/aurum --db data/aurum.sqlite serve
```

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open [the local workspace](http://127.0.0.1:3000) or [the API schema](http://127.0.0.1:8765/docs). Import a dataset into the same database to populate the historical chart. Choose **Monitor journal** on the Market tab to view applied candles and their source classes from a configured monitor. Set the server-side `AURUM_API_BASE` if the API uses a different loopback port. For bearer authentication, pass `--token-env AURUM_API_TOKEN` to the API and set the same environment variable for both processes.

## Forward paper journal

Register a run against a configured monitor, then advance its applied journal. The registration captures the monitor cursor. Forward outcomes start with observations received after that checkpoint.

```sh
.venv/bin/aurum --db data/aurum.sqlite forward-start MONITOR_ID
.venv/bin/aurum --db data/aurum.sqlite forward-sync FORWARD_ID
.venv/bin/aurum --db data/aurum.sqlite forward-events FORWARD_ID
```

Use `forward-sync --watch` for a foreground paper consumer. A simulated monitor requires `forward-start --synthetic` and produces a labeled synthetic verification ledger.

Save a frozen period report from the processed journal. An optional
`--baseline-validation` must reference a compatible independent holdout saved
before registration.

```sh
.venv/bin/aurum --db data/aurum.sqlite forward-report FORWARD_ID --period weekly --trade-date 2025-03-10
```

Use `forward-sync FORWARD_ID --watch --auto-reports` to save completed reviewed
daily, weekly and monthly periods from the foreground worker. Weekly and
monthly publication requires reviewed schedule coverage into the next period.
Add `--notify-reports` to atomically queue each new publication for the existing
delivery worker. This is opt-in and uses that worker's destinations, quiet hours,
severity filters, rate limits and expiry. `notify-report REPORT_ID` queues an
already saved forward report once. Repeating either operation does not resend
the report to a destination already recorded in the delivery ledger.
The summary identifies source, synthetic versus observed paper data, trade dates,
actual completed outcomes, modeled net costs, coverage and uncertainty. Inspect
the linked report ID locally for its complete rules and execution assumptions.

## Runtime profiles

Real-time provider profiles can opt into developing-setup and withdrawal
notifications. The direct normalized/native commands accept `--lifecycle-alerts`.
The option is off by default. Same-close transitions collapse to the final
developing stage for each setup. Developing notices remain unconfirmed and
require fresh data and the configured economic-risk policy. Session/score
filters apply; an unknown developing score passes only a zero score threshold.
Withdrawals cancel queued developing deliveries and remain informational when
recovery discovers an invalidation. They disclose source class and observation
time and follow severity, quiet hours, expiry and rate controls. Already accepted
or in-flight external messages cannot be recalled. No channel starts when a
profile is saved, and legacy profile/monitor identities remain unchanged when
this option stays disabled.

The native Databento minute worker can be launched explicitly after obtaining
authorized GLBX.MDP3 access. Install `.[databento]` or use the packaged worker.
Keep `DATABENTO_API_KEY` in the local environment. Confirm the dated contract,
vendor raw symbol and reviewed schedule before starting.

```sh
aurum --db data/aurum.sqlite monitor-databento \
  --calendar data/reviewed-schedule.json --contract MGC-YYYY-MM \
  --raw-symbol YOUR_VERIFIED_RAW_SYMBOL
```

The command consumes native `ohlcv-1m` records through the same monitor and
quality gates as normalized streaming. It recovers the next missing reviewed
minute through native intraday replay when it falls within the preceding 23
hours. Recovery bars are historical and cannot create fresh paper alerts or
new forward entries. A longer gap requires separately authorized historical
data. Missing no-trade minutes remain explicit gaps. The worker preserves DBN
record and symbol-mapping bytes. SDK behavior is tested offline with synthetic
records; production subscription timing and entitlements remain unverified.
Settings also saves native profiles with the verified raw symbol and an
`AURUM_` key-variable name, such as `AURUM_DATABENTO_API_KEY`. Launch the saved
profile through `monitor-profile PROFILE_ID`. Saving and listing a profile
does not start a subscription. Legacy normalized profile identities remain
unchanged.

Email delivery uses the same durable preferences and attempt audit as other
channels. Set the recipient in `AURUM_EMAIL_TO`, an ASCII app password in
`AURUM_SMTP_PASSWORD`, and JSON in `AURUM_SMTP_SETTINGS` with `host`, `port`,
`username`, `sender` and `tls`. Select `starttls` for explicit TLS negotiation
or `implicit` for a TLS connection from the outset. The worker authenticates
only after TLS and certificate verification.

```sh
aurum --db data/aurum.sqlite deliver MONITOR_ID --channel email \
  --destination-env AURUM_EMAIL_TO --token-env AURUM_SMTP_PASSWORD \
  --smtp-env AURUM_SMTP_SETTINGS
```

Settings can save an email profile using those environment variable names.
The worker records a missing send acknowledgement as uncertain. An explicit
temporary SMTP rejection can retry under the configured delivery limits.

Use `monitor-economic-update MONITOR_ID --snapshot REVIEWED.json --reason TEXT`
to activate a reviewed calendar for an existing monitor. Use `--unavailable`
to record missing economic context. The command uses its current UTC clock.
It rejects activation at or before processed source and observation times.
Inspect the immutable history with `monitor-economic-updates MONITOR_ID`.
Snapshots require an explicit source classification. Source-candle context and
new alert or paper-entry checks each use the snapshot active at their own
clock. Restart uses the recorded activation history. A monitor with adopted
updates requires a matching economic history for historical baseline comparison.

The **Settings** tab saves provider and notification profiles. Set their
`AURUM_` environment variable values in the corresponding worker environment.
Use the command shown with the saved profile, or list profiles with
`aurum runtime-profiles`. The existing CLI flags remain available for an
independently supplied reviewed calendar or direct transport configuration.

## Local backups and integrity

Use a new output path on a local filesystem that supports hard links. The
backup is checked before publication, has private file permissions and includes
a SHA-256 digest in the command output. The snapshot contains original source
data. Handle it under the same access and licensing requirements as the store.

```sh
.venv/bin/aurum --db data/aurum.sqlite backup data/aurum-backup.sqlite --verify-normalized
.venv/bin/aurum --db data/aurum-backup.sqlite verify-store --full --verify-sources --verify-normalized
.venv/bin/aurum --db data/aurum-backup.sqlite verify-dataset DATASET_ID
.venv/bin/aurum --db data/aurum-backup.sqlite verify-quote-series SERIES_ID
```

For a restore rehearsal, point `--db` at the verified snapshot and inspect or
replay a known dataset before switching workers. Keep the original store for
comparison. The command uses the [SQLite Online Backup API](https://sqlite.org/backup.html).

`verify-dataset` rebuilds normalized candles and stored trade prints from the
preserved source with the original supported import and timezone versions.
It compares metadata, quality findings and exact normalized rows offline. An
accurately stored incomplete dataset can verify while remaining blocked for replay.
`verify-quote-series` applies the same source-reconstruction check to normalized
bid and ask observations. The optional whole-store audit checks every recorded
dataset and quote series. With `backup --verify-normalized`, the staged copy
must pass before it is published. The backup timeout applies to the SQLite copy.

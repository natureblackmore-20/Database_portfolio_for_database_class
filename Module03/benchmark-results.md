# Task 2 — Index benchmark results

Captured Python output: [`benchmark-results.txt`](benchmark-results.txt). Measurements are medians, in milliseconds, using Python's SQLite runtime 3.50.4 on this machine. Each dashboard state ran three times in the same connection; the date lookup was measured in five batches of 500 executions. The 60,000-order/240,000-line dataset was rebuilt from [`setup.sql`](setup.sql).

## Dashboard measurements

| Index state (cumulative) | Median ms | Plan result |
|---|---:|---|
| No benchmark indexes | 122.938 | `SCAN ol`; primary-key lookups for joined tables |
| `ix_orders_ordered_on` | 108.294 | Same plan as baseline; date index ignored |
| Plus `ix_orderline_order` | 1,150.882 | `SEARCH o` by date, then `SEARCH ol` by order ID |
| Plus `ix_orderline_product` | 1,092.958 | Same dashboard plan; product index not used |

The first date-index timing is about 12% lower, but the plan is unchanged and the observed difference is within normal timing/cache variability; the plan is the stronger evidence. Adding `ix_orderline_order` did change the plan, but made this broad aggregation about 9.4 times slower than the no-index run. It replaced a sequential scan of 240,000 lines with many index lookups for qualifying orders and their lines. An index can reduce rows visited and still cost more than a scan.

The product index is not useful to this dashboard because the plan reaches `product` through its integer primary key and does not filter `order_line` by `product_id`. A direct product filter does use it:

```text
SEARCH order_line USING COVERING INDEX ix_orderline_product (product_id=?)
```

## Single-day lookup

| State | Median per execution | Plan |
|---|---:|---|
| Before date index | 2.1512 ms | `SCAN o` |
| After date index | 0.1369 ms | `SEARCH o USING INDEX ix_orders_ordered_on (ordered_on=?)` |

This is approximately a 15.7× improvement in this run. The indexed lookup is selective, unlike the year-long dashboard filter.

When the indexed column is wrapped in a function, `date(ordered_on) = ...`, SQLite cannot make a selective search on the ordinary index. It reported `SCAN orders USING COVERING INDEX ix_orders_ordered_on`, which still walks the index rather than seeking to the matching date.

## Reproducibility and cautions

`bench.py` removes its benchmark indexes before and after the run. Timings are machine- and cache-dependent; rerun the script rather than treating these numbers as universal. A plan change explains the access path; timing measures the end-to-end outcome.

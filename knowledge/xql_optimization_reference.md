# XQL Optimization & Syntax Knowledge Base

## 1. XQL Architecture & Data Sources
- **Overview**: XQL (Cortex Query Language) is used in Palo Alto Networks Cortex XDR and Cortex XSIAM to query security data. It is not SQL, though it shares some function names.
- **Pipeline Structure**: Queries are built in stages separated by a pipe (`|`) character, typically starting with a data source:
  - `dataset`: Specifies a raw or structured dataset (`xdr_data` is the default if omitted and contains 1,000+ fields).
  - `preset`: Pre-packaged collections of `xdr_data` fields (e.g., `authentication_story`, `network_story`). Presets like `network_story` prioritize well-decorated, de-duplicated results over query speed; querying `dataset = xdr_data` directly with an explicit `event_type` or `dfe_labels` filter is often faster when full decoration is unnecessary.
  - `datamodel`: Queries the normalized Cortex Data Model (XDM) in Cortex XSIAM.

---

## 2. Core Optimization Principles (BigQuery Execution)

### Reducing Data Scanned & Processed
- **Early Filtering (`filter`)**: Placing `filter` stages immediately after the data source reduces the dataset size before downstream transformations or aggregations.
- **Precise Field Selection (`fields`)**: Using `fields` right after initial filtering selects only required columns. Omitting `fields` (or `SELECT *` equivalents) on wide tables like `xdr_data` increases data overhead, whereas unreferenced columns do not impact the query.
- **Timeframe Management**: Using the smallest practical `config timeframe` limits scanned data. For long windows (e.g., >30 days), BigQuery's unpublished optimization limits can degrade performance; splitting the query into smaller time segments and combining results (e.g., via `target`) can outperform a single long-running query.

### Minimizing Resource-Intensive Operations
- **`sort` and `limit`**: Sorting large result sets concentrates work on a single worker node and risks `Resources exceeded` errors. Pairing `sort` with `limit` controls output size (defaults: `1,000,000` for standard queries; `1,000` for basic XDM/XQL queries without other stages).
- **`dedup`**: Often triggers a self-join, making it expensive on large datasets like `xdr_data`. It should be avoided unless required, and preceded by `filter` and `fields` stages. `dedup` only supports numeric or string fields and does not preserve prior sort order.
- **`join` and `union`**: Both are resource-intensive on large datasets and do not preserve sort order (place `sort` after them). Filter and project `fields` in both the parent query and inner subqueries before combining, and prefer built-in XQL functions over `join` or lookups when possible.
- **Push Complex Operations Late**: Pushing regex evaluations and mathematical functions toward the end of the pipeline reduces the volume of rows they must process.
- **Stage Consolidation & Formatting**: Writing each stage on a separate line improves readability. Consolidating repetitive stages/functions and documenting logic with `//` or `/* */` comments keeps queries maintainable.

---

## 3. Efficient List, String, & Array Handling
- **List Filtering (`IN` / `NOT IN`)**: More efficient than chaining multiple `OR` or `AND` conditions. Works with integers and strings, and supports `*` wildcards for string values.
- **Array Functions**: `arraycreate()`, `arrayfilter()`, `arraydistinct()`, and `array_length()` handle array logic cleanly without repetitive boolean clauses.
- **Single vs. Triple Double Quotes**:
  - **Single Double Quotes (`"..."`)**: Treats strings literally; escape sequences (`\n`, `\t`) are not processed; `*` acts as a broad substring match anywhere in the string.
  - **Triple Double Quotes (`"""..."""`)**: Enables regex-style pattern matching (positional `*` wildcards) and escape sequence interpretation.

---

## 4. Key Stage & Function Reference

### Stage Rules
- **`config`**: Must be the very first stage; controls `timeframe` and `case_sensitive` (defaults to `false`).
- **`bin`**: Standalone stage for grouping by quantity (`bin <field> bins = <number>`, numeric field) or time (`bin <field> span = <time>`, date/timestamp field). Only supports `=` (no `and`/`or` operators).
- **`comp`**: Precedes aggregate functions (`count`, `count_distinct`, `sum`, `avg`, `min`, `max`, `earliest`, `latest`, `first`, `last`, `list`, `var`, `stddev_sample`) and scalable approximate aggregates (`approx_count`, `approx_top`). Drops `_time` and any fields not in the `by` clause or calculated columns. Setting `addrawdata = true` includes up to 50 defined fields and up to 100 events.
- **`windowcomp`**: Computes analytic functions over partitions (`by`) and order (`sort`); can be computationally heavy on large window frames.
- **`iploc` & `getrole`**: Enrichment stages; always filter and select fields beforehand.
- **`call`**: Executes a saved Query Library query; performance depends on the optimization of the called query.

### JSON Path Syntax & Extraction
- **Case Sensitivity**: JSON keys are strictly case-sensitive.
- **Regular Syntax vs. Syntactic Sugar (`->`)**:
  - **Object**: `json_extract(obj, "$.key")` ↔ `obj -> key{}`
  - **Scalar**: `json_extract_scalar(obj, "$.key")` ↔ `obj -> key` (always returns a string, or `NULL` for objects/arrays; convert numbers/booleans using `to_integer()`, `to_float()`, `to_number()`, or `to_boolean()`).
  - **Array**: `json_extract_array(arr, "$[4]")` ↔ `arr -> [4]`
  - **Scalar Array**: `json_extract_scalar_array(arr, "$")` returns an unquoted XQL-native array of scalars (no syntactic sugar equivalent).
  - **JSONPath**: `json_path_extract(field, "<json_path>")` ↔ `field ->-> "<json_path>"` or `->-> """<json_path>"""` (always returns a string; very resource-intensive).
- **Special Characters in Keys (`.` or `:`)**:
  - **Regular Syntax**: Single quotes inside brackets — `['<json_field>']`
  - **Syntactic Sugar**: Double quotes inside brackets — `["<json_field>"]`

### Regex Scope
- `regextract()` is used in interactive queries, whereas `regexcapture()` is specific to Parsing Rules and supports multiple capture groups.

---

## 5. Performance Monitoring
- **Query Center**: Review **Simulated Compute Units** and **Duration (SEC)** to identify slow or costly queries.
- **Query Plan**: Inspect execution stages for excessive intermediate output, which indicates a need for earlier `filter` or `fields` stages.
# PostgreSQL schema design

Rules for new/changed PostgreSQL DDL: tables, columns, constraints, indexes, migrations. Read when task touches Postgres schema (stack evidence: rules, compose, driver, migrations dir). RAG/GraphRAG tables → `ns-postgres-rag` first; this file = general baseline under it.

## Precedence

1. `architecture-rules.md` + project rules + existing schema conventions win (naming, ID type, ORM/migration tool).
2. This file fills gaps. Brownfield: apply to **new** objects; never refactor existing columns/types unasked.
3. Schema change = coder **Ask before** gate (`ns-coder`). Report deviations from this file in report, not silently.

## Core rules

- **PK** on reference/entity tables. Default `BIGINT GENERATED ALWAYS AS IDENTITY`; `UUID` only when IDs merge across systems, are client-generated, or must be opaque (`uuidv7()` PG18+, else `gen_random_uuid()`). Append-only event/log tables may skip PK.
- **Normalize to 3NF** first. Denormalize only for measured read hot path; record why.
- **NOT NULL** wherever semantics require; `DEFAULT` for common values.
- **Index real access paths only**: FK columns (manual — Postgres never auto-indexes them), frequent filters/sorts, join keys. Every index taxes writes.
- **snake_case**, unquoted identifiers (unquoted folds to lowercase; quoted mixed case = permanent quoting pain).

## Types

| Need | Use | Avoid |
| ---- | --- | ----- |
| Integer | `BIGINT` (`INTEGER` when range bounded) | `SMALLINT` without constraint reason |
| Money / exact decimal | `NUMERIC(p,s)` | `money`, float |
| Float | `DOUBLE PRECISION` | `REAL` unless storage-critical |
| String | `TEXT` (+ `CHECK (length(col) <= n)` when limit needed) | `VARCHAR(n)`, `CHAR(n)` |
| Binary | `BYTEA` | |
| Timestamp | `TIMESTAMPTZ` (no precision arg) | `TIMESTAMP` w/o tz, `TIMETZ` |
| Date / duration | `DATE` / `INTERVAL` | |
| Flag | `BOOLEAN NOT NULL` (nullable only if tri-state real) | |
| Auto ID | `GENERATED ALWAYS AS IDENTITY` | `SERIAL` |
| Small stable set | `ENUM` type | `ENUM` for evolving business values → `TEXT` + `CHECK` or lookup table |
| Optional / semi-structured attrs | `JSONB` (+ GIN) | `JSON` unless key order must survive; JSONB for core relations |
| Interval / period | range types (`tstzrange`, `daterange`), bounds `[)`, GiST index | two loose columns when overlap logic needed |
| Tags / small ordered list queried by element | array + GIN | arrays as relations → junction table |
| Case-insensitive lookup | expression index on `lower(col)` (`citext` only when PK/FK/UNIQUE must be case-insensitive) | |
| Full-text | `tsvector` + GIN; **always** pass language: `to_tsvector('english', col)` | single-arg `to_tsvector`/`to_tsquery` |
| Embeddings | `vector` (pgvector) → see `ns-postgres-rag` | |

`now()` = transaction start; `clock_timestamp()` = wall clock.

## Constraints

- **FK**: declare `ON DELETE`/`ON UPDATE` intent explicitly; index referencing column (joins + avoids lock pain on parent delete). Circular deps → `DEFERRABLE INITIALLY DEFERRED`.
- **UNIQUE**: allows multiple NULLs by default. One-NULL semantics → `UNIQUE NULLS NOT DISTINCT` (PG15+). Default to `NULLS NOT DISTINCT` unless duplicate NULLs intended.
- **CHECK**: NULL passes CHECK — pair with `NOT NULL` (`price NUMERIC NOT NULL CHECK (price > 0)`). JSONB shape: `CHECK (jsonb_typeof(col) = 'object')`.
- **EXCLUDE** (GiST): no-overlap rules, e.g. double-booking `EXCLUDE USING gist (room_id WITH =, period WITH &&)` (`btree_gist` for scalar equality).

## Indexes

| Kind | When |
| ---- | ---- |
| B-tree (default) | `=`, range, `ORDER BY` |
| Composite | leftmost-prefix rule: `(a,b)` serves `a` and `a+b`, not `b` alone; equality columns first |
| Covering `INCLUDE (...)` | index-only scans on hot read |
| Partial `WHERE ...` | hot subset (`status = 'active'`); query must repeat predicate |
| Expression | query must use identical expression (`lower(email)`) |
| GIN | JSONB containment/key existence, arrays, `tsvector`, `pg_trgm` for `LIKE '%x%'` |
| GiST | ranges, geometry, exclusion constraints |
| BRIN | huge append-ordered tables (time-series) where disk order tracks column |

JSONB: default `GIN (col)`; containment-only workload → `GIN (col jsonb_path_ops)` (smaller, loses `?`/`?|`/`?&`). Equality/range on one scalar key → `GENERATED ALWAYS AS ((col->>'k')::type) STORED` column + B-tree, query the column.

## Postgres gotchas

- Sequences/identity leave gaps (rollback, crash, concurrency) — normal; never "fix".
- No clustered PK; heap = insertion order. `CLUSTER` one-off, not maintained.
- MVCC: update/delete leave dead tuples → avoid churn on wide hot rows.
- Length/precision overflow errors (no silent truncation).
- `CREATE OR REPLACE FUNCTION` with new signature = overload, not replace → drop old.

## Workload patterns

- **Update-heavy**: split hot columns into own table; `fillfactor=90` for HOT updates; avoid updating indexed columns.
- **Insert-heavy**: fewest indexes; `COPY` / multi-row insert; bulk load = drop indexes → load → recreate; `UNLOGGED` only for rebuildable staging; surrogate key → identity over UUID; natural composite key or no PK when uniqueness not required.
- **Upsert**: `ON CONFLICT (cols)` needs exactly matching non-partial unique index; update only changed columns via `EXCLUDED.col`; `DO NOTHING` when no update needed.
- **Partitioning**: only very large tables (~100M+ rows) whose queries/maintenance consistently filter on key. Declarative only (never inheritance): `RANGE` time, `LIST` discrete, `HASH` even spread. PK/UNIQUE must include partition key.
- **Multi-tenant row isolation**: row-level security (`ENABLE ROW LEVEL SECURITY` + policy on `current_setting('app.tenant_id')`) when rules choose DB-enforced isolation.

## Migration safety (live DB)

- Test DDL inside `BEGIN; … ROLLBACK;` (most DDL transactional).
- Index on populated table → `CREATE INDEX CONCURRENTLY` (outside transaction; migration tool must allow non-transactional step).
- Add `NOT NULL` column with **volatile** default (`now()`, `gen_random_uuid()`) rewrites table → add nullable, backfill in batches, then set default + `NOT NULL`. Constant default = fast.
- Drop dependent constraint before column.
- Destructive change (drop/rename/type change) on shared table → expand-contract across releases; flag in report.

## Example

```sql
CREATE TABLE orders (
  order_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id    BIGINT NOT NULL REFERENCES users (user_id) ON DELETE RESTRICT,
  status     TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'paid', 'canceled')),
  total      NUMERIC(12,2) NOT NULL CHECK (total > 0),
  attrs      JSONB NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(attrs) = 'object'),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ON orders (user_id);
CREATE INDEX ON orders (created_at);
```

---

Adapted from `postgresql-table-design` in [wshobson/agents](https://github.com/wshobson/agents) — Copyright (c) 2024 Seth Hobson, [MIT License](https://github.com/wshobson/agents/blob/main/LICENSE).

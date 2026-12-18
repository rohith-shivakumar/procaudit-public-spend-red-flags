-- One row per published purchase order, after cleaning and supplier matching.
DROP TABLE IF EXISTS orders;
CREATE TABLE orders (
    po_id          INTEGER PRIMARY KEY,
    department     TEXT    NOT NULL,
    source_file    TEXT    NOT NULL,
    po_number      TEXT,
    po_date        TEXT,              -- ISO date, empty when the file has no dates
    year           INTEGER,
    quarter        INTEGER,           -- 1-4, NULL when it cannot be worked out
    quarter_index  INTEGER,           -- year * 4 + quarter - 1, for "within N quarters"
    supplier_raw   TEXT    NOT NULL,  -- name as published
    supplier_id    INTEGER NOT NULL,  -- same ID for spelling variants of one supplier
    supplier       TEXT    NOT NULL,  -- display name of the supplier group
    description    TEXT,
    amount         REAL    NOT NULL   -- EUR, as published (usually incl. VAT)
);
CREATE INDEX idx_orders_dept_supplier ON orders (department, supplier_id);
CREATE INDEX idx_orders_dept_period ON orders (department, year, quarter);

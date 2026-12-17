CREATE TABLE operator_catalog (
    id INTEGER PRIMARY KEY,
    char_id TEXT NOT NULL UNIQUE CHECK (trim(char_id) <> ''),
    name TEXT NOT NULL UNIQUE CHECK (trim(name) <> ''),
    icon_path TEXT NOT NULL,
    profession TEXT NOT NULL,
    subprofession TEXT NOT NULL,
    nation TEXT NOT NULL DEFAULT '',
    faction TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

ALTER TABLE operators ADD COLUMN catalog_id INTEGER REFERENCES operator_catalog(id);
CREATE INDEX active_catalog_links ON operators(catalog_id) WHERE is_enabled = 1;

CREATE VIEW available_assists AS
SELECT c.* FROM operator_catalog c WHERE NOT EXISTS (
    SELECT 1 FROM operators o WHERE o.catalog_id = c.id AND o.is_enabled = 1
);

ALTER TABLE builds ADD COLUMN assist_operators TEXT NOT NULL DEFAULT '[]'
    CHECK (json_valid(assist_operators) AND json_type(assist_operators) = 'array');
PRAGMA user_version = 6;

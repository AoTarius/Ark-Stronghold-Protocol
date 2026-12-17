CREATE TABLE equipment (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK (trim(name) <> ''),
    source_url TEXT,
    icon_path TEXT NOT NULL,
    tier INTEGER NOT NULL CHECK (tier BETWEEN 1 AND 6),
    price INTEGER NOT NULL CHECK (price >= 0),
    base_effect TEXT NOT NULL CHECK (trim(base_effect) <> ''),
    advanced_effect TEXT,
    description TEXT,
    notes TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

ALTER TABLE builds ADD COLUMN recommended_equipment TEXT NOT NULL DEFAULT '[]'
    CHECK (json_valid(recommended_equipment) AND json_type(recommended_equipment) = 'array');

-- 扩展实体类型约束。先复制历史记录，再恢复仅允许编辑草稿的触发器。
ALTER TABLE version_changes RENAME TO version_changes_v3;
CREATE TABLE version_changes (
    id INTEGER PRIMARY KEY,
    version_id INTEGER NOT NULL REFERENCES versions(id),
    entity_type TEXT NOT NULL CHECK (entity_type IN ('operators','covenants','strategies','equipment')),
    entity_id INTEGER,
    action TEXT NOT NULL CHECK (action IN ('create','update')),
    before_data TEXT CHECK (before_data IS NULL OR
        (json_valid(before_data) AND json_type(before_data) = 'object')),
    after_data TEXT NOT NULL CHECK (json_valid(after_data) AND json_type(after_data) = 'object'),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (
        (action = 'create' AND entity_id IS NULL AND before_data IS NULL)
        OR (action = 'update' AND entity_id IS NOT NULL AND entity_id > 0 AND before_data IS NOT NULL)
    ),
    -- SQLite 允许多个 NULL，因此一个草稿可以新增多条同类记录。
    UNIQUE (version_id, entity_type, entity_id)
);

INSERT INTO version_changes SELECT * FROM version_changes_v3;
DROP TABLE version_changes_v3;

CREATE TRIGGER draft_insert_only
BEFORE INSERT ON version_changes
WHEN (SELECT status FROM versions WHERE id = NEW.version_id) IS NOT 'draft'
BEGIN
    SELECT RAISE(ABORT, 'Changes require a draft version');
END;

CREATE TRIGGER draft_edit_only
BEFORE UPDATE ON version_changes
WHEN (SELECT status FROM versions WHERE id = OLD.version_id) IS NOT 'draft'
    OR NEW.version_id IS NOT OLD.version_id
    OR NEW.entity_type IS NOT OLD.entity_type
    OR NEW.entity_id IS NOT OLD.entity_id
    OR NEW.before_data IS NOT OLD.before_data
BEGIN
    SELECT RAISE(ABORT, 'Only draft content can be edited');
END;

CREATE TRIGGER draft_revoke_only
BEFORE DELETE ON version_changes
WHEN (SELECT status FROM versions WHERE id = OLD.version_id) IS NOT 'draft'
BEGIN
    SELECT RAISE(ABORT, 'Only draft changes can be revoked');
END;

PRAGMA user_version = 4;

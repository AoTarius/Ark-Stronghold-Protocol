-- 保留原有整数主键，UUID 只用于跨库识别。同名玩法可以共存。
ALTER TABLE builds ADD COLUMN uuid TEXT CHECK (uuid IS NULL OR length(uuid) = 36);
CREATE UNIQUE INDEX builds_uuid ON builds(uuid);

UPDATE builds SET uuid = lower(hex(randomblob(4)) || '-' || hex(randomblob(2)) ||
    '-4' || substr(hex(randomblob(2)), 2) || '-' || substr('89ab', 1 + (random() & 3), 1) ||
    substr(hex(randomblob(2)), 2) || '-' || hex(randomblob(6)));

CREATE TRIGGER builds_assign_uuid AFTER INSERT ON builds WHEN NEW.uuid IS NULL
BEGIN
    UPDATE builds SET uuid = lower(hex(randomblob(4)) || '-' || hex(randomblob(2)) ||
        '-4' || substr(hex(randomblob(2)), 2) || '-' || substr('89ab', 1 + (random() & 3), 1) ||
        substr(hex(randomblob(2)), 2) || '-' || hex(randomblob(6))) WHERE id=NEW.id;
END;

CREATE TRIGGER builds_keep_uuid BEFORE UPDATE OF uuid ON builds
WHEN OLD.uuid IS NOT NULL AND NEW.uuid IS NOT OLD.uuid
BEGIN
    SELECT RAISE(ABORT, 'build uuid is immutable');
END;
PRAGMA user_version = 7;

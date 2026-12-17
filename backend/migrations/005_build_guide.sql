ALTER TABLE builds ADD COLUMN covenant_targets TEXT NOT NULL DEFAULT '[]'
    CHECK (json_valid(covenant_targets) AND json_type(covenant_targets) = 'array');

ALTER TABLE builds ADD COLUMN stages TEXT NOT NULL DEFAULT '[]'
    CHECK (json_valid(stages) AND json_type(stages) = 'array');

PRAGMA user_version = 5;

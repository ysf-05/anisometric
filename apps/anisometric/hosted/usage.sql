CREATE TABLE IF NOT EXISTS daily_usage (
  day TEXT NOT NULL,
  metric TEXT NOT NULL CHECK(metric IN (
    'home','investigate','discover','compare','explore','research','planner','projects',
    'tour','example-solar','example-compare','comparison',
    'bandgap','tc','screen_bandgap','screen_tc','legacy_bandgap','legacy_tc'
  )),
  actions INTEGER NOT NULL DEFAULT 0,
  predictions INTEGER NOT NULL DEFAULT 0,
  compositions INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(day, metric)
) WITHOUT ROWID;

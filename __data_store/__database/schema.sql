-- Tall Ships Races result database -- SQLite.
--
-- Grain of the whole thing is `race_entry`: one row per vessel per race leg.
-- Everything else either describes that row (vessel, race, event, port) or
-- hangs off it (penalty, award) or says where it came from (source_document).
--
-- Build (creates the schema and loads every parsed source):
--     uv run python 02_parsing/build_database.py
--
-- tallships.db is committed so the notebooks run without a rebuild. After
-- changing the parser, rebuild it and commit the new file alongside the change.

PRAGMA foreign_keys = ON;


-- ---------------------------------------------------------------- provenance
-- One row per PDF. Every extracted fact points back here, because 8 of the 32
-- PDFs are scans that have to go through OCR and their rows are not as
-- trustworthy as the pdfplumber ones. Without this column on the facts there is
-- no way to ask "does the result change if I drop the OCR'd years".
CREATE TABLE source_document (
    source_id     INTEGER PRIMARY KEY,
    path          TEXT NOT NULL UNIQUE,      -- relative to __data_store/
    source_url    TEXT,
    year          INTEGER NOT NULL,
    doc_type      TEXT NOT NULL CHECK (doc_type IN ('results', 'prizes')),
    triage_verdict TEXT CHECK (triage_verdict IN ('text','ocr','mixed','blank','unreadable')),
    n_pages       INTEGER,
    sha256        TEXT,                      -- detects a re-download changing under us
    retrieved_at  TEXT
);


-- ------------------------------------------------------------------ vessels
-- Surrogate key, not the name. The same ship is printed differently across
-- years -- SORLANDET / SØRLANDET, "Dar Szczecina" / "Szczecina Dar" (2013
-- prints the words swapped), plus disambiguating suffixes like
-- "ORION (Poland)" and "SVANEN (Denmark)". Joining on raw strings would split
-- one ship into several and quietly break any per-ship analysis.
CREATE TABLE vessel (
    vessel_id      INTEGER PRIMARY KEY,
    name           TEXT NOT NULL,            -- canonical display name, Title Case
    nationality    TEXT,                     -- country as printed in prize lists
    home_port      TEXT,
    -- filled from the Wikipedia + image work, not from the PDFs. rig, loa_m,
    -- sail_area_m2, gt, displacement_t, beam_m, draught_m and image_path come from the current
    -- row in vessel_annotation; their sources are kept there.
    rig            TEXT,
    year_built     INTEGER,
    loa_m          REAL,
    sail_area_m2   REAL,
    gt             REAL,                     -- gross tonnage
    displacement_t REAL,
    beam_m         REAL,
    draught_m      REAL,
    wikipedia_url  TEXT,
    image_path     TEXT,
    notes          TEXT
);
CREATE UNIQUE INDEX vessel_name_nat ON vessel (name, COALESCE(nationality, ''));

-- Every raw spelling ever seen in a PDF, mapped to one vessel. Populate this as
-- the parser meets new strings; resolution stays a reviewable table in git
-- rather than a fuzzy match rerun at query time.
CREATE TABLE vessel_alias (
    alias        TEXT PRIMARY KEY,           -- normalised: upper, collapsed spaces
    vessel_id    INTEGER NOT NULL REFERENCES vessel(vessel_id),
    first_seen_source_id INTEGER REFERENCES source_document(source_id),
    confirmed    INTEGER NOT NULL DEFAULT 0  -- 1 = a human eyeballed this mapping
);


-- Hand annotations from the Streamlit app (05_annotation/), one row per saved
-- annotation in __annotations/<annotator>.jsonl. Every value carries the URL it
-- was read from. A vessel annotated twice keeps both rows; is_current marks the
-- latest, which is the one copied onto vessel. Skipped vessels are not loaded.
CREATE TABLE vessel_annotation (
    annotation_id         INTEGER PRIMARY KEY,
    vessel_id             INTEGER NOT NULL REFERENCES vessel(vessel_id),
    annotator             TEXT NOT NULL,
    annotated_at          TEXT NOT NULL,     -- ISO datetime, UTC
    loa_m                 REAL,
    loa_m_source          TEXT,
    sail_area_m2          REAL,
    sail_area_m2_source   TEXT,
    gt                    REAL,
    gt_source             TEXT,
    displacement_t        REAL,
    displacement_t_source TEXT,
    beam_m                REAL,
    beam_m_source         TEXT,
    draught_m             REAL,
    draught_m_source      TEXT,
    rig                   TEXT,
    -- what the question tree suggested, NULL if it was not used. Differs from
    -- rig when the annotator overruled the tree.
    rig_tree_suggestion   TEXT,
    image_path            TEXT,              -- relative to __data_store/
    image_source          TEXT,
    notes                 TEXT,
    is_current            INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX vessel_annotation_vessel ON vessel_annotation (vessel_id);


-- -------------------------------------------------------------------- places
CREATE TABLE port (
    port_id   INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    country   TEXT,
    lat       REAL,
    lon       REAL
);
CREATE UNIQUE INDEX port_name_country ON port (name, COALESCE(country, ''));


-- -------------------------------------------------------------------- events
-- A regatta / race series in one year. Several can share a year: 2007 has both
-- Baltic and Mediterranean, 2010 has three, 2014 has two. So year alone is not
-- a key, and "the 2007 results" is not a well-formed question.
CREATE TABLE event (
    event_id   INTEGER PRIMARY KEY,
    year       INTEGER NOT NULL,
    name       TEXT NOT NULL,                -- "The Tall Ships Races Baltic 2007"
    slug       TEXT NOT NULL UNIQUE,         -- "2007-the-tall-ships-races-baltic"
    organiser  TEXT DEFAULT 'Sail Training International',
    notes      TEXT
);

-- One racing leg. Events run 1-5 of them (2009 Atlantic Challenge has 5).
-- Legs are not comparable to each other -- a 15-day transatlantic and a 2-day
-- Baltic hop -- so any cross-race comparison needs to normalise per race_id.
CREATE TABLE race (
    race_id        INTEGER PRIMARY KEY,
    event_id       INTEGER NOT NULL REFERENCES event(event_id),
    race_number    INTEGER,                  -- 1, 2, 3... NULL for a non-numbered leg
    -- 'series' = the overall race-series report (2018, 2022-2025 publish only
    -- that): one row per ship with summed times over all legs. Not a leg, so
    -- never mix it into per-leg statistics.
    kind           TEXT NOT NULL DEFAULT 'leg' CHECK (kind IN ('leg', 'series')),
    name           TEXT,                     -- "Race 1 - Antwerp to Aalborg"
    start_port_id  INTEGER REFERENCES port(port_id),
    finish_port_id INTEGER REFERENCES port(port_id),
    start_date     TEXT,                     -- ISO date
    -- The race time limit, when the notes state one. Per class where it differs
    -- (2004 Race 1: 1200Z A, 1230Z B, 1245Z C, 1300Z D) -- see race_time_limit.
    distance_nm    REAL,                     -- not in the PDFs; add by hand or from GPS
    notes          TEXT,
    UNIQUE (event_id, race_number)
);

-- Split out because the limit is set per class, and because it is the single
-- most important thing to know before modelling: in 2004 Race 1, 35 of 49
-- finishers share one of four timestamps -- those ships were timed out and
-- assigned the limit, they did not sail to that finish. Treating those as
-- observed finish times would poison any handicap regression.
CREATE TABLE race_time_limit (
    race_id       INTEGER NOT NULL REFERENCES race(race_id),
    class         TEXT NOT NULL,             -- 'A','B','C','D' or '*' for all classes
    limit_utc     TEXT NOT NULL,             -- ISO datetime
    PRIMARY KEY (race_id, class)
);


-- ---------------------------------------------------------------- the facts
CREATE TABLE race_entry (
    entry_id    INTEGER PRIMARY KEY,
    race_id     INTEGER NOT NULL REFERENCES race(race_id),
    vessel_id   INTEGER NOT NULL REFERENCES vessel(vessel_id),

    -- Handicap class the ship was rated in, for THIS race. On the entry rather
    -- than on the vessel: ships are re-rated between years, and the whole
    -- "handicap bias by class" question needs the class as raced.
    class       TEXT CHECK (class IN ('A', 'A+', 'B', 'C', 'D')),
    -- The starting group, which is not always the class: 2009 Atlantic starts
    -- classes A and B together and prints race division "A & B" alongside a
    -- separate class column. NULL when the event does not use divisions.
    division    TEXT,

    -- Non-finishers are a status, never a sentinel in the position column.
    -- 'Retired' appears ~180 times across the corpus; those rows carry a class
    -- and a vessel and nothing else, and must not be read as position 0 or
    -- silently dropped (whether a ship retires is itself a signal).
    status      TEXT NOT NULL DEFAULT 'finished' CHECK (status IN (
                    'finished', 'retired', 'dns', 'dnf',
                    'disqualified', 'not_classified', 'unknown')),

    pos_in_class   INTEGER,                  -- NULL unless status='finished'
    pos_overall    INTEGER,
    -- 2009 Atlantic Race 1 gives ETOILE and BELLE POULE both position 4.
    is_tied        INTEGER NOT NULL DEFAULT 0,

    finish_utc     TEXT,                     -- ISO datetime, from finish date + time
    -- Seconds, not a time string. The PDFs print "02 21 26 50" = d h m s, which
    -- is a DURATION and reads as a timestamp if you are not careful. Integer
    -- seconds sorts, subtracts and averages without a parser in the way.
    elapsed_s      INTEGER,
    corrected_s    INTEGER,
    -- Kept verbatim so a parsing bug is provable against the page later.
    elapsed_raw    TEXT,
    corrected_raw  TEXT,
    -- The time correction factor when the results print it (2018 Far East, 2025
    -- races 1-2). Elsewhere corrected_s / elapsed_s gives the same factor for
    -- legs that did not end at the time limit.
    rating         REAL,

    -- Set by the loader when finish_utc equals this race+class's time limit.
    -- Denormalised on purpose: it is needed in the WHERE clause of nearly every
    -- analysis query and nobody will remember to join race_time_limit.
    finished_at_time_limit INTEGER NOT NULL DEFAULT 0,

    source_id       INTEGER NOT NULL REFERENCES source_document(source_id),
    source_page     INTEGER,
    extraction      TEXT NOT NULL CHECK (extraction IN ('pdfplumber', 'ocr', 'manual')),
    needs_review    INTEGER NOT NULL DEFAULT 0,
    review_note     TEXT,

    UNIQUE (race_id, vessel_id),
    -- A finisher has a corrected time; a retirement does not claim a position.
    -- Elapsed may be missing (the 2025 series report prints corrected only), and
    -- an OCR'd time that could not be read stays NULL with needs_review = 1
    -- rather than being guessed.
    CHECK (status != 'finished' OR corrected_s IS NOT NULL OR needs_review = 1),
    CHECK (status = 'finished' OR pos_in_class IS NULL)
);
CREATE INDEX race_entry_vessel ON race_entry (vessel_id);
CREATE INDEX race_entry_race   ON race_entry (race_id);
CREATE INDEX race_entry_class  ON race_entry (class);


-- Time adjustments from the "Notes" page of the results PDFs. These are the
-- direct evidence that corrected time is not a pure function of the handicap
-- rating -- e.g. 2004: URANIA had 5h36m DEDUCTED for going to another ship's
-- medical aid, SØRLANDET had 3h36m ADDED for motoring a sick crew member out.
-- A model of the handicap that does not subtract these is fitting noise.
CREATE TABLE penalty (
    penalty_id  INTEGER PRIMARY KEY,
    race_id     INTEGER NOT NULL REFERENCES race(race_id),
    vessel_id   INTEGER NOT NULL REFERENCES vessel(vessel_id),
    kind        TEXT NOT NULL CHECK (kind IN (
                    'standard_time_penalty', 'time_credit',
                    'engine_use', 'redress', 'other')),
    rule        TEXT,                        -- "17.9", "16.2", "Fundamental Rule B"
    -- Signed seconds added to elapsed time. Positive = penalised.
    -- NULL where the PDF says "1 Standard Time Penalty" without stating the
    -- length -- the multiplier is in the notice of race, not the results.
    delta_s     INTEGER,
    multiplier  REAL,                        -- 1.0, 0.5 for "Half standard penalty"
    description TEXT NOT NULL,
    source_id   INTEGER NOT NULL REFERENCES source_document(source_id),
    source_page INTEGER
);


-- ------------------------------------------------------------------- prizes
-- The *-prizes.pdf files. Different grain from race_entry: some awards are per
-- race, some per series, some go to a person rather than a ship, and a few
-- (2013's "results" file is actually a prize list) are the only record of who
-- won at all. Kept deliberately loose -- this is prose, not a table.
CREATE TABLE award (
    award_id    INTEGER PRIMARY KEY,
    event_id    INTEGER NOT NULL REFERENCES event(event_id),
    race_id     INTEGER REFERENCES race(race_id),   -- NULL for series/event awards
    scope       TEXT NOT NULL CHECK (scope IN ('race', 'series', 'event')),
    category    TEXT NOT NULL CHECK (category IN (
                    'class_placing',   -- "1st on CT" within a class
                    'series_placing',  -- "1st overall race series in Class A"
                    'trophy',          -- Cape Horn Trophy, Angela Cup...
                    'crew',            -- youngest trainee, cook longest at sea
                    'sport',           -- inter-ship football, volleyball
                    'other')),
    name        TEXT,                        -- "Cape Horn Trophy", "1st on CT"
    class       TEXT,                        -- for class/series placings
    place       INTEGER,                     -- 1, 2, 3
    vessel_id   INTEGER REFERENCES vessel(vessel_id),
    person_name TEXT,
    person_age  REAL,
    person_role TEXT,                        -- 'cook', 'trainee'
    criterion   TEXT,                        -- what it was awarded for
    donor       TEXT,
    raw_text    TEXT NOT NULL,               -- the line as printed, always keep it
    source_id   INTEGER NOT NULL REFERENCES source_document(source_id),
    source_page INTEGER,
    needs_review INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX award_vessel ON award (vessel_id);


-- -------------------------------------------------------------------- views
-- The handicap correction, which is the dependent variable for RQ1/RQ2.
-- Negative = the handicap gave the ship time back; positive = it cost her.
-- Rows that hit the time limit are surfaced, not filtered, so the decision to
-- exclude them is made in the analysis and is visible there.
CREATE VIEW v_handicap AS
SELECT
    e.entry_id,
    ev.year,
    ev.name        AS event_name,
    r.race_number,
    r.name         AS race_name,
    v.name         AS vessel,
    v.nationality,
    v.rig,
    e.class,
    e.division,
    e.pos_in_class,
    e.pos_overall,
    e.elapsed_s,
    e.corrected_s,
    (e.corrected_s - e.elapsed_s)              AS delta_s,
    (e.corrected_s - e.elapsed_s) / 3600.0     AS delta_h,
    -- ratio is the comparable quantity across legs of very different length
    CAST(e.corrected_s AS REAL) / e.elapsed_s  AS correction_factor,
    e.rating,
    e.finished_at_time_limit,
    e.extraction,
    e.needs_review
FROM race_entry e
JOIN race   r  ON r.race_id   = e.race_id
JOIN event  ev ON ev.event_id = r.event_id
JOIN vessel v  ON v.vessel_id = e.vessel_id
WHERE e.status = 'finished'
  AND r.kind = 'leg'
  AND e.elapsed_s IS NOT NULL
  AND e.corrected_s IS NOT NULL;

-- Every entry, every status, flattened for EDA. Filter on race_kind,
-- extraction and needs_review to choose how much of the OCR'd data to trust.
CREATE VIEW v_entries AS
SELECT
    e.entry_id,
    ev.year,
    ev.slug        AS event_slug,
    ev.name        AS event_name,
    r.race_id,
    r.race_number,
    r.kind         AS race_kind,
    r.name         AS race_name,
    v.vessel_id,
    v.name         AS vessel,
    e.class,
    e.division,
    e.status,
    e.pos_in_class,
    e.pos_overall,
    e.is_tied,
    e.finish_utc,
    e.elapsed_s,
    e.corrected_s,
    e.elapsed_s / 3600.0                       AS elapsed_h,
    e.corrected_s / 3600.0                     AS corrected_h,
    CAST(e.corrected_s AS REAL) / e.elapsed_s  AS correction_factor,
    e.rating,
    e.finished_at_time_limit,
    e.extraction,
    e.needs_review,
    e.review_note,
    sd.path        AS source_path,
    e.source_page
FROM race_entry e
JOIN race   r  ON r.race_id   = e.race_id
JOIN event  ev ON ev.event_id = r.event_id
JOIN vessel v  ON v.vessel_id = e.vessel_id
JOIN source_document sd ON sd.source_id = e.source_id;

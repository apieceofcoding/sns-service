CREATE TABLE IF NOT EXISTS experiments (
 name text PRIMARY KEY,
 control_model bigint,
 treatment_model bigint,
 min_impressions integer NOT NULL,
 started_at timestamptz NOT NULL DEFAULT now(),
 stopped_at timestamptz,
 decision text
);

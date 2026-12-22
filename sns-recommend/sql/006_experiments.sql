CREATE TABLE IF NOT EXISTS experiments (
 name text PRIMARY KEY,
 control_model bigint NOT NULL,
 treatment_model bigint NOT NULL,
 started_at timestamptz NOT NULL DEFAULT now(),
 stopped_at timestamptz,
 decision text
);

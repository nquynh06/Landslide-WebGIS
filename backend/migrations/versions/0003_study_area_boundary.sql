CREATE TABLE IF NOT EXISTS study_area_4_provinces (
    id INTEGER PRIMARY KEY,
    geom geometry(Polygon,4326),
    "OBJECTID" INTEGER,
    f_code VARCHAR,
    "Province" VARCHAR,
    "District" VARCHAR,
    "Pop_2009" DOUBLE PRECISION,
    "Code_re" VARCHAR
);

CREATE INDEX IF NOT EXISTS sidx_study_area_4_provinces_geom
    ON study_area_4_provinces USING gist (geom);
CREATE INDEX IF NOT EXISTS sidx_country_geom ON country USING gist (geom);
CREATE INDEX IF NOT EXISTS sidx_districts_4_provinces_geom
    ON districts_4_provinces USING gist (geom);

DROP INDEX IF EXISTS public.ix_country_geom;
DROP INDEX IF EXISTS public.ix_districts_4_provinces_geom;

DO $$
DECLARE
    primary_key_columns TEXT[];
BEGIN
    SELECT array_agg(attribute.attname::TEXT ORDER BY key_column.ordinality)
    INTO primary_key_columns
    FROM pg_constraint constraint_row
    CROSS JOIN LATERAL unnest(constraint_row.conkey) WITH ORDINALITY
        AS key_column(attnum, ordinality)
    JOIN pg_attribute attribute
        ON attribute.attrelid = constraint_row.conrelid
        AND attribute.attnum = key_column.attnum
    WHERE constraint_row.conrelid = 'public.study_area_4_provinces'::regclass
      AND constraint_row.contype = 'p';

    IF primary_key_columns IS NULL THEN
        ALTER TABLE public.study_area_4_provinces
            ADD CONSTRAINT study_area_4_provinces_pkey PRIMARY KEY (id);
    ELSIF primary_key_columns <> ARRAY['id'] THEN
        RAISE EXCEPTION
            'Table public.study_area_4_provinces has a primary key other than (id)';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM geometry_columns
        WHERE f_table_schema = 'public'
          AND f_table_name = 'study_area_4_provinces'
          AND f_geometry_column = 'geom'
          AND type = 'POLYGON'
          AND srid = 4326
    ) THEN
        RAISE EXCEPTION
            'Table public.study_area_4_provinces must have geom geometry(POLYGON, 4326)';
    END IF;

    IF to_regrole('landslide_user') IS NOT NULL THEN
        GRANT SELECT ON study_area_4_provinces TO landslide_user;
    END IF;
END;
$$;

CREATE TABLE IF NOT EXISTS country (
    id INTEGER PRIMARY KEY,
    geom geometry(Polygon,32648),
    "OBJECTID" INTEGER,
    f_code VARCHAR,
    "Province" VARCHAR,
    "District" VARCHAR,
    "Pop_2009" DOUBLE PRECISION,
    "Code_re" VARCHAR
);

CREATE INDEX IF NOT EXISTS ix_country_geom ON country USING gist (geom);

CREATE TABLE IF NOT EXISTS districts_4_provinces (
    id INTEGER PRIMARY KEY,
    geom geometry(Polygon,32648),
    "OBJECTID" INTEGER,
    f_code VARCHAR,
    "Province" VARCHAR,
    "District" VARCHAR,
    "Pop_2009" DOUBLE PRECISION,
    "Code_re" VARCHAR
);

CREATE INDEX IF NOT EXISTS ix_districts_4_provinces_geom
    ON districts_4_provinces USING gist (geom);

DO $$
DECLARE
    boundary_table TEXT;
    boundary_relation REGCLASS;
    primary_key_columns TEXT[];
BEGIN
    FOREACH boundary_table IN ARRAY ARRAY['country', 'districts_4_provinces'] LOOP
        IF boundary_table = 'country' THEN
            boundary_relation := 'public.country'::regclass;
        ELSE
            boundary_relation := 'public.districts_4_provinces'::regclass;
        END IF;

        SELECT array_agg(attribute.attname::TEXT ORDER BY key_column.ordinality)
        INTO primary_key_columns
        FROM pg_constraint constraint_row
        CROSS JOIN LATERAL unnest(constraint_row.conkey) WITH ORDINALITY
            AS key_column(attnum, ordinality)
        JOIN pg_attribute attribute
            ON attribute.attrelid = constraint_row.conrelid
            AND attribute.attnum = key_column.attnum
        WHERE constraint_row.conrelid = boundary_relation
          AND constraint_row.contype = 'p';

        IF primary_key_columns IS NULL THEN
            IF boundary_table = 'country' THEN
                EXECUTE 'ALTER TABLE public.country ADD CONSTRAINT country_pkey PRIMARY KEY (id)';
            ELSE
                EXECUTE 'ALTER TABLE public.districts_4_provinces ADD CONSTRAINT districts_4_provinces_pkey PRIMARY KEY (id)';
            END IF;
        ELSIF primary_key_columns <> ARRAY['id'] THEN
            RAISE EXCEPTION USING MESSAGE =
                'Table public.' || boundary_table || ' has a primary key other than (id)';
        END IF;

        IF NOT EXISTS (
            SELECT 1
            FROM geometry_columns
            WHERE f_table_schema = 'public'
              AND f_table_name = boundary_table
              AND f_geometry_column = 'geom'
              AND type = 'POLYGON'
              AND srid = 32648
        ) THEN
            RAISE EXCEPTION USING MESSAGE =
                'Table public.' || boundary_table || ' must have geom geometry(POLYGON, 32648)';
        END IF;
    END LOOP;

    IF to_regrole('landslide_user') IS NOT NULL THEN
        GRANT SELECT ON country, districts_4_provinces TO landslide_user;
    END IF;
END;
$$;

CREATE TABLE IF NOT EXISTS lithology_4provinces (
    id INTEGER PRIMARY KEY,
    geom geometry(MultiPolygon,32648),
    "OBJECTID" INTEGER,
    "IDENTITY_" VARCHAR(20),
    "Litho" VARCHAR(255),
    xx VARCHAR(255),
    "Shape_Length" DOUBLE PRECISION,
    "Shape_Area" DOUBLE PRECISION,
    area_km2 DOUBLE PRECISION,
    area_check DOUBLE PRECISION,
    area_m2_check DOUBLE PRECISION,
    litho_id INTEGER,
    litho_test INTEGER
);

CREATE INDEX IF NOT EXISTS sidx_lithology_4provinces_geom
    ON lithology_4provinces USING gist (geom);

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
    WHERE constraint_row.conrelid = 'public.lithology_4provinces'::regclass
      AND constraint_row.contype = 'p';

    IF primary_key_columns IS NULL THEN
        ALTER TABLE public.lithology_4provinces
            ADD CONSTRAINT lithology_4provinces_pkey PRIMARY KEY (id);
    ELSIF primary_key_columns <> ARRAY['id'] THEN
        RAISE EXCEPTION
            'Table public.lithology_4provinces has a primary key other than (id)';
    END IF;

    IF EXISTS (
        SELECT required.column_name
        FROM (VALUES
            ('OBJECTID'), ('IDENTITY_'), ('Litho'), ('xx'), ('Shape_Length'),
            ('Shape_Area'), ('area_km2'), ('area_check'), ('area_m2_check'),
            ('litho_id'), ('litho_test')
        ) AS required(column_name)
        WHERE NOT EXISTS (
            SELECT 1
            FROM pg_attribute
            WHERE attrelid = 'public.lithology_4provinces'::regclass
              AND attname = required.column_name
              AND attnum > 0
              AND NOT attisdropped
        )
    ) THEN
        RAISE EXCEPTION
            'Table public.lithology_4provinces is missing one or more GLiM attribute columns';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM geometry_columns
        WHERE f_table_schema = 'public'
          AND f_table_name = 'lithology_4provinces'
          AND f_geometry_column = 'geom'
          AND type = 'MULTIPOLYGON'
          AND srid = 32648
    ) THEN
        RAISE EXCEPTION
            'Table public.lithology_4provinces must have geom geometry(MULTIPOLYGON, 32648)';
    END IF;

    IF to_regrole('landslide_user') IS NOT NULL THEN
        GRANT SELECT ON lithology_4provinces TO landslide_user;
    END IF;
END;
$$;

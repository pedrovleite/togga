-- Some DGSI rulings have decisao_resumo or url_original longer than 500 chars.
-- Convert those columns to TEXT so the crawler doesn't trip
-- StringDataRightTruncation on rare records.

ALTER TABLE acordaos
    ALTER COLUMN decisao_resumo TYPE TEXT,
    ALTER COLUMN url_original   TYPE TEXT;

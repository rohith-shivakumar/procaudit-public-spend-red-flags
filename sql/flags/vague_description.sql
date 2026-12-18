-- Vague description: the description is empty or only a generic word such as
-- "services" or "consultancy", so a reader cannot tell what was bought.
-- The word list is passed in as JSON from config.VAGUE_DESCRIPTIONS.
SELECT po_id
FROM orders
WHERE description IS NULL
   OR LOWER(TRIM(description, ' .,;:-')) IN (SELECT value FROM json_each(:vague_json));

-- Table: public.Conversation_History

-- DROP TABLE IF EXISTS public."Conversation_History";

CREATE TABLE IF NOT EXISTS public."Conversation_History"
(
    user_id bigint NOT NULL DEFAULT nextval('"Conversation_History_user_id_seq"'::regclass),
    history jsonb,
    CONSTRAINT "Conversation_History_pkey" PRIMARY KEY (user_id)
)

TABLESPACE pg_default;

---Below table holds the latest conversation for a particular user.
-- Whenever a new conversation is initiated, the existing conversation will be moved to the 
--Session_Management table and the new conversation will be stored in this table. 
--This way we can maintain the latest conversation for each user in this table and the 
--historical conversations in the Session_Management table.

ALTER TABLE IF EXISTS public."Conversation_History"
    OWNER to postgres;

-- Table: public.Session_Management

-- DROP TABLE IF EXISTS public."Session_Management";

CREATE TABLE IF NOT EXISTS public."Session_Management"
(
    user_id bigint NOT NULL DEFAULT nextval('"Session_Management_user_id_seq"'::regclass),
    session_id character varying(50) COLLATE pg_catalog."default",
    history jsonb
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public."Session_Management"
    OWNER to postgres;

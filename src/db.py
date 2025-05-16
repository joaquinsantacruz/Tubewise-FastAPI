import os
from sqlmodel import SQLModel, create_engine, Session
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL, echo=True)

def init_db():
    SQLModel.metadata.create_all(engine)
    add_unique_index_categories_channel()
    add_unique_index_google_credentials()
    add_unique_index_tags_channel()
    add_unique_index_channel_invites()


def get_session():
    with Session(engine) as session:
        yield session


def add_unique_index_categories_channel():
    with Session(engine) as session:
        session.exec("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_indexes 
                    WHERE indexname = 'categories_name_channel_unique'
                ) THEN
                    CREATE UNIQUE INDEX categories_name_channel_unique
                    ON category (name, channel_id);
                END IF;
            END
            $$;
        """)

def add_unique_index_google_credentials():
    with Session(engine) as session:
        session.exec("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_indexes 
                    WHERE indexname = 'unique_google_id_user_id'
                ) THEN
                    CREATE UNIQUE INDEX unique_google_id_user_id
                    ON usergooglecredentials (google_id, user_id);
                END IF;
            END
            $$;
        """)

def add_unique_index_tags_channel():
    with Session(engine) as session:
        session.exec("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_indexes 
                    WHERE indexname = 'tags_name_channel_unique'
                ) THEN
                    CREATE UNIQUE INDEX tags_name_channel_unique
                    ON tag (name, channel_id);
                END IF;
            END
            $$;
        """)


def add_unique_index_channel_invites():
    with Session(engine) as session:
        session.exec("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_indexes 
                    WHERE indexname = 'user_channel_unique'
                ) THEN
                    CREATE UNIQUE INDEX user_channel_unique
                    ON channelinvite (user_email, channel_id);
                END IF;
            END
            $$;
        """)

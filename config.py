import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    def __init__(self):
        self.mongo_username = os.getenv("MONGO_USERNAME")
        self.mongo_password = os.getenv("MONGO_PASSWORD")
        self.mongo_host = os.getenv("MONGO_HOST")
        self.mongo_database = os.getenv("MONGO_DATABASE", "GitHard")
        self.session_ttl_seconds = int(os.getenv("SESSION_TTL_SECONDS", "86400"))

    def get_mongodb_connection_string(self) -> str:
        # Atlas-style URI, matches monolith format
        return f"mongodb+srv://{self.mongo_username}:{self.mongo_password}@{self.mongo_host}/{self.mongo_database}?retryWrites=true&w=majority"

config = Config()

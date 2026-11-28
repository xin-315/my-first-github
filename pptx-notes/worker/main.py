from redis import Redis
from rq import Queue, Worker

from api.db import migrate
from pipeline.config import Settings

QUEUE = "pptx-extract"


def main() -> None:
    settings = Settings()
    migrate(settings)
    connection = Redis.from_url(settings.redis_url)
    Worker([Queue(QUEUE, connection=connection)], connection=connection).work()


if __name__ == "__main__":
    main()

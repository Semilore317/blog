from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from blog_api.posts.models import Post


class PostRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, post_id: UUID) -> Post | None:
        return self.session.get(Post, post_id)

    def list_all(self) -> list[Post]:
        statement = select(Post)
        return list(self.session.scalars(statement).all())

    def add(self, post: Post) -> None:
        self.session.add(post)

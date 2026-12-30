from uuid import UUID

from sqlalchemy.orm import Session

from blog_api.posts.models import Post
from blog_api.posts.repository import PostRepository


class PostService:
    def __init__(self, session: Session) -> None:
        self.repository = PostRepository(session)
        self.session = session

    def register_post(self, post: Post) -> Post:
        try:
            self.repository.add(post)
            self.session.commit()
            self.session.refresh(post)
        except Exception:
            self.session.rollback()
            raise

        return post

    def get_post(self, post_id: UUID) -> Post | None:
        return self.repository.get_by_id(post_id)

    def list_posts(self) -> list[Post]:
        return self.repository.list_all()

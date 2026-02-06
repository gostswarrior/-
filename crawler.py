"""Instagram 키워드 검색 크롤러 모듈.

특정 해시태그(키워드)의 게시글 중 지정한 사용자의 게시글이 있는지 확인합니다.
"""

import instaloader
from dataclasses import dataclass
from datetime import datetime


@dataclass
class PostInfo:
    """검색된 게시글 정보."""
    shortcode: str
    caption: str
    date: datetime
    likes: int
    url: str


class InstagramCrawler:
    def __init__(self):
        self.loader = instaloader.Instaloader(
            download_pictures=False,
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False,
        )
        self._logged_in = False

    def login(self, username: str, password: str) -> bool:
        """Instagram 계정으로 로그인합니다.

        로그인하면 더 많은 게시글을 검색할 수 있습니다.
        """
        try:
            self.loader.login(username, password)
            self._logged_in = True
            return True
        except instaloader.exceptions.BadCredentialsException:
            raise ValueError("아이디 또는 비밀번호가 올바르지 않습니다.")
        except instaloader.exceptions.TwoFactorAuthRequiredException:
            raise ValueError("2단계 인증이 필요합니다. 인스타그램 설정에서 2단계 인증을 해제해주세요.")
        except Exception as e:
            raise ValueError(f"로그인 실패: {e}")

    def search_hashtag(self, keyword: str, target_username: str,
                       max_posts: int = 50,
                       on_progress=None) -> list[PostInfo]:
        """해시태그로 게시글을 검색하여 특정 사용자의 게시글을 찾습니다.

        Args:
            keyword: 검색할 해시태그 키워드 (# 제외)
            target_username: 찾고자 하는 사용자 아이디
            max_posts: 최대 검색할 게시글 수
            on_progress: 진행 콜백 함수 (현재 번호, 전체 수)

        Returns:
            해당 사용자의 게시글 목록
        """
        keyword = keyword.lstrip("#").strip()
        target_username = target_username.lstrip("@").strip().lower()

        if not keyword:
            raise ValueError("키워드를 입력해주세요.")
        if not target_username:
            raise ValueError("검색할 아이디를 입력해주세요.")

        try:
            hashtag = instaloader.Hashtag.from_name(self.loader.context, keyword)
        except Exception:
            raise ValueError(f"해시태그 '#{keyword}'을(를) 찾을 수 없습니다.")

        found_posts = []
        count = 0

        try:
            for post in hashtag.get_posts():
                if count >= max_posts:
                    break

                count += 1
                if on_progress:
                    on_progress(count, max_posts)

                owner = post.owner_username.lower()
                if owner == target_username:
                    caption_text = post.caption if post.caption else ""
                    found_posts.append(PostInfo(
                        shortcode=post.shortcode,
                        caption=caption_text[:200],
                        date=post.date_utc,
                        likes=post.likes,
                        url=f"https://www.instagram.com/p/{post.shortcode}/",
                    ))
        except instaloader.exceptions.QueryReturnedNotFoundException:
            raise ValueError(f"해시태그 '#{keyword}'을(를) 찾을 수 없습니다.")
        except instaloader.exceptions.ConnectionException as e:
            if "429" in str(e) or "rate" in str(e).lower():
                raise ValueError("인스타그램 요청 제한에 걸렸습니다. 잠시 후 다시 시도해주세요.")
            raise ValueError(f"연결 오류: {e}")
        except instaloader.exceptions.LoginRequiredException:
            raise ValueError("로그인이 필요합니다. 로그인 후 다시 시도해주세요.")

        return found_posts

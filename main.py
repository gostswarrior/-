"""인스타그램 키워드 검색기 - 메인 진입점.

특정 해시태그에서 지정한 사용자의 게시글이 있는지 확인하는 GUI 프로그램입니다.
"""

from gui import InstagramCrawlerGUI


def main():
    app = InstagramCrawlerGUI()
    app.run()


if __name__ == "__main__":
    main()

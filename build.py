"""PyInstaller를 이용한 exe 빌드 스크립트.

사용법: python build.py
"""

import PyInstaller.__main__
import sys


def build():
    args = [
        "main.py",
        "--onefile",
        "--windowed",
        "--name=인스타그램_키워드_검색기",
        "--noconfirm",
        "--clean",
    ]

    # 아이콘 파일이 있으면 추가
    import os
    if os.path.exists("icon.ico"):
        args.append("--icon=icon.ico")

    PyInstaller.__main__.run(args)
    print("\n빌드 완료! dist/ 폴더에서 exe 파일을 확인하세요.")


if __name__ == "__main__":
    build()

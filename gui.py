"""Instagram 크롤러 GUI 모듈.

tkinter 기반의 한국어 GUI를 제공합니다.
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading

from crawler import InstagramCrawler, PostInfo


class InstagramCrawlerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("인스타그램 키워드 검색기")
        self.root.geometry("700x650")
        self.root.resizable(True, True)
        self.root.minsize(600, 550)

        self.crawler = InstagramCrawler()
        self._searching = False

        self._build_ui()

    def _build_ui(self):
        # 메인 프레임
        main = ttk.Frame(self.root, padding=15)
        main.pack(fill=tk.BOTH, expand=True)

        # === 로그인 섹션 ===
        login_frame = ttk.LabelFrame(main, text="로그인 (선택사항)", padding=10)
        login_frame.pack(fill=tk.X, pady=(0, 10))

        row0 = ttk.Frame(login_frame)
        row0.pack(fill=tk.X, pady=2)
        ttk.Label(row0, text="아이디:", width=12).pack(side=tk.LEFT)
        self.login_user_var = tk.StringVar()
        ttk.Entry(row0, textvariable=self.login_user_var, width=25).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(row0, text="비밀번호:", width=8).pack(side=tk.LEFT)
        self.login_pass_var = tk.StringVar()
        ttk.Entry(row0, textvariable=self.login_pass_var, width=25, show="*").pack(side=tk.LEFT, padx=(0, 10))

        self.login_btn = ttk.Button(row0, text="로그인", command=self._do_login)
        self.login_btn.pack(side=tk.LEFT)

        self.login_status = ttk.Label(login_frame, text="로그인하지 않음", foreground="gray")
        self.login_status.pack(anchor=tk.W, pady=(5, 0))

        # === 검색 섹션 ===
        search_frame = ttk.LabelFrame(main, text="검색 설정", padding=10)
        search_frame.pack(fill=tk.X, pady=(0, 10))

        row1 = ttk.Frame(search_frame)
        row1.pack(fill=tk.X, pady=3)
        ttk.Label(row1, text="검색 키워드:", width=12).pack(side=tk.LEFT)
        self.keyword_var = tk.StringVar()
        keyword_entry = ttk.Entry(row1, textvariable=self.keyword_var)
        keyword_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(row1, text="  (해시태그, # 제외)").pack(side=tk.LEFT)

        row2 = ttk.Frame(search_frame)
        row2.pack(fill=tk.X, pady=3)
        ttk.Label(row2, text="대상 아이디:", width=12).pack(side=tk.LEFT)
        self.target_var = tk.StringVar()
        target_entry = ttk.Entry(row2, textvariable=self.target_var)
        target_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(row2, text="  (@ 제외)").pack(side=tk.LEFT)

        row3 = ttk.Frame(search_frame)
        row3.pack(fill=tk.X, pady=3)
        ttk.Label(row3, text="최대 검색 수:", width=12).pack(side=tk.LEFT)
        self.max_posts_var = tk.IntVar(value=50)
        spinbox = ttk.Spinbox(row3, from_=10, to=500, increment=10,
                              textvariable=self.max_posts_var, width=10)
        spinbox.pack(side=tk.LEFT)
        ttk.Label(row3, text="  (많을수록 시간이 오래 걸립니다)").pack(side=tk.LEFT)

        # 검색 버튼
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        self.search_btn = ttk.Button(btn_frame, text="검색 시작", command=self._do_search)
        self.search_btn.pack(side=tk.LEFT)

        self.stop_btn = ttk.Button(btn_frame, text="중지", command=self._do_stop, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(10, 0))

        # 진행 바
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(btn_frame, variable=self.progress_var,
                                             maximum=100, length=200)
        self.progress_bar.pack(side=tk.LEFT, padx=(15, 0), fill=tk.X, expand=True)

        self.progress_label = ttk.Label(btn_frame, text="")
        self.progress_label.pack(side=tk.LEFT, padx=(10, 0))

        # === 결과 섹션 ===
        result_frame = ttk.LabelFrame(main, text="검색 결과", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True)

        self.result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD,
                                                      font=("맑은 고딕", 10), height=15)
        self.result_text.pack(fill=tk.BOTH, expand=True)
        self.result_text.config(state=tk.DISABLED)

    def _log(self, message: str):
        """결과 영역에 메시지를 추가합니다."""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.insert(tk.END, message + "\n")
        self.result_text.see(tk.END)
        self.result_text.config(state=tk.DISABLED)

    def _clear_log(self):
        """결과 영역을 초기화합니다."""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete("1.0", tk.END)
        self.result_text.config(state=tk.DISABLED)

    def _do_login(self):
        username = self.login_user_var.get().strip()
        password = self.login_pass_var.get().strip()

        if not username or not password:
            messagebox.showwarning("입력 오류", "아이디와 비밀번호를 입력해주세요.")
            return

        self.login_btn.config(state=tk.DISABLED)
        self.login_status.config(text="로그인 중...", foreground="orange")

        def _login_thread():
            try:
                self.crawler.login(username, password)
                self.root.after(0, lambda: self.login_status.config(
                    text=f"로그인 완료: {username}", foreground="green"))
            except ValueError as e:
                self.root.after(0, lambda: self.login_status.config(
                    text=str(e), foreground="red"))
            finally:
                self.root.after(0, lambda: self.login_btn.config(state=tk.NORMAL))

        threading.Thread(target=_login_thread, daemon=True).start()

    def _do_search(self):
        keyword = self.keyword_var.get().strip()
        target = self.target_var.get().strip()

        if not keyword:
            messagebox.showwarning("입력 오류", "검색 키워드를 입력해주세요.")
            return
        if not target:
            messagebox.showwarning("입력 오류", "대상 아이디를 입력해주세요.")
            return

        max_posts = self.max_posts_var.get()
        self._searching = True
        self._clear_log()
        self._log(f"검색 시작: #{keyword} 에서 @{target} 의 게시글 찾는 중...")
        self._log(f"최대 {max_posts}개 게시글을 확인합니다.\n")

        self.search_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.progress_var.set(0)

        def on_progress(current, total):
            if not self._searching:
                raise InterruptedError("사용자가 검색을 중지했습니다.")
            pct = (current / total) * 100
            self.root.after(0, lambda: self.progress_var.set(pct))
            self.root.after(0, lambda: self.progress_label.config(
                text=f"{current}/{total}"))

        def _search_thread():
            try:
                results = self.crawler.search_hashtag(
                    keyword, target, max_posts, on_progress)
                self.root.after(0, lambda: self._show_results(keyword, target, results))
            except InterruptedError:
                self.root.after(0, lambda: self._log("\n검색이 중지되었습니다."))
            except ValueError as e:
                self.root.after(0, lambda: self._log(f"\n오류: {e}"))
            finally:
                self.root.after(0, self._search_done)

        threading.Thread(target=_search_thread, daemon=True).start()

    def _do_stop(self):
        self._searching = False
        self.stop_btn.config(state=tk.DISABLED)

    def _search_done(self):
        self._searching = False
        self.search_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.progress_label.config(text="완료")

    def _show_results(self, keyword: str, target: str, results: list[PostInfo]):
        self._log("=" * 50)
        if not results:
            self._log(f"\n#{keyword} 해시태그에서 @{target} 의 게시글을 찾지 못했습니다.")
        else:
            self._log(f"\n#{keyword} 해시태그에서 @{target} 의 게시글 {len(results)}개를 찾았습니다!\n")
            for i, post in enumerate(results, 1):
                self._log(f"--- 게시글 {i} ---")
                self._log(f"  날짜: {post.date.strftime('%Y-%m-%d %H:%M')}")
                self._log(f"  좋아요: {post.likes}")
                self._log(f"  링크: {post.url}")
                if post.caption:
                    caption_preview = post.caption.replace("\n", " ")
                    self._log(f"  내용: {caption_preview}")
                self._log("")
        self._log("=" * 50)

    def run(self):
        self.root.mainloop()

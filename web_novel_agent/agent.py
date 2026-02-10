"""웹소설 집필 에이전트 코어 엔진.

Anthropic Claude API를 사용하여 단계별 웹소설 집필을 지원합니다.
"""

import json
import os
from pathlib import Path

import anthropic

from web_novel_agent.prompts import (
    BRAINSTORM,
    CONTINUE_WRITING,
    DIALOGUE_POLISH,
    GENRE_GUIDES,
    STAGES,
    SYSTEM_PROMPT,
)


class NovelProject:
    """웹소설 프로젝트의 상태를 관리합니다."""

    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self.project_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.project_dir / "project_state.json"
        self.state = self._load_state()

    def _load_state(self) -> dict:
        if self.state_file.exists():
            with open(self.state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "title": "",
            "genre": "",
            "current_stage": "concept",
            "concept": "",
            "worldbuilding": "",
            "characters": "",
            "plot_outline": "",
            "chapter_outlines": {},
            "chapters": {},
            "revisions": {},
            "conversation_history": [],
        }

    def save(self):
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    def save_chapter(self, chapter_num: int, content: str):
        chapter_file = self.project_dir / f"chapter_{chapter_num:03d}.txt"
        with open(chapter_file, "w", encoding="utf-8") as f:
            f.write(content)
        self.state["chapters"][str(chapter_num)] = content
        self.save()

    def export_all(self) -> str:
        """전체 원고를 하나의 텍스트로 내보냅니다."""
        output = []
        title = self.state.get("title", "무제")
        output.append(f"{'='*60}")
        output.append(f"  {title}")
        output.append(f"{'='*60}\n")

        for num in sorted(self.state["chapters"].keys(), key=int):
            content = self.state["chapters"][num]
            output.append(f"\n{'─'*40}")
            output.append(f"  제{num}화")
            output.append(f"{'─'*40}\n")
            output.append(content)
            output.append("")

        full_text = "\n".join(output)
        export_file = self.project_dir / f"{title}_전체원고.txt"
        with open(export_file, "w", encoding="utf-8") as f:
            f.write(full_text)
        return str(export_file)


class NovelAgent:
    """Claude API를 활용한 웹소설 집필 에이전트."""

    def __init__(self, project: NovelProject, model: str = "claude-sonnet-4-20250514"):
        self.project = project
        self.model = model
        self.client = anthropic.Anthropic()  # ANTHROPIC_API_KEY 환경변수 사용
        self.conversation: list[dict] = []

    def _build_system_prompt(self) -> str:
        """현재 프로젝트 상태를 반영한 시스템 프롬프트를 생성합니다."""
        parts = [SYSTEM_PROMPT]

        genre = self.project.state.get("genre", "")
        if genre and genre in GENRE_GUIDES:
            parts.append(f"\n## 현재 장르 가이드 ({genre})\n{GENRE_GUIDES[genre]}")

        if self.project.state.get("concept"):
            parts.append(f"\n## 현재 작품 컨셉\n{self.project.state['concept'][:500]}")

        if self.project.state.get("characters"):
            parts.append(f"\n## 캐릭터 요약\n{self.project.state['characters'][:500]}")

        return "\n".join(parts)

    def chat(self, user_message: str) -> str:
        """자유 대화 모드로 Claude와 소통합니다."""
        self.conversation.append({"role": "user", "content": user_message})

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=self._build_system_prompt(),
            messages=self.conversation,
        )

        assistant_msg = response.content[0].text
        self.conversation.append({"role": "assistant", "content": assistant_msg})
        return assistant_msg

    def run_stage(self, stage_key: str, **kwargs) -> str:
        """특정 단계의 프롬프트를 실행합니다."""
        stage_map = {key: (name, template) for key, name, template in STAGES}

        if stage_key not in stage_map:
            return f"알 수 없는 단계입니다: {stage_key}"

        stage_name, template = stage_map[stage_key]

        # 프로젝트 상태에서 기본값 채우기
        defaults = {
            "concept": self.project.state.get("concept", "아직 미정"),
            "worldbuilding": self.project.state.get("worldbuilding", "아직 미정"),
            "characters": self.project.state.get("characters", "아직 미정"),
            "plot_outline": self.project.state.get("plot_outline", "아직 미정"),
        }
        defaults.update(kwargs)

        try:
            prompt = template.format(**defaults)
        except KeyError as e:
            return f"누락된 입력값이 있습니다: {e}"

        result = self.chat(prompt)

        # 결과를 프로젝트 상태에 자동 저장
        save_keys = {
            "concept": "concept",
            "worldbuilding": "worldbuilding",
            "character": "characters",
            "plot_outline": "plot_outline",
            "title_synopsis": "title_synopsis",
        }
        if stage_key in save_keys:
            self.project.state[save_keys[stage_key]] = result
            self.project.state["current_stage"] = stage_key
            self.project.save()

        if stage_key == "write" and "chapter_num" in kwargs:
            self.project.save_chapter(int(kwargs["chapter_num"]), result)

        return result

    def brainstorm(self, topic: str) -> str:
        """주제에 대해 브레인스토밍합니다."""
        prompt = BRAINSTORM.format(topic=topic)
        return self.chat(prompt)

    def continue_writing(self) -> str:
        """이전 내용에 이어서 집필을 계속합니다."""
        return self.chat(CONTINUE_WRITING)

    def polish_dialogue(self, character_info: str, dialogue: str) -> str:
        """대화를 캐릭터에 맞게 다듬습니다."""
        prompt = DIALOGUE_POLISH.format(
            character_info=character_info,
            dialogue=dialogue,
        )
        return self.chat(prompt)

    def get_stage_info(self) -> list[tuple[str, str, bool]]:
        """각 단계의 키, 이름, 완료 여부를 반환합니다."""
        result = []
        completed_map = {
            "concept": bool(self.project.state.get("concept")),
            "worldbuilding": bool(self.project.state.get("worldbuilding")),
            "character": bool(self.project.state.get("characters")),
            "plot_outline": bool(self.project.state.get("plot_outline")),
            "chapter_outline": bool(self.project.state.get("chapter_outlines")),
            "title_synopsis": bool(self.project.state.get("title_synopsis")),
            "write": bool(self.project.state.get("chapters")),
            "revise": bool(self.project.state.get("revisions")),
        }
        for key, name, _ in STAGES:
            result.append((key, name, completed_map.get(key, False)))
        return result

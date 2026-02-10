"""웹소설 집필 에이전트 CLI 인터페이스.

터미널에서 대화형으로 웹소설 집필 과정을 진행합니다.
"""

import os
import sys

from web_novel_agent.agent import NovelAgent, NovelProject
from web_novel_agent.prompts import GENRE_GUIDES


def print_header():
    print("\n" + "=" * 60)
    print("  웹소설 집필 에이전트 (Claude 기반)")
    print("=" * 60)
    print()


def print_menu():
    print("\n┌─────────────────────────────────────┐")
    print("│         메인 메뉴                   │")
    print("├─────────────────────────────────────┤")
    print("│  1. 새 프로젝트 시작                │")
    print("│  2. 기존 프로젝트 열기              │")
    print("│  3. 종료                            │")
    print("└─────────────────────────────────────┘")


def print_stage_menu(agent: NovelAgent):
    stages = agent.get_stage_info()
    print("\n┌─────────────────────────────────────┐")
    print("│         집필 단계 선택               │")
    print("├─────────────────────────────────────┤")
    for i, (key, name, done) in enumerate(stages, 1):
        mark = "V" if done else " "
        print(f"│  {i}. [{mark}] {name:<28}│")
    print("├─────────────────────────────────────┤")
    print("│  9. 자유 대화 모드                  │")
    print("│  10. 브레인스토밍                   │")
    print("│  11. 대화 다듬기                    │")
    print("│  12. 이어쓰기                       │")
    print("│  13. 전체 원고 내보내기             │")
    print("│  14. 프로젝트 상태 보기             │")
    print("│  0. 메인 메뉴로                     │")
    print("└─────────────────────────────────────┘")


def input_with_default(prompt: str, default: str = "") -> str:
    if default:
        result = input(f"{prompt} [{default}]: ").strip()
        return result if result else default
    return input(f"{prompt}: ").strip()


def multiline_input(prompt: str) -> str:
    """여러 줄 입력을 받습니다. 빈 줄 두 번 입력으로 종료."""
    print(f"{prompt} (빈 줄 2번 입력으로 완료):")
    lines = []
    empty_count = 0
    while True:
        line = input()
        if line == "":
            empty_count += 1
            if empty_count >= 2:
                break
            lines.append(line)
        else:
            empty_count = 0
            lines.append(line)
    return "\n".join(lines).strip()


def run_concept(agent: NovelAgent):
    print("\n── 작품 기획 ──")
    print("장르 목록:", ", ".join(GENRE_GUIDES.keys()))
    genre = input_with_default("장르")
    keywords = input_with_default("키워드/소재 (쉼표 구분)")
    platform = input_with_default("타겟 플랫폼", "카카오페이지")
    target = input_with_default("타겟 독자층", "20~30대")
    tone = input_with_default("희망 분위기", "긴장감 있는")
    refs = input_with_default("참고 작품 (없으면 Enter)", "없음")

    agent.project.state["genre"] = genre
    agent.project.save()

    print("\n기획서 생성 중...\n")
    result = agent.run_stage(
        "concept",
        genre=genre,
        keywords=keywords,
        platform=platform,
        target_audience=target,
        tone=tone,
        references=refs,
    )
    print(result)


def run_worldbuilding(agent: NovelAgent):
    print("\n── 세계관 구축 ──")
    print("\n세계관 설정집 생성 중...\n")
    result = agent.run_stage("worldbuilding")
    print(result)


def run_character(agent: NovelAgent):
    print("\n── 캐릭터 설계 ──")
    protag = input_with_default("주인공 간단 설명")
    love = input_with_default("히로인/히어로 간단 설명 (없으면 Enter)", "없음")
    antag = input_with_default("라이벌/빌런 간단 설명")

    print("\n캐릭터 설정표 생성 중...\n")
    result = agent.run_stage(
        "character",
        protagonist_desc=protag,
        love_interest_desc=love,
        antagonist_desc=antag,
    )
    print(result)


def run_plot_outline(agent: NovelAgent):
    print("\n── 플롯 아웃라인 ──")
    print("\n플롯 아웃라인 생성 중...\n")
    result = agent.run_stage("plot_outline")
    print(result)


def run_chapter_outline(agent: NovelAgent):
    print("\n── 회차 구성 ──")
    start = int(input_with_default("시작 회차", "1"))
    end = int(input_with_default("끝 회차", "10"))

    print(f"\n{start}화~{end}화 회차 구성안 생성 중...\n")
    result = agent.run_stage(
        "chapter_outline",
        start_chapter=start,
        end_chapter=end,
        chapter_num="{chapter_num}",  # 템플릿 내 반복용 플레이스홀더 유지
    )
    agent.project.state.setdefault("chapter_outlines", {})[f"{start}-{end}"] = result
    agent.project.save()
    print(result)


def run_title_synopsis(agent: NovelAgent):
    print("\n── 제목 & 시놉시스 ──")
    print("\n제목/시놉시스 생성 중...\n")
    result = agent.run_stage("title_synopsis")
    print(result)

    title = input_with_default("마음에 드는 제목을 입력하세요 (프로젝트 제목으로 저장)")
    if title:
        agent.project.state["title"] = title
        agent.project.save()
        print(f"프로젝트 제목이 '{title}'(으)로 설정되었습니다.")


def run_write_chapter(agent: NovelAgent):
    print("\n── 집필 ──")
    chapter_num = int(input_with_default("집필할 회차 번호", "1"))
    word_count = input_with_default("목표 글자 수", "3000")
    style = input_with_default("문체", "웹소설 표준 (짧은 문장, 속도감)")
    pov = input_with_default("시점", "3인칭 제한 시점")
    goal = input_with_default("이번 회차 핵심 목표")

    prev_num = chapter_num - 1
    previous_ending = ""
    if str(prev_num) in agent.project.state.get("chapters", {}):
        prev_text = agent.project.state["chapters"][str(prev_num)]
        previous_ending = prev_text[-300:] if len(prev_text) > 300 else prev_text
    else:
        previous_ending = input_with_default("이전 회차 마지막 장면 요약 (첫 회차면 Enter)", "첫 회차")

    # 회차 구성안이 있으면 활용
    chapter_outline = ""
    for key, outline in agent.project.state.get("chapter_outlines", {}).items():
        chapter_outline = outline
        break

    if not chapter_outline:
        chapter_outline = input_with_default("이번 회차 간단 구성 (없으면 Enter)", "자유 집필")

    print(f"\n제{chapter_num}화 집필 중...\n")
    result = agent.run_stage(
        "write",
        chapter_num=chapter_num,
        chapter_outline=chapter_outline,
        previous_ending=previous_ending,
        word_count=word_count,
        writing_style=style,
        pov=pov,
        chapter_goal=goal,
    )
    print(result)
    print(f"\n제{chapter_num}화가 저장되었습니다.")


def run_revise(agent: NovelAgent):
    print("\n── 퇴고 ──")
    chapter_num = input_with_default("퇴고할 회차 번호")
    manuscript = agent.project.state.get("chapters", {}).get(chapter_num, "")

    if not manuscript:
        print("해당 회차의 원고가 없습니다. 원고를 직접 입력해 주세요.")
        manuscript = multiline_input("원고 입력")

    print("\n퇴고 분석 중...\n")
    result = agent.run_stage("revise", manuscript=manuscript)
    agent.project.state.setdefault("revisions", {})[chapter_num] = result
    agent.project.save()
    print(result)

    save = input_with_default("수정본을 원본에 덮어쓸까요? (y/n)", "n")
    if save.lower() == "y":
        agent.project.save_chapter(int(chapter_num), result)
        print("수정본이 저장되었습니다.")


def run_free_chat(agent: NovelAgent):
    print("\n── 자유 대화 모드 ──")
    print("웹소설 관련 무엇이든 물어보세요. 'q'로 나가기.\n")
    while True:
        user_input = input("나> ").strip()
        if user_input.lower() == "q":
            break
        if not user_input:
            continue
        print()
        result = agent.chat(user_input)
        print(f"에이전트> {result}\n")


def run_brainstorm(agent: NovelAgent):
    print("\n── 브레인스토밍 ──")
    topic = input_with_default("브레인스토밍 주제")
    print("\n아이디어 생성 중...\n")
    result = agent.brainstorm(topic)
    print(result)


def run_dialogue_polish(agent: NovelAgent):
    print("\n── 대화 다듬기 ──")
    char_info = multiline_input("캐릭터 정보 입력")
    dialogue = multiline_input("다듬을 대화 입력")
    print("\n대화 다듬는 중...\n")
    result = agent.polish_dialogue(char_info, dialogue)
    print(result)


def show_project_status(agent: NovelAgent):
    state = agent.project.state
    print("\n── 프로젝트 상태 ──")
    print(f"  제목: {state.get('title', '미정')}")
    print(f"  장르: {state.get('genre', '미정')}")
    print(f"  현재 단계: {state.get('current_stage', '시작 전')}")
    print(f"  저장된 회차: {len(state.get('chapters', {}))}화")
    print(f"  프로젝트 경로: {agent.project.project_dir}")

    stages = agent.get_stage_info()
    print("\n  진행 상황:")
    for key, name, done in stages:
        mark = "V" if done else "-"
        print(f"    [{mark}] {name}")


def project_loop(agent: NovelAgent):
    """프로젝트 작업 루프."""
    stage_handlers = {
        "1": run_concept,
        "2": run_worldbuilding,
        "3": run_character,
        "4": run_plot_outline,
        "5": run_chapter_outline,
        "6": run_title_synopsis,
        "7": run_write_chapter,
        "8": run_revise,
        "9": run_free_chat,
        "10": run_brainstorm,
        "11": run_dialogue_polish,
        "12": lambda a: print(a.continue_writing()),
        "13": lambda a: print(f"원고 내보내기 완료: {a.project.export_all()}"),
        "14": show_project_status,
    }

    while True:
        print_stage_menu(agent)
        choice = input("\n선택> ").strip()

        if choice == "0":
            break

        handler = stage_handlers.get(choice)
        if handler:
            try:
                handler(agent)
            except KeyboardInterrupt:
                print("\n작업이 중단되었습니다.")
            except Exception as e:
                print(f"\n오류 발생: {e}")
        else:
            print("잘못된 선택입니다.")


def main():
    print_header()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY 환경변수를 설정해 주세요.")
        print("  export ANTHROPIC_API_KEY='your-api-key-here'")
        sys.exit(1)

    while True:
        print_menu()
        choice = input("\n선택> ").strip()

        if choice == "1":
            project_name = input_with_default("프로젝트 이름", "my_novel")
            project_dir = os.path.join("projects", project_name)
            project = NovelProject(project_dir)
            model = input_with_default(
                "사용할 모델",
                "claude-sonnet-4-20250514",
            )
            agent = NovelAgent(project, model=model)
            print(f"\n새 프로젝트 '{project_name}' 생성 완료!")
            project_loop(agent)

        elif choice == "2":
            projects_dir = "projects"
            if os.path.exists(projects_dir):
                existing = [
                    d for d in os.listdir(projects_dir)
                    if os.path.isdir(os.path.join(projects_dir, d))
                ]
                if existing:
                    print("\n기존 프로젝트 목록:")
                    for i, name in enumerate(existing, 1):
                        print(f"  {i}. {name}")
                    idx = input_with_default("번호 선택")
                    try:
                        project_name = existing[int(idx) - 1]
                    except (ValueError, IndexError):
                        print("잘못된 선택입니다.")
                        continue
                else:
                    print("기존 프로젝트가 없습니다.")
                    continue
            else:
                print("기존 프로젝트가 없습니다.")
                continue

            project_dir = os.path.join(projects_dir, project_name)
            project = NovelProject(project_dir)
            model = input_with_default(
                "사용할 모델",
                "claude-sonnet-4-20250514",
            )
            agent = NovelAgent(project, model=model)
            print(f"\n프로젝트 '{project_name}' 불러오기 완료!")
            project_loop(agent)

        elif choice == "3":
            print("프로그램을 종료합니다.")
            break

        else:
            print("잘못된 선택입니다.")


if __name__ == "__main__":
    main()

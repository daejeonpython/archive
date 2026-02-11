"""
Agentic Workflow Mini Project - Main Entry Point
의료 진료 전사 분석 및 질병 관리 스레드 자동화
"""
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.json import JSON

from langchain_openai import ChatOpenAI
from langchain_tavily import TavilySearch

from agentic_workflow.graph import build_graph


def setup_environment():
    """환경 변수 및 API 클라이언트 초기화"""
    # .env 파일 로드
    load_dotenv()

    # API 키 확인
    upstage_key = os.getenv("UPSTAGE_API_KEY")
    tavily_key = os.getenv("TAVILY_API_KEY")

    if not upstage_key:
        raise ValueError("UPSTAGE_API_KEY not found in .env file")
    if not tavily_key:
        raise ValueError("TAVILY_API_KEY not found in .env file")

    # LLM 초기화
    llm = ChatOpenAI(
        model="solar-pro",
        base_url="https://api.upstage.ai/v1/solar",
        api_key=upstage_key,
        temperature=0.1,
    )

    # Tavily 초기화
    tavily = TavilySearch(api_key=tavily_key)

    return llm, tavily


def load_transcript(file_path: str = "input5.txt") -> str:
    """진료 전사 파일 로드"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Transcript file not found: {file_path}")
    return path.read_text(encoding="utf-8")


def main():
    """Main entry point for the agentic workflow."""
    console = Console()

    try:
        # 환경 설정
        console.print("[bold blue]🔧 Initializing environment...[/bold blue]")
        llm, tavily = setup_environment()

        # 그래프 빌드
        console.print("[bold blue]🏗️  Building workflow graph...[/bold blue]")
        graph = build_graph(llm, tavily)

        # 입력 데이터 로드
        console.print("[bold blue]📄 Loading transcript...[/bold blue]")
        transcript = load_transcript("input5.txt")

        # 워크플로우 실행
        console.print("[bold green]🚀 Running workflow...[/bold green]\n")
        result = graph.invoke({
            "patient_id": "p1",
            "visit_id": "v1",
            "transcript": transcript,
        })

        # 결과 출력
        final_answer = result.get("final_answer", {})
        console.print(Panel(
            JSON(json.dumps(final_answer, ensure_ascii=False, indent=2)),
            title="[bold green]✅ Workflow Result[/bold green]",
            border_style="green"
        ))

    except FileNotFoundError as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        console.print("\n[yellow]💡 Tip: Create an 'input1.txt' file with a medical transcript.[/yellow]")
    except ValueError as e:
        console.print(f"[bold red]❌ Configuration Error: {e}[/bold red]")
        console.print("\n[yellow]💡 Tip: Make sure to set API keys in the .env file:[/yellow]")
        console.print("   UPSTAGE_API_KEY=your_key_here")
        console.print("   TAVILY_API_KEY=your_key_here")
    except Exception as e:
        console.print(f"[bold red]❌ Unexpected Error: {e}[/bold red]")
        raise


if __name__ == "__main__":
    main()

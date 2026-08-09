"""Interactive CLI: topic -> directions (strengths/weaknesses) -> pick one -> mode -> run.

Demo flow: enter a topic, review the proposed directions, select one, choose
paper or study mode, watch the pipeline run, and the output is saved to
output/ (and printed at the end for "now let's see our paper").
"""
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt, Prompt

from agents import direction_proposer, pipeline
from core.llm_client import verify_ready

console = Console()


def main() -> None:
    console.print(Panel.fit("AscendantAgents — AI Academic Research Assistant", style="bold cyan"))

    try:
        verify_ready()
    except RuntimeError as e:
        console.print(f"[bold red]Startup check failed:[/bold red] {e}")
        return

    topic = Prompt.ask("\n[bold]Enter your research topic[/bold]")

    console.print("\n[dim]Assembling subject specialists and scanning the literature landscape...[/dim]")
    proposal, specialists = direction_proposer.propose_directions(topic)

    if specialists:
        console.print("\n[bold]Advised by:[/bold]")
        for s in specialists:
            console.print(f"  · {s.title}")

    for i, d in enumerate(proposal.directions, start=1):
        console.print(f"\n[bold cyan]{i}. {d.title}[/bold cyan]")
        console.print(d.description)
        console.print("[green]Strengths:[/green] " + "; ".join(d.strengths))
        console.print("[red]Weaknesses:[/red] " + "; ".join(d.weaknesses))

    choice = IntPrompt.ask(
        "\n[bold]Select a direction[/bold]",
        choices=[str(i) for i in range(1, len(proposal.directions) + 1)],
    )
    direction = proposal.directions[choice - 1]

    mode_choice = IntPrompt.ask(
        "\n[bold]Mode[/bold]: [1] Write a research paper   [2] Research / study this topic (no paper)",
        choices=["1", "2"],
    )
    mode = "paper" if mode_choice == 1 else "study"

    console.print(f"\n[dim]Running {mode} mode on: {direction.title}[/dim]\n")
    run = pipeline.run_paper_mode(topic, direction) if mode == "paper" else pipeline.run_study_mode(topic, direction)

    path = pipeline.save_run(run)
    console.print(f"\n[bold green]Done.[/bold green] Saved to {path}\n")
    console.rule("[bold]Now let's see our output[/bold]" if mode == "paper" else "[bold]Study report[/bold]")
    console.print(run.report_markdown)


if __name__ == "__main__":
    main()

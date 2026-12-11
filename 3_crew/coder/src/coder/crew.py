from crewai import Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task

from coder.tools.sandbox_tools import sandbox_tools


@CrewBase
class Coder:
    """Coder crew: one agent that writes and runs Python in a Docker sandbox."""

    agents: list[BaseAgent]
    tasks: list[Task]

    @agent
    def coder(self) -> Agent:
        return Agent(
            config=self.agents_config["coder"],  # type: ignore[index]
            tools=sandbox_tools,
            verbose=True,
        )

    @task
    def coding_task(self) -> Task:
        return Task(
            config=self.tasks_config["coding_task"],  # type: ignore[index]
        )

    @crew
    def crew(self) -> Crew:
        """Creates the Coder crew."""
        return Crew(
            name="Coder",
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            memory=True,
            tracing=True,
        )

from io import StringIO

from my_agent.cli.render import ConsoleRenderer
from my_agent.core.events import ModelRetry, ModelStarted, SessionEnded, TextDelta, ToolStarted


def test_renderer_streams_text_and_separates_status_lines():
    output = StringIO()
    renderer = ConsoleRenderer(output)

    renderer(TextDelta("session", "Hel"))
    renderer(TextDelta("session", "lo\n"))
    renderer(ToolStarted("session", "id", "read_file"))
    renderer(TextDelta("session", "partial"))
    renderer(ModelStarted("session", 2))
    renderer(SessionEnded("session", "done"))

    assert output.getvalue() == "Hello\n> read_file\npartial\n"


def test_renderer_reports_retry_delay_and_status_code():
    output = StringIO()
    renderer = ConsoleRenderer(output)

    renderer(TextDelta("session", "partial"))
    renderer(ModelRetry("session", 1.5, status_code=529))

    assert output.getvalue() == "partial\nRetrying model request in 1.5s (HTTP 529).\n"


def test_end_line_is_idempotent():
    output = StringIO()
    renderer = ConsoleRenderer(output)

    renderer.end_line()
    renderer(TextDelta("session", "partial\n"))
    renderer.end_line()
    renderer.end_line()

    assert output.getvalue() == "partial\n"

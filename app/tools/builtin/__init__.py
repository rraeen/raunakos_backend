from app.tools.builtin.datetime_tool import DateTimeTool
from app.tools.builtin.echo import EchoTool
from app.tools.builtin.rag_search import RagSearchTool
from app.tools.builtin.reminder import ReminderTool
from app.tools.registry import tool_registry


def register_builtin_tools() -> None:
    for tool in (DateTimeTool(), ReminderTool(), EchoTool(), RagSearchTool()):
        tool_registry.register(tool)


register_builtin_tools()
